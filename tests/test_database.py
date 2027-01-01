"""Tests for etf_utils.database SQLite layer."""

import pandas as pd
import pytest

import etf_utils.database as db_module
from etf_utils.database import (
    PortfolioLockedError,
    append_chat_message,
    create_chat_session,
    delete_chat_session,
    get_chat_messages,
    init_db,
    list_chat_sessions,
    list_feed_posts,
    list_portfolio_versions,
    load_benchmark_etfs,
    load_portfolio,
    load_raw_etf_data,
    load_rebalancing_trades,
    load_screened_etfs,
    load_snapshot,
    lock_portfolio,
    publish_feed_post,
    save_benchmark_etfs,
    save_portfolio,
    save_raw_etf_data,
    save_rebalancing_trades,
    save_screened_etfs,
    save_snapshot,
    seed_2025_portfolio,
    update_feed_post,
)


@pytest.fixture(autouse=True)
def _tmp_db(tmp_path, monkeypatch):
    """Redirect DB_PATH to a temp file and reset the init flag for each test."""
    tmp_db = tmp_path / "test.db"
    monkeypatch.setattr(db_module, "DB_PATH", tmp_db)
    monkeypatch.setattr(db_module, "_db_initialized", False)
    yield tmp_db
    monkeypatch.setattr(db_module, "_db_initialized", False)


@pytest.fixture
def sample_raw_df():
    return pd.DataFrame({
        "ticker": ["VEVE", "SAAA"],
        "name": ["ETF A", "ETF B"],
        "ter": [0.12, 0.08],
        "size": [500, 300],
    })


@pytest.fixture
def sample_screened_df():
    return pd.DataFrame({
        "ticker": ["AUAD", "PRIJ"],
        "name": ["ETF Equity 1", "ETF Equity 2"],
        "asset_class": ["equity", "equity"],
        "ter": [0.40, 0.05],
        "last_year_volatility": [12.0, 10.5],
    })


@pytest.fixture
def sample_portfolio_df():
    return pd.DataFrame({
        "ticker": ["AUAD", "PRIJ", "IGLT"],
        "name": ["ETF Equity 1", "ETF Equity 2", "ETF Bond 1"],
        "asset_class": ["equity", "equity", "bonds"],
        "final_cash_weights": [40.0, 35.0, 25.0],
        "investment": [8000.0, 7000.0, 5000.0],
    })


# ---------------------------------------------------------------------------
# init_db
# ---------------------------------------------------------------------------

def test_init_db_creates_tables(_tmp_db):
    """init_db() guarantees portfolio_meta; data tables are created lazily on first write."""
    import sqlite3
    init_db()
    conn = sqlite3.connect(_tmp_db)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    conn.close()
    assert "portfolio_meta" in tables


# ---------------------------------------------------------------------------
# raw_etf_data
# ---------------------------------------------------------------------------

def test_save_and_load_raw_etf_data(sample_raw_df):
    save_raw_etf_data(sample_raw_df, asset_class="equity", region_category="Developed_APAC")
    result = load_raw_etf_data(asset_class="equity", region_category="Developed_APAC")
    assert len(result) == len(sample_raw_df)
    assert set(sample_raw_df["ticker"]) == set(result["ticker"])


def test_save_raw_etf_data_replaces_existing(sample_raw_df):
    save_raw_etf_data(sample_raw_df, "equity", "Developed_APAC")
    new_df = pd.DataFrame({"ticker": ["NEWETF"], "name": ["New ETF"], "ter": [0.1], "size": [200]})
    save_raw_etf_data(new_df, "equity", "Developed_APAC")
    result = load_raw_etf_data("equity", "Developed_APAC")
    assert len(result) == 1
    assert result["ticker"].iloc[0] == "NEWETF"


def test_load_raw_etf_data_no_filter_returns_all(sample_raw_df):
    save_raw_etf_data(sample_raw_df, "equity", "Developed_APAC")
    save_raw_etf_data(sample_raw_df, "bonds", "Developed_EMEA")
    result = load_raw_etf_data()
    assert len(result) == len(sample_raw_df) * 2


# ---------------------------------------------------------------------------
# screened_etfs
# ---------------------------------------------------------------------------

def test_save_and_load_screened_etfs(sample_screened_df):
    save_screened_etfs(sample_screened_df, "equity", portfolio_year=2026)
    result = load_screened_etfs("equity", portfolio_year=2026)
    assert len(result) == len(sample_screened_df)
    assert set(result["ticker"]) == set(sample_screened_df["ticker"])


def test_screened_etfs_isolated_by_year(sample_screened_df):
    save_screened_etfs(sample_screened_df, "equity", portfolio_year=2025)
    save_screened_etfs(sample_screened_df.head(1), "equity", portfolio_year=2026)
    assert len(load_screened_etfs("equity", portfolio_year=2025)) == 2
    assert len(load_screened_etfs("equity", portfolio_year=2026)) == 1


def test_load_screened_etfs_all_asset_classes(sample_screened_df):
    bonds_df = sample_screened_df.copy()
    bonds_df["asset_class"] = "bonds"
    save_screened_etfs(sample_screened_df, "equity", portfolio_year=2026)
    save_screened_etfs(bonds_df, "bonds", portfolio_year=2026)
    result = load_screened_etfs(portfolio_year=2026)
    assert len(result) == len(sample_screened_df) * 2


# ---------------------------------------------------------------------------
# benchmark_etfs
# ---------------------------------------------------------------------------

def test_save_and_load_benchmark_etfs():
    """save_benchmark_etfs + load_benchmark_etfs round-trip."""
    df = pd.DataFrame({
        "ticker": ["VEVE", "IWDG"],
        "beta": [1.1, 0.9],
        "asset_class": ["equity", "equity"],
    })
    save_benchmark_etfs(df, asset_class="equity", portfolio_year=2026)
    result = load_benchmark_etfs(asset_class="equity", portfolio_year=2026)
    assert len(result) == 2
    assert set(result["ticker"]) == {"VEVE", "IWDG"}


def test_benchmark_etfs_isolated_by_year():
    """Different years do not bleed into each other."""
    df26 = pd.DataFrame({"ticker": ["A"], "beta": [1.2], "asset_class": ["equity"]})
    df25 = pd.DataFrame({"ticker": ["B"], "beta": [0.8], "asset_class": ["equity"]})
    save_benchmark_etfs(df26, asset_class="equity", portfolio_year=2026)
    save_benchmark_etfs(df25, asset_class="equity", portfolio_year=2025)
    assert load_benchmark_etfs("equity", 2026)["ticker"].iloc[0] == "A"
    assert load_benchmark_etfs("equity", 2025)["ticker"].iloc[0] == "B"


# ---------------------------------------------------------------------------
# rebalancing_trades
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_trades_df():
    return pd.DataFrame({
        "security": ["Vanguard FTSE (ISIN IE00B1W57M07)", "iShares Corp Bond (ISIN IE00B00FV011)"],
        "type": ["Buy", "Sell"],
        "quantity": [100.0, 50.0],
        "price": [45.50, 112.30],
        "value": [4550.0, 5615.0],
        "trade_datetime": ["15/06/25 10:30:00", "15/06/25 10:31:00"],
        "settlement_date": ["17/06/25", "17/06/25"],
        "broker": ["InvestEngine", "InvestEngine"],
        "isin": ["IE00B1W57M07", "IE00B00FV011"],
        "ticker": ["VEVE", "SLXX"],
        "trade_date": ["2025-06-15", "2025-06-15"],
        "signed_qty": [100.0, -50.0],
        "signed_value": [4550.0, -5615.0],
    })


def test_save_and_load_rebalancing_trades(sample_trades_df):
    """save_rebalancing_trades + load_rebalancing_trades round-trip."""
    save_rebalancing_trades(sample_trades_df, portfolio_year=2025)
    result = load_rebalancing_trades(portfolio_year=2025)
    assert len(result) == 2
    assert set(result["ticker"]) == {"VEVE", "SLXX"}
    assert "portfolio_year" not in result.columns
    assert "saved_at" not in result.columns


def test_rebalancing_trades_isolated_by_year(sample_trades_df):
    """Different years do not bleed into each other."""
    save_rebalancing_trades(sample_trades_df, portfolio_year=2025)
    save_rebalancing_trades(sample_trades_df.head(1), portfolio_year=2026)
    assert len(load_rebalancing_trades(portfolio_year=2025)) == 2
    assert len(load_rebalancing_trades(portfolio_year=2026)) == 1


# ---------------------------------------------------------------------------
# portfolios / versioning
# ---------------------------------------------------------------------------

def test_save_and_load_portfolio(sample_portfolio_df):
    save_portfolio(sample_portfolio_df, year=2026)
    result = load_portfolio(year=2026)
    assert len(result) == len(sample_portfolio_df)
    assert set(result["ticker"]) == set(sample_portfolio_df["ticker"])


def test_save_portfolio_overwrites_unlocked(sample_portfolio_df):
    save_portfolio(sample_portfolio_df, year=2026)
    smaller_df = sample_portfolio_df.head(1)
    save_portfolio(smaller_df, year=2026)
    result = load_portfolio(year=2026)
    assert len(result) == 1


def test_load_portfolio_empty_when_missing():
    result = load_portfolio(year=9999)
    assert result.empty


def test_lock_portfolio_prevents_overwrite(sample_portfolio_df):
    save_portfolio(sample_portfolio_df, year=2025)
    lock_portfolio(2025, notes="FY 2025-26 final")
    with pytest.raises(PortfolioLockedError):
        save_portfolio(sample_portfolio_df, year=2025)


def test_lock_portfolio_nonexistent_raises(sample_portfolio_df):
    with pytest.raises(ValueError, match="No portfolio found"):
        lock_portfolio(9999)


def test_list_portfolio_versions(sample_portfolio_df):
    save_portfolio(sample_portfolio_df, year=2025)
    save_portfolio(sample_portfolio_df, year=2026)
    lock_portfolio(2025)
    versions = list_portfolio_versions()
    assert len(versions) == 2
    by_year = {v["year"]: v for v in versions}
    assert by_year[2025]["is_locked"] is True
    assert by_year[2026]["is_locked"] is False


# ---------------------------------------------------------------------------
# seed_2025_portfolio
# ---------------------------------------------------------------------------

def test_seed_2025_portfolio_idempotent(tmp_path, monkeypatch, sample_portfolio_df):
    # Provide a source CSV
    csv_path = tmp_path / "final_portfolio.csv"
    sample_portfolio_df.to_csv(csv_path, index=False)
    monkeypatch.setattr(db_module, "DATA_OUTPUT", tmp_path, raising=False)

    # Patch DATA_OUTPUT in database module
    import etf_utils.database as dbm
    monkeypatch.setattr(dbm, "DATA_OUTPUT", tmp_path)

    seed_2025_portfolio()
    seed_2025_portfolio()  # second call should be a no-op

    versions = list_portfolio_versions()
    assert sum(1 for v in versions if v["year"] == 2025) == 1
    assert versions[0]["is_locked"] is True


def test_seed_2025_no_csv_prints_warning(capsys, monkeypatch, tmp_path):
    import etf_utils.database as dbm
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    monkeypatch.setattr(dbm, "DATA_OUTPUT", empty_dir)

    seed_2025_portfolio()
    captured = capsys.readouterr()
    assert "Warning" in captured.out


# ---------------------------------------------------------------------------
# analysis_snapshots & feed_posts
# ---------------------------------------------------------------------------

def test_save_and_load_snapshot():
    sid = save_snapshot(
        portfolio_year=2025,
        analysis_type="volatility_risk",
        a2ui_surface={"surfaceId": "s1", "components": []},
        question_prompt="What was my 2025 volatility?",
        metrics_summary={"annualized_vol": 0.112, "sharpe": 1.34},
    )
    loaded = load_snapshot(sid)
    assert loaded is not None
    assert loaded["portfolio_year"] == 2025
    assert loaded["analysis_type"] == "volatility_risk"
    assert loaded["a2ui_surface"]["surfaceId"] == "s1"
    assert loaded["metrics_summary"]["sharpe"] == 1.34
    assert load_snapshot("missing-id") is None


def test_publish_list_and_update_feed_post():
    sid1 = save_snapshot(2025, "performance", {"surfaceId": "s1"})
    sid2 = save_snapshot(2025, "volatility_risk", {"surfaceId": "s2"})

    pid1 = publish_feed_post(sid1, "FY25 Return Review", "Strong equity run", tags=["2025", "twr"])
    pid2 = publish_feed_post(sid2, "FY25 Risk Check", "Low bond vol", tags=["volatility"], is_pinned=True)

    posts = list_feed_posts()
    assert len(posts) == 2
    assert posts[0]["post_id"] == pid2  # pinned comes first
    assert posts[0]["is_pinned"] is True
    assert posts[1]["tags"] == ["2025", "twr"]

    # Filter by tag
    assert len(list_feed_posts(tag="volatility")) == 1
    assert len(list_feed_posts(analysis_type="performance")) == 1

    # Archive pid1
    assert update_feed_post(pid1, is_archived=True, title="Updated Title") is True
    assert len(list_feed_posts()) == 1
    assert len(list_feed_posts(include_archived=True)) == 2


# ---------------------------------------------------------------------------
# chat_sessions & chat_messages
# ---------------------------------------------------------------------------

def test_chat_session_and_message_history():
    sess = create_chat_session(title="FY26 Risk Q&A", portfolio_year=2026)
    sid = sess["session_id"]

    append_chat_message(sid, "user", "What was my volatility?", portfolio_year=2026)
    append_chat_message(
        sid,
        "assistant",
        "9.34% annualized.",
        tool_calls=["get_portfolio_performance_and_risk"],
        a2ui_surface={"surfaceId": "s-chat-1"},
        portfolio_year=2026,
    )

    sessions = list_chat_sessions()
    assert len(sessions) == 1
    assert sessions[0]["message_count"] == 2

    msgs = get_chat_messages(sid)
    assert len(msgs) == 2
    assert msgs[0]["role"] == "user"
    assert msgs[1]["tool_calls"] == ["get_portfolio_performance_and_risk"]
    assert msgs[1]["a2ui_surface"]["surfaceId"] == "s-chat-1"

    assert delete_chat_session(sid) is True
    assert list_chat_sessions() == []
    assert get_chat_messages(sid) == []
