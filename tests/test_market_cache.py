"""Tests for DuckDB market cache (etf_utils.market_cache)."""

from __future__ import annotations

import pandas as pd

from etf_utils.market_cache import (
    list_cached_tickers,
    load_price_series,
    sanitize_price_spikes,
    save_price_series,
)


def test_save_load_and_source_preference(tmp_path):
    db = tmp_path / "cache.duckdb"
    dates = pd.date_range("2025-05-01", periods=4, freq="B")
    yf_df = pd.DataFrame({"close": [10.0, 10.1, 10.2, 10.3]}, index=dates)
    av_df = pd.DataFrame({"close": [10.0, 10.15, 10.25, 10.4]}, index=dates)

    assert save_price_series("VEVE", yf_df, source="yfinance", db_path=db) == 4
    assert save_price_series("VEVE", av_df, source="alphavantage", db_path=db) == 4

    # Default load prefers alphavantage when both exist
    loaded = load_price_series("VEVE", db_path=db)
    assert len(loaded) == 4
    assert abs(loaded["close"].iloc[-1] - 10.4) < 1e-9

    # Explicit source works
    loaded_yf = load_price_series("VEVE", source="yfinance", db_path=db)
    assert abs(loaded_yf["close"].iloc[-1] - 10.3) < 1e-9

    meta = list_cached_tickers(db_path=db)
    assert len(meta) == 2


def test_sanitize_price_spikes():
    dates = pd.date_range("2025-10-22", periods=4, freq="B")
    df = pd.DataFrame({"close": [10.0, 10.1, 1000.0, 10.2]}, index=dates)
    cleaned = sanitize_price_spikes(df)
    assert cleaned["close"].max() < 20.0
