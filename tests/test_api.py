"""Tests for FastAPI + Google ADK + AG-UI + A2UI backend (Iteration 1A)."""

from __future__ import annotations

import json

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import etf_utils.database as db_module
from api.main import app
from etf_utils.database import init_db, save_portfolio


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test_api.db"
    monkeypatch.setattr(db_module, "DB_PATH", db_path)
    monkeypatch.setattr(db_module, "_db_initialized", False)
    init_db()
    df = pd.DataFrame([
        {
            "ticker": "VEVE",
            "name": "Vanguard FTSE Developed World",
            "asset_class": "equity",
            "region": "Developed",
            "ter": 0.0012,
            "final_cash_weights": 60.0,
            "final_risk_weights": 70.0,
            "investment": 12000.0,
            "last_year": 14.0,
            "last_year_volatility": 13.0,
            "last_year_max_drawdown": -8.0,
        },
        {
            "ticker": "IGLT",
            "name": "iShares Core UK Gilts",
            "asset_class": "bonds",
            "region": "UK",
            "ter": 0.0007,
            "final_cash_weights": 40.0,
            "final_risk_weights": 30.0,
            "investment": 8000.0,
            "last_year": 4.0,
            "last_year_volatility": 6.0,
            "last_year_max_drawdown": -3.0,
        },
    ])
    save_portfolio(df, year=2025)
    yield


client = TestClient(app)


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_analysis_2025_summary_and_performance():
    res = client.get("/api/analysis/2025/summary")
    assert res.status_code == 200
    data = res.json()
    assert data["year"] == 2025
    assert data["holdings_count"] == 2
    assert data["total_investment"] == 20000.0

    perf = client.get("/api/analysis/2025/performance")
    assert perf.status_code == 200
    p = perf.json()
    assert p["year"] == 2025
    assert 0 < p["metrics"]["annualized_vol_pct"] < 50
    assert -50 < p["metrics"]["cumulative_return_pct"] < 100
    assert -50 <= p["metrics"]["max_drawdown_pct"] <= 0


def test_agui_chat_stream_emits_lifecycle_and_a2ui():
    with client.stream(
        "POST",
        "/api/agent/chat",
        json={"prompt": "What was my 2025 volatility and Sharpe?", "year": 2025},
    ) as resp:
        assert resp.status_code == 200
        events = []
        for line in resp.iter_lines():
            if line.startswith("data: "):
                events.append(json.loads(line[6:]))

    types = [e["type"] for e in events]
    assert types[0] == "RUN_STARTED"
    assert "TOOL_CALL_START" in types
    assert "TEXT_MESSAGE_CONTENT" in types
    assert "CUSTOM" in types
    assert types[-1] == "RUN_FINISHED"

    a2ui_events = [e for e in events if e["type"] == "CUSTOM" and e.get("name") == "a2ui"]
    assert len(a2ui_events) == 1
    assert "surfaceUpdate" in a2ui_events[0]["value"]
    assert "beginRendering" in a2ui_events[0]["value"]


def test_snapshot_and_feed_roundtrip():
    create_res = client.post(
        "/api/snapshots",
        json={
            "portfolio_year": 2025,
            "analysis_type": "volatility_risk",
            "question_prompt": "2025 risk?",
            "a2ui_surface": {"surfaceId": "s1", "surfaceUpdate": {"components": []}},
            "metrics_summary": {"sharpe_ratio": 1.25},
            "publish_to_feed": True,
            "title": "FY25 Risk Snapshot",
            "thesis_markdown": "Gilts cushioned equity drawdown.",
            "tags": ["2025", "volatility"],
        },
    )
    assert create_res.status_code == 200
    body = create_res.json()
    assert body["snapshot_id"]
    assert body["post_id"]

    feed_res = client.get("/api/feed?tag=volatility")
    assert feed_res.status_code == 200
    posts = feed_res.json()["posts"]
    assert len(posts) == 1
    assert posts[0]["title"] == "FY25 Risk Snapshot"

    patch_res = client.patch(f"/api/feed/{body['post_id']}", json={"is_pinned": True})
    assert patch_res.status_code == 200
    assert client.get("/api/feed").json()["posts"][0]["is_pinned"] is True


def test_2025_fy25_regression_against_notebook_benchmarks(monkeypatch):
    """Regression test: FY25 TWR, Vol, and Dividends match NB04/NB05 within provider tolerance."""
    from pathlib import Path
    import etf_utils.market_cache as mc
    from api.services_analysis import _PERF_CACHE, get_performance_and_risk_data
    from etf_utils.config import DB_PATH, PROJECT_ROOT

    real_duckdb = PROJECT_ROOT / "data" / "market_cache.duckdb"
    if not Path(DB_PATH).exists() or not real_duckdb.exists():
        pytest.skip("Real etf_portfolio.db or market_cache.duckdb not present")

    # Restore real DB_PATH and MARKET_CACHE_PATH for this regression check against locked 2025
    monkeypatch.setattr(db_module, "DB_PATH", DB_PATH)
    monkeypatch.setattr(db_module, "_db_initialized", False)
    monkeypatch.setattr(mc, "MARKET_CACHE_PATH", real_duckdb)
    _PERF_CACHE.pop(2025, None)

    res = get_performance_and_risk_data(year=2025, use_cache=False)
    m = res["metrics"]
    if res["source"] == "duckdb_market_cache" or res["source"].startswith("live_backtester"):
        # NB04/05 AlphaVantage TWR is 14.21%; yfinance cached TWR is ~13.59%
        assert 12.0 <= m["cumulative_return_pct"] <= 16.0
        # NB05 Vol is 10.76%; yfinance sanitized Vol is ~10.27%
        assert 8.0 <= m["annualized_vol_pct"] <= 13.0
        assert 0.5 <= m["sharpe_ratio"] <= 2.0
        assert -12.0 <= m["max_drawdown_pct"] <= -3.0
        assert abs(m["dividends_reinvested"] - 760.29) < 1.0


def test_2026_fy26_regression_against_nb04_benchmarks(monkeypatch):
    """Regression test: FY26 (to 2026-08-12) matches NB04 table and FY26-to-today is valid."""
    from pathlib import Path
    import etf_utils.market_cache as mc
    from api.services_analysis import _PERF_CACHE, get_performance_and_risk_data
    from etf_utils.config import DB_PATH, PROJECT_ROOT

    real_duckdb = PROJECT_ROOT / "data" / "market_cache.duckdb"
    if not Path(DB_PATH).exists() or not real_duckdb.exists():
        pytest.skip("Real etf_portfolio.db or market_cache.duckdb not present")

    monkeypatch.setattr(db_module, "DB_PATH", DB_PATH)
    monkeypatch.setattr(db_module, "_db_initialized", False)
    monkeypatch.setattr(mc, "MARKET_CACHE_PATH", real_duckdb)
    _PERF_CACHE.pop(2026, None)

    res = get_performance_and_risk_data(year=2026, use_cache=False)
    assert res["source"] == "duckdb_market_cache"
    assert len(res["series"]) > 50
    assert res["end_date"] >= "2026-12-01"

    nb04 = res["nb04_reference_slice"]
    assert nb04 is not None
    # NB04 table: FY26 Port TWR +4.41%, Bench TWR +5.78%, Max DD -3.52%, Beta +1.08
    assert 3.8 <= nb04["portfolio_twr_pct"] <= 6.5
    assert 4.8 <= nb04["benchmark_twr_pct"] <= 6.2
    assert -5.0 <= nb04["max_drawdown_pct"] <= -1.5
    assert 0.95 <= nb04["beta"] <= 1.20


def test_chat_sessions_history_endpoints():
    with client.stream(
        "POST",
        "/api/agent/chat",
        json={"prompt": "Show my 2025 holdings", "year": 2025, "thread_id": "thread-test-1"},
    ) as resp:
        assert resp.status_code == 200
        for _ in resp.iter_lines():
            pass

    sess_res = client.get("/api/chat/sessions")
    assert sess_res.status_code == 200
    sessions = sess_res.json()["sessions"]
    assert len(sessions) == 1
    assert sessions[0]["session_id"] == "thread-test-1"
    assert sessions[0]["message_count"] == 2

    msgs_res = client.get("/api/chat/sessions/thread-test-1/messages")
    assert msgs_res.status_code == 200
    assert len(msgs_res.json()["messages"]) == 2

    del_res = client.delete("/api/chat/sessions/thread-test-1")
    assert del_res.status_code == 200
    assert client.get("/api/chat/sessions").json()["sessions"] == []
