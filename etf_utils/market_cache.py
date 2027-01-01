"""DuckDB historical market-data cache for offline-first portfolio analytics."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import random
import time

import duckdb
import numpy as np
import pandas as pd

from .config import PROJECT_ROOT
from .data_provider import DataProvider
from .database import load_rebalancing_trades

MARKET_CACHE_PATH = PROJECT_ROOT / "data" / "market_cache.duckdb"


def _connect(db_path: Path | None = None, read_only: bool = False) -> duckdb.DuckDBPyConnection:
    target = Path(db_path or MARKET_CACHE_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    if read_only and target.exists():
        return duckdb.connect(str(target), read_only=True)
    conn = duckdb.connect(str(target))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS daily_prices (
            ticker    VARCHAR NOT NULL,
            date      DATE NOT NULL,
            close     DOUBLE NOT NULL,
            source    VARCHAR NOT NULL,
            cached_at TIMESTAMP NOT NULL,
            PRIMARY KEY (ticker, date, source)
        )
    """)
    return conn


def _with_retry(func):
    """Retry on transient DuckDB file-lock errors (e.g. Google Drive sync)."""
    for i in range(6):
        try:
            return func()
        except duckdb.IOException:
            if i == 5:
                raise
            time.sleep(0.4 * (2 ** i) + random.uniform(0, 0.1))


def sanitize_price_spikes(df: pd.DataFrame, max_daily_jump: float = 0.5) -> pd.DataFrame:
    """Remove single-day >50% feed glitches (e.g. yfinance pence/pound flips)."""
    if df.empty or "close" not in df.columns:
        return df
    out = df.copy()
    rets = out["close"].pct_change()
    spikes = rets.abs() > max_daily_jump
    if spikes.any():
        out.loc[spikes, "close"] = np.nan
        out["close"] = out["close"].ffill()
    return out


def save_price_series(
    ticker: str,
    df: pd.DataFrame,
    source: str = "yfinance",
    db_path: Path | None = None,
) -> int:
    """Upsert a price DataFrame (index=date, col='close') into DuckDB."""
    if df.empty or "close" not in df.columns:
        return 0
    clean = df[["close"]].dropna().copy()
    clean.index = pd.to_datetime(clean.index).tz_localize(None).normalize()
    clean = clean[~clean.index.duplicated(keep="last")]
    if clean.empty:
        return 0

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    payload = pd.DataFrame({
        "ticker": ticker,
        "date": clean.index.date,
        "close": clean["close"].astype(float).values,
        "source": source,
        "cached_at": now,
    })

    def _do_save():
        with _connect(db_path) as conn:
            conn.register("incoming_prices", payload)
            conn.execute(
                """
                DELETE FROM daily_prices
                WHERE ticker = ? AND source = ?
                """,
                [ticker, source],
            )
            conn.execute("INSERT INTO daily_prices SELECT * FROM incoming_prices")

    _with_retry(_do_save)
    return len(payload)


def load_price_series(
    ticker: str,
    source: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | None = None,
) -> pd.DataFrame:
    """Load daily close prices for *ticker* from DuckDB, preferring AlphaVantage if available."""
    target = Path(db_path or MARKET_CACHE_PATH)
    if not target.exists():
        return pd.DataFrame(columns=["close"])

    def _do_load():
        with _connect(db_path, read_only=True) as conn:
            chosen_source = source
            if chosen_source is None:
                sources = [
                    r[0]
                    for r in conn.execute(
                        "SELECT DISTINCT source FROM daily_prices WHERE ticker = ?",
                        [ticker],
                    ).fetchall()
                ]
                if not sources:
                    return pd.DataFrame(columns=["close"])
                chosen_source = "alphavantage" if "alphavantage" in sources else sources[0]

            query = "SELECT date, close FROM daily_prices WHERE ticker = ? AND source = ?"
            params: list = [ticker, chosen_source]
            if start_date:
                query += " AND date >= ?"
                params.append(start_date)
            if end_date:
                query += " AND date <= ?"
                params.append(end_date)
            query += " ORDER BY date ASC"
            return conn.execute(query, params).fetchdf()

    try:
        df = _with_retry(_do_load)
    except duckdb.CatalogException:
        return pd.DataFrame(columns=["close"])

    if df.empty:
        return pd.DataFrame(columns=["close"])
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date")[["close"]]


def list_cached_tickers(db_path: Path | None = None) -> list[dict]:
    """Return summary metadata of all cached tickers in DuckDB."""
    with _connect(db_path) as conn:
        rows = conn.execute("""
            SELECT ticker, source, COUNT(*) AS rows, MIN(date) AS min_date, MAX(date) AS max_date
            FROM daily_prices
            GROUP BY ticker, source
            ORDER BY ticker, source
        """).fetchall()
    return [
        {
            "ticker": r[0],
            "source": r[1],
            "rows": int(r[2]),
            "min_date": str(r[3]),
            "max_date": str(r[4]),
        }
        for r in rows
    ]


def seed_2025_market_cache(db_path: Path | None = None) -> dict[str, int]:
    """Populate DuckDB with sanitized daily prices for all 2025 portfolio tickers + benchmarks."""
    trades = load_rebalancing_trades(portfolio_year=2025)
    tickers = sorted(set(trades["ticker"].dropna().unique().tolist()) | {"VEVE", "SAAA", "SGLN", "CMOP"})
    yf_provider = DataProvider(provider="yfinance")
    av_cache_dir = PROJECT_ROOT / "data" / "intermediate"

    counts: dict[str, int] = {}
    for tkr in tickers:
        av_file = av_cache_dir / f"av_cache_adj_{tkr}.csv"
        if av_file.exists():
            df = pd.read_csv(av_file, index_col=0, parse_dates=True)
            col = "adjusted close" if "adjusted close" in df.columns else df.columns[0]
            clean = pd.DataFrame({"close": pd.to_numeric(df[col], errors="coerce")}).dropna()
            counts[f"{tkr}:alphavantage"] = save_price_series(tkr, clean, source="alphavantage", db_path=db_path)

        try:
            yf_df = sanitize_price_spikes(yf_provider.get_historical_prices(tkr))
            counts[f"{tkr}:yfinance"] = save_price_series(tkr, yf_df, source="yfinance", db_path=db_path)
        except Exception:
            pass
    return counts
