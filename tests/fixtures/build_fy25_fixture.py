"""Build the FY25 regression-test fixture.

One-shot script. Fetches live yfinance prices for every ticker in the 2025
trade ledger, bundles them with the parsed trades and the locked 2025
portfolio weights, and pickles the lot to ``fy25_backtest_snapshot.pkl``.

Re-run only when the 2025 trade ledger or portfolio changes. The regression
test (``test_fy25_regression.py``) consumes the pickle and never hits the
network, so CI / quick `pytest` runs stay deterministic.

    uv run python tests/fixtures/build_fy25_fixture.py
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from etf_utils.backtesting import parse_investengine_statement  # noqa: E402
from etf_utils.data_provider import DataProvider  # noqa: E402
from etf_utils.database import load_portfolio  # noqa: E402

STATEMENT = ROOT / "data" / "investment_statements" / "RebalancingTrades2025.csv"
OUT = Path(__file__).resolve().parent / "fy25_backtest_snapshot.pkl"

FY25_START = pd.Timestamp("2025-04-05")
FY25_END = pd.Timestamp("2026-04-04")


def main() -> None:
    trades = parse_investengine_statement(STATEMENT)
    tickers = sorted(trades["ticker"].dropna().unique())
    print(f"Parsed {len(trades)} trades across {len(tickers)} tickers.")

    provider = DataProvider()
    prices: dict[str, pd.DataFrame] = {}
    for tk in tickers:
        df = provider.get_historical_prices(tk)
        # Keep a small window around FY25 so tests can slice freely.
        prices[tk] = df.loc[: FY25_END + pd.Timedelta(days=7)].copy()
        print(f"  {tk}: {len(prices[tk])} rows, last = {prices[tk].index.max().date()}")

    portfolio = load_portfolio(year=2025)

    snapshot = {
        "fy25_start": FY25_START,
        "fy25_end": FY25_END,
        "fy25_deposit_gbp": 20_000.0,
        "trades": trades,
        "prices": prices,
        "portfolio": portfolio,
    }
    OUT.write_bytes(pickle.dumps(snapshot))
    print(f"Wrote {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
