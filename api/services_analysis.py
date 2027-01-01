"""Deterministic portfolio & performance analysis services backed by etf_utils."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

import numpy as np
import pandas as pd

from etf_utils.backtesting import Backtester, dynamic_portfolio_return, rebase_cumret
from etf_utils.data_provider import DataProvider
from etf_utils.market_cache import load_price_series, sanitize_price_spikes, save_price_series
from etf_utils.database import (
    list_portfolio_versions,
    load_portfolio,
    load_rebalancing_trades,
    load_screened_etfs,
)
from etf_utils.metrics import (
    calculate_annualized_volatility,
    calculate_beta,
    calculate_information_ratio,
    calculate_max_drawdown,
    calculate_sharpe_ratio,
    calculate_tracking_error,
)

_PERF_CACHE: dict[int, dict[str, Any]] = {}


def _clean_float(val: Any, default: float = 0.0) -> float:
    try:
        f = float(val)
        return default if (math.isnan(f) or math.isinf(f)) else round(f, 4)
    except (TypeError, ValueError):
        return default


def get_portfolio_summary_data(year: int = 2025) -> dict[str, Any]:
    """Return holdings, asset-class split, and lock metadata for *year*."""
    df = load_portfolio(year=year)
    versions = {v["year"]: v for v in list_portfolio_versions()}
    meta = versions.get(year, {"year": year, "is_locked": False, "notes": ""})

    if df.empty:
        return {
            "year": year,
            "is_locked": bool(meta.get("is_locked", False)),
            "notes": meta.get("notes") or "",
            "holdings_count": 0,
            "total_investment": 0.0,
            "asset_classes": [],
            "holdings": [],
        }

    cash_col = "final_cash_weights" if "final_cash_weights" in df.columns else None
    risk_col = "final_risk_weights" if "final_risk_weights" in df.columns else None
    inv_col = "investment" if "investment" in df.columns else None

    asset_classes: list[dict[str, Any]] = []
    if "asset_class" in df.columns:
        for ac, grp in df.groupby("asset_class"):
            asset_classes.append({
                "asset_class": str(ac),
                "count": int(len(grp)),
                "cash_weight_pct": _clean_float(grp[cash_col].sum() if cash_col else 0.0),
                "risk_weight_pct": _clean_float(grp[risk_col].sum() if risk_col else 0.0),
                "investment": _clean_float(grp[inv_col].sum() if inv_col else 0.0),
            })
        asset_classes.sort(key=lambda x: x["cash_weight_pct"], reverse=True)

    holdings: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        holdings.append({
            "ticker": str(row.get("ticker", "")),
            "name": str(row.get("name", "")),
            "asset_class": str(row.get("asset_class", "")),
            "region": str(row.get("region", row.get("region_category", ""))),
            "ter": _clean_float(row.get("ter", 0.0)),
            "cash_weight_pct": _clean_float(row.get(cash_col, 0.0) if cash_col else 0.0),
            "risk_weight_pct": _clean_float(row.get(risk_col, 0.0) if risk_col else 0.0),
            "investment": _clean_float(row.get(inv_col, 0.0) if inv_col else 0.0),
            "last_year_return": _clean_float(row.get("last_year", 0.0)),
            "last_year_volatility": _clean_float(row.get("last_year_volatility", 0.0)),
        })
    holdings.sort(key=lambda x: x["cash_weight_pct"], reverse=True)

    total_inv = _clean_float(df[inv_col].sum() if inv_col else 0.0)
    return {
        "year": year,
        "is_locked": bool(meta.get("is_locked", False)),
        "notes": meta.get("notes") or "",
        "holdings_count": len(holdings),
        "total_investment": total_inv,
        "asset_classes": asset_classes,
        "holdings": holdings,
    }


def get_screening_data(year: int = 2025, asset_class: str | None = None) -> dict[str, Any]:
    """Return screened ETFs for *year*, optionally filtered by *asset_class*."""
    df = load_screened_etfs(portfolio_year=year, asset_class=asset_class)
    if df.empty:
        return {"year": year, "count": 0, "by_asset_class": [], "etfs": []}

    by_ac: list[dict[str, Any]] = []
    if "asset_class" in df.columns:
        for ac, grp in df.groupby("asset_class"):
            by_ac.append({"asset_class": str(ac), "count": int(len(grp))})

    etfs: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        etfs.append({
            "ticker": str(row.get("ticker", "")),
            "name": str(row.get("name", "")),
            "asset_class": str(row.get("asset_class", "")),
            "region": str(row.get("region", row.get("region_category", ""))),
            "ter": _clean_float(row.get("ter", 0.0)),
            "last_year_return": _clean_float(row.get("last_year", 0.0)),
            "last_year_volatility": _clean_float(row.get("last_year_volatility", 0.0)),
            "beta": _clean_float(row.get("beta", 0.0)),
        })
    return {"year": year, "count": len(etfs), "by_asset_class": by_ac, "etfs": etfs}


def get_performance_and_risk_data(year: int = 2025, use_cache: bool = True) -> dict[str, Any]:
    """Compute historical TWR, volatility, drawdown, Sharpe, and benchmark comparison for *year*.

    Uses ``rebalancing_trades`` + ``DataProvider`` when available, with a graceful
    static fallback from portfolio-level metrics if live market data is unavailable.
    """
    if use_cache and year in _PERF_CACHE:
        return _PERF_CACHE[year]

    trades = load_rebalancing_trades(portfolio_year=year)
    portfolio_df = load_portfolio(year=year)

    if not trades.empty:
        # 1) Try DuckDB offline market cache first (instant, zero network calls)
        try:
            tickers = sorted(trades["ticker"].dropna().unique().tolist())
            # Prefer AlphaVantage in DuckDB (falls back to yfinance automatically if missing)
            pref_source = None
            w26 = (
                dict(zip(portfolio_df["ticker"], portfolio_df["final_cash_weights"]))
                if (year >= 2026 and not portfolio_df.empty and "final_cash_weights" in portfolio_df.columns)
                else {}
            )
            all_tickers = sorted(set(tickers) | set(w26.keys()))
            cached_prices = {}
            for t in all_tickers:
                df_p = load_price_series(t, source=pref_source)
                if df_p.empty and pref_source is not None:
                    df_p = load_price_series(t)
                if not df_p.empty:
                    cached_prices[t] = df_p
            if len(cached_prices) == len(all_tickers) and len(cached_prices) > 0:
                end_date = "2026-04-05" if year == 2025 else min(
                    cached_prices[t].index.max() for t in tickers if t in cached_prices
                ).strftime("%Y-%m-%d")
                first_trade = pd.Timestamp(trades["trade_date"].min()).normalize()
                bt = Backtester(cached_prices, first_trade, end_date=end_date)
                master_twr = bt.run_twr_series(trades).dropna()

                if year >= 2026:
                    fy26_start = "2026-04-05"
                    twr_pct = rebase_cumret(master_twr.loc[:end_date], fy26_start).dropna()
                    bench_raw = bt.build_blended_benchmark_no_rebalance(w26) if w26 else pd.Series(dtype=float)
                    bench_rebased = rebase_cumret(bench_raw.loc[:end_date], fy26_start).dropna() if not bench_raw.empty else pd.Series(dtype=float)
                    bench_label = "Blended 2026 Benchmark"
                else:
                    twr_pct = master_twr
                    bench_rebased = pd.Series(dtype=float)
                    bench_label = "VEVE"

                if len(twr_pct) >= 5:
                    cum_ret = twr_pct / 100.0
                    port_ret = (1.0 + cum_ret).pct_change().dropna()
                    ann_ret = float((1 + cum_ret.iloc[-1]) ** (252 / len(port_ret)) - 1)
                    ann_vol = float(port_ret.std() * np.sqrt(252))
                    sharpe = calculate_sharpe_ratio(ann_ret, ann_vol, risk_free_rate=0.04)
                    mdd_res = calculate_max_drawdown(1.0 + cum_ret)
                    mdd = float(mdd_res["value"]) if isinstance(mdd_res, dict) else float(mdd_res)

                    shares: dict[str, float] = defaultdict(float)
                    total_trade_cost = 0.0
                    for _, _tr in trades.iterrows():
                        shares[str(_tr["ticker"])] += float(_tr["signed_qty"])
                        total_trade_cost += float(_tr["signed_value"])
                    end_ts = pd.Timestamp(end_date) if end_date else port_ret.index[-1]
                    end_val = sum(qty * (bt.get_price(tkr, end_ts) or 0.0) for tkr, qty in shares.items())
                    cash_deposited = 40000.0 if year >= 2026 else (
                        float(portfolio_df["investment"].sum())
                        if (not portfolio_df.empty and "investment" in portfolio_df.columns)
                        else 20000.0
                    )
                    mwr_pct = ((end_val / cash_deposited) - 1.0) * 100.0 if cash_deposited > 0 else 0.0
                    divs_reinvested = total_trade_cost - cash_deposited

                    bench_ret_pct = None
                    beta_val = None
                    te_val = None
                    ir_val = None
                    bench_cum = pd.Series(dtype=float)

                    if year >= 2026 and not bench_rebased.empty:
                        aligned = pd.concat([twr_pct.rename("p"), bench_rebased.rename("b")], axis=1, join="inner").dropna()
                        if len(aligned) >= 5:
                            p_aligned = (1 + aligned["p"] / 100.0).pct_change().dropna()
                            b_aligned = (1 + aligned["b"] / 100.0).pct_change().dropna()
                            bench_cum = aligned["b"] / 100.0
                            bench_ret_pct = _clean_float(aligned["b"].iloc[-1])
                            beta_val = _clean_float(calculate_beta(p_aligned, b_aligned))
                            te_val = _clean_float(calculate_tracking_error(p_aligned, b_aligned) * 100)
                            ir_val = _clean_float(calculate_information_ratio(p_aligned, b_aligned))
                    else:
                        veve_df = load_price_series("VEVE")
                        if not veve_df.empty:
                            b_ret = veve_df["close"].pct_change().dropna().reindex(port_ret.index).dropna()
                            if len(b_ret) >= 5:
                                p_aligned = port_ret.reindex(b_ret.index).dropna()
                                b_aligned = b_ret.reindex(p_aligned.index).dropna()
                                bench_cum = (1 + b_aligned).cumprod() - 1
                                bench_ret_pct = _clean_float(bench_cum.iloc[-1] * 100)
                                beta_val = _clean_float(calculate_beta(p_aligned, b_aligned))
                                te_val = _clean_float(calculate_tracking_error(p_aligned, b_aligned) * 100)
                                ir_val = _clean_float(calculate_information_ratio(p_aligned, b_aligned))

                    step = max(1, len(cum_ret) // 120)
                    sampled_dates = cum_ret.index[::step]
                    series = []
                    for dt in sampled_dates:
                        item = {"date": dt.strftime("%Y-%m-%d"), "portfolio_cum_pct": _clean_float(cum_ret.loc[dt] * 100)}
                        if not bench_cum.empty and dt in bench_cum.index:
                            item["benchmark_cum_pct"] = _clean_float(bench_cum.loc[dt] * 100)
                        series.append(item)

                    # Optional NB04 reference slice (to 2026-08-12) for FY26 verification
                    nb04_slice = None
                    if year >= 2026 and not bench_raw.empty and end_date >= "2026-08-12":
                        p_aug = rebase_cumret(master_twr.loc[:"2026-08-12"], "2026-04-05")
                        b_aug = rebase_cumret(bench_raw.loc[:"2026-08-12"], "2026-04-05")
                        al_aug = pd.concat([p_aug.rename("p"), b_aug.rename("b")], axis=1, join="inner").dropna()
                        if len(al_aug) >= 5:
                            pr_a = (1 + al_aug["p"] / 100.0).pct_change().dropna()
                            br_a = (1 + al_aug["b"] / 100.0).pct_change().dropna()
                            nb04_slice = {
                                "end_date": "2026-08-12",
                                "portfolio_twr_pct": _clean_float(al_aug["p"].iloc[-1]),
                                "benchmark_twr_pct": _clean_float(al_aug["b"].iloc[-1]),
                                "max_drawdown_pct": _clean_float(calculate_max_drawdown(1 + al_aug["p"] / 100.0)["value"] * 100),
                                "beta": _clean_float(calculate_beta(pr_a, br_a)),
                                "information_ratio": _clean_float(calculate_information_ratio(pr_a, br_a)),
                            }

                    result = {
                        "year": year,
                        "source": "duckdb_market_cache",
                        "benchmark_label": bench_label,
                        "start_date": port_ret.index[0].strftime("%Y-%m-%d"),
                        "end_date": port_ret.index[-1].strftime("%Y-%m-%d"),
                        "metrics": {
                            "cumulative_return_pct": _clean_float(cum_ret.iloc[-1] * 100),
                            "annualized_return_pct": _clean_float(ann_ret * 100),
                            "annualized_vol_pct": _clean_float(ann_vol * 100),
                            "sharpe_ratio": _clean_float(sharpe),
                            "max_drawdown_pct": _clean_float(mdd * 100),
                            "mwr_pct": _clean_float(mwr_pct),
                            "portfolio_value": _clean_float(end_val),
                            "absolute_pnl": _clean_float(end_val - cash_deposited),
                            "dividends_reinvested": _clean_float(divs_reinvested),
                            "benchmark_return_pct": bench_ret_pct,
                            "beta": beta_val,
                            "tracking_error_pct": te_val,
                            "information_ratio": ir_val,
                        },
                        "nb04_reference_slice": nb04_slice,
                        "series": series,
                    }
                    _PERF_CACHE[year] = result
                    return result
        except Exception:
            pass

        # 2) Fallback to DataProvider (AlphaVantage -> yfinance) and populate DuckDB cache
        for prov_name in (None, "yfinance"):
            try:
                provider = DataProvider(provider=prov_name) if prov_name else DataProvider()
                end_date = "2026-04-05" if year == 2025 else None
                bt = Backtester.from_trades(trades, provider, end_date=end_date)
                if bt.price_df.empty:
                    continue
                # Sanitize single-day >50% data-feed glitches (e.g. yfinance pence/pound flip)
                for _t, _df in bt.price_data.items():
                    if "close" in _df.columns:
                        _r = _df["close"].pct_change()
                        _spikes = _r.abs() > 0.5
                        if _spikes.any():
                            _df.loc[_spikes, "close"] = np.nan
                            _df["close"] = _df["close"].ffill()
                twr_pct = bt.run_twr_series(trades).dropna()
                if len(twr_pct) >= 5:
                    cum_ret = twr_pct / 100.0
                    port_ret = (1.0 + cum_ret).pct_change().dropna()
                    ann_ret = float((1 + cum_ret.iloc[-1]) ** (252 / len(port_ret)) - 1)
                    ann_vol = float(port_ret.std() * np.sqrt(252))
                    sharpe = calculate_sharpe_ratio(ann_ret, ann_vol, risk_free_rate=0.04)
                    mdd_res = calculate_max_drawdown(1.0 + cum_ret)
                    mdd = float(mdd_res["value"]) if isinstance(mdd_res, dict) else float(mdd_res)

                    # MWR, end value, P&L, and reinvested dividends (matching NB05)
                    shares: dict[str, float] = defaultdict(float)
                    total_trade_cost = 0.0
                    for _, _tr in trades.iterrows():
                        shares[str(_tr["ticker"])] += float(_tr["signed_qty"])
                        total_trade_cost += float(_tr["signed_value"])
                    end_ts = pd.Timestamp(end_date) if end_date else port_ret.index[-1]
                    end_val = sum(
                        qty * (bt.get_price(tkr, end_ts) or 0.0)
                        for tkr, qty in shares.items()
                    )
                    cash_deposited = float(portfolio_df["investment"].sum()) if (not portfolio_df.empty and "investment" in portfolio_df.columns) else 20000.0
                    mwr_pct = ((end_val / cash_deposited) - 1.0) * 100.0 if cash_deposited > 0 else 0.0
                    divs_reinvested = total_trade_cost - cash_deposited

                    # Benchmark (VEVE) comparison if fetchable
                    bench_ret_pct = None
                    beta_val = None
                    te_val = None
                    ir_val = None
                    bench_cum = pd.Series(dtype=float)
                    try:
                        veve = provider.get_historical_prices("VEVE")
                        b_ret = veve["close"].pct_change().dropna()
                        b_ret = b_ret.reindex(port_ret.index).dropna()
                        if len(b_ret) >= 5:
                            p_aligned = port_ret.reindex(b_ret.index).dropna()
                            b_aligned = b_ret.reindex(p_aligned.index).dropna()
                            bench_cum = (1 + b_aligned).cumprod() - 1
                            bench_ret_pct = _clean_float(bench_cum.iloc[-1] * 100)
                            beta_val = _clean_float(calculate_beta(p_aligned, b_aligned))
                            te_val = _clean_float(calculate_tracking_error(p_aligned, b_aligned) * 100)
                            ir_val = _clean_float(calculate_information_ratio(p_aligned, b_aligned))
                    except Exception:
                        pass

                    # Downsample series to <= 120 points for fast UI rendering
                    step = max(1, len(cum_ret) // 120)
                    sampled_dates = cum_ret.index[::step]
                    series = []
                    for dt in sampled_dates:
                        item = {
                            "date": dt.strftime("%Y-%m-%d"),
                            "portfolio_cum_pct": _clean_float(cum_ret.loc[dt] * 100),
                        }
                        if not bench_cum.empty and dt in bench_cum.index:
                            item["benchmark_cum_pct"] = _clean_float(bench_cum.loc[dt] * 100)
                        series.append(item)

                    result = {
                        "year": year,
                        "source": f"live_backtester ({provider.provider})",
                        "start_date": port_ret.index[0].strftime("%Y-%m-%d"),
                        "end_date": port_ret.index[-1].strftime("%Y-%m-%d"),
                        "metrics": {
                            "cumulative_return_pct": _clean_float(cum_ret.iloc[-1] * 100),
                            "annualized_return_pct": _clean_float(ann_ret * 100),
                            "annualized_vol_pct": _clean_float(ann_vol * 100),
                            "sharpe_ratio": _clean_float(sharpe),
                            "max_drawdown_pct": _clean_float(mdd * 100),
                            "mwr_pct": _clean_float(mwr_pct),
                            "portfolio_value": _clean_float(end_val),
                            "absolute_pnl": _clean_float(end_val - cash_deposited),
                            "dividends_reinvested": _clean_float(divs_reinvested),
                            "benchmark_return_pct": bench_ret_pct,
                            "beta": beta_val,
                            "tracking_error_pct": te_val,
                            "information_ratio": ir_val,
                        },
                        "series": series,
                    }
                    _PERF_CACHE[year] = result
                    return result
            except Exception:
                continue

    # Fallback: weighted summary from stored portfolio columns
    if portfolio_df.empty:
        return {
            "year": year,
            "source": "empty",
            "start_date": f"{year}-04-06",
            "end_date": f"{year + 1}-04-05",
            "metrics": {
                "cumulative_return_pct": 0.0,
                "annualized_return_pct": 0.0,
                "annualized_vol_pct": 0.0,
                "sharpe_ratio": 0.0,
                "max_drawdown_pct": 0.0,
            },
            "series": [],
        }

    w_col = "final_cash_weights" if "final_cash_weights" in portfolio_df.columns else None
    weights = (portfolio_df[w_col] / 100.0) if w_col else pd.Series(1.0 / len(portfolio_df), index=portfolio_df.index)
    # JustETF columns (last_year, last_year_volatility, last_year_max_drawdown) are stored in percentage points (e.g. 5.72 = 5.72%).
    ret_1y_pct = float((portfolio_df.get("last_year", 0.0).fillna(0.0) * weights).sum())
    vol_1y_pct = float((portfolio_df.get("last_year_volatility", 0.0).fillna(0.0) * weights).sum())
    mdd_1y_pct = float((portfolio_df.get("last_year_max_drawdown", 0.0).fillna(0.0) * weights).sum())
    sharpe = calculate_sharpe_ratio(ret_1y_pct / 100.0, vol_1y_pct / 100.0, risk_free_rate=0.04) if vol_1y_pct > 0 else 0.0

    result = {
        "year": year,
        "source": "portfolio_snapshot_fallback",
        "start_date": f"{year}-04-06",
        "end_date": f"{year + 1}-04-05",
        "metrics": {
            "cumulative_return_pct": _clean_float(ret_1y_pct),
            "annualized_return_pct": _clean_float(ret_1y_pct),
            "annualized_vol_pct": _clean_float(vol_1y_pct),
            "sharpe_ratio": _clean_float(sharpe),
            "max_drawdown_pct": _clean_float(mdd_1y_pct),
        },
        "series": [],
    }
    _PERF_CACHE[year] = result
    return result


def compare_2025_vs_2026_data() -> dict[str, Any]:
    """Return side-by-side summary and performance metrics for FY25 vs FY26."""
    return {
        "fy25": {
            "summary": get_portfolio_summary_data(2025),
            "performance": get_performance_and_risk_data(2025),
        },
        "fy26": {
            "summary": get_portfolio_summary_data(2026),
            "performance": get_performance_and_risk_data(2026),
        },
    }


def get_monthly_pnl_data(year: int = 2026) -> dict[str, Any]:
    """Compute month-by-month return (%) and estimated P&L (£) from the DuckDB TWR series."""
    perf = get_performance_and_risk_data(year=year)
    series = perf.get("series", [])
    if not series:
        return {"year": year, "months": [], "total_return_pct": 0.0}

    df = pd.DataFrame(series)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").set_index("date")
    df["cum_factor"] = 1.0 + (df["portfolio_cum_pct"] / 100.0)
    monthly_end = df["cum_factor"].resample("ME").last().dropna()

    base_val = 40000.0 if year >= 2026 else 20000.0
    months: list[dict[str, Any]] = []
    prev_factor = 1.0
    for dt, fac in monthly_end.items():
        m_ret_pct = ((fac / prev_factor) - 1.0) * 100.0
        m_pnl_gbp = base_val * (fac - prev_factor)
        months.append({
            "month": dt.strftime("%b %Y"),
            "monthly_return_pct": _clean_float(m_ret_pct),
            "cumulative_return_pct": _clean_float((fac - 1.0) * 100.0),
            "monthly_pnl_gbp": _clean_float(m_pnl_gbp),
        })
        prev_factor = float(fac)

    return {
        "year": year,
        "start_date": perf.get("start_date", ""),
        "end_date": perf.get("end_date", ""),
        "total_return_pct": perf.get("metrics", {}).get("cumulative_return_pct", 0.0),
        "months": months,
    }


def get_asset_class_monthly_returns_and_correlations(year: int = 2026) -> dict[str, Any]:
    """Compute monthly returns by asset_class and their pairwise correlation matrix."""
    portfolio_df = load_portfolio(year=year)
    if portfolio_df.empty or "asset_class" not in portfolio_df.columns:
        return {"year": year, "asset_classes": [], "months": [], "matrix": [], "correlations": [], "negative_pairs": []}

    w_col = "final_cash_weights" if "final_cash_weights" in portfolio_df.columns else None
    tickers = portfolio_df["ticker"].dropna().unique().tolist()
    prices = {}
    for t in tickers:
        df_p = load_price_series(t)
        if not df_p.empty:
            prices[t] = df_p["close"]
    if not prices:
        return {"year": year, "asset_classes": [], "months": [], "matrix": [], "correlations": [], "negative_pairs": []}

    price_df = pd.DataFrame(prices).sort_index()
    start_dt = "2025-05-12" if year == 2025 else "2026-04-05"
    end_dt = "2026-04-05" if year == 2025 else price_df.index.max().strftime("%Y-%m-%d")
    daily_rets = price_df.loc[start_dt:end_dt].pct_change().dropna(how="all")

    ac_daily: dict[str, pd.Series] = {}
    for ac, grp in portfolio_df.groupby("asset_class"):
        if w_col:
            raw_w = dict(zip(grp["ticker"], grp[w_col]))
        else:
            raw_w = {t: 1.0 for t in grp["ticker"]}
        s = dynamic_portfolio_return(daily_rets, raw_w).dropna()
        if not s.empty:
            ac_daily[str(ac)] = s

    if not ac_daily:
        return {"year": year, "asset_classes": [], "months": [], "matrix": [], "correlations": [], "negative_pairs": []}

    ac_df = pd.DataFrame(ac_daily).dropna(how="all")
    # Monthly compounded returns (%) per asset class
    monthly_df = ((1.0 + ac_df).resample("ME").prod() - 1.0) * 100.0
    monthly_df = monthly_df.dropna(how="all")

    asset_classes = list(monthly_df.columns)
    months = [dt.strftime("%b %Y") for dt in monthly_df.index]
    matrix = []
    for dt, row in monthly_df.iterrows():
        matrix.append({
            "month": dt.strftime("%b %Y"),
            "values": {ac: _clean_float(row[ac]) for ac in asset_classes},
        })

    # Pairwise correlation on daily returns (and monthly)
    corr_df = ac_df.corr()
    correlations = []
    negative_pairs = []
    for i, a in enumerate(asset_classes):
        row_dict = {"asset_class": a, "values": {}}
        for j, b in enumerate(asset_classes):
            val = _clean_float(corr_df.loc[a, b])
            row_dict["values"][b] = val
            if i < j and val < 0:
                negative_pairs.append({"pair": f"{a} vs {b}", "correlation": val})
        correlations.append(row_dict)

    return {
        "year": year,
        "start_date": ac_df.index[0].strftime("%Y-%m-%d"),
        "end_date": ac_df.index[-1].strftime("%Y-%m-%d"),
        "asset_classes": asset_classes,
        "months": months,
        "matrix": matrix,
        "correlations": correlations,
        "negative_pairs": negative_pairs,
    }
