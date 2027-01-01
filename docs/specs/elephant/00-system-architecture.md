# Elephant Spec 00: System Architecture

## 1. Purpose
Extend `etf-isa-portfolio` from a Jupyter Book + batch notebook pipeline into an interactive, factor-aware portfolio analytics & 2027 planning platform while preserving 100% backward compatibility with existing notebooks (`01`–`05`), `etf_utils`, and `data/etf_portfolio.db`.

## 2. High-Level Topology

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        React + Vite Web App (web/)                      │
│  ┌───────────────────────────────┐  ┌────────────────────────────────┐  │
│  │  Chat Workspace (AG-UI + A2UI)│  │  Dashboard Feed                │  │
│  │  • Volatility & Risk Q&A      │  │  • Published Snapshot Cards    │  │
│  │  • Interactive A2UI Surfaces  │  │  • Tag Filter & Side-by-Side   │  │
│  │  • "Publish Snapshot" Action  │  │  • Link → GitHub Pages Book    │  │
│  └───────────────┬───────────────┘  └───────────────┬────────────────┘  │
└──────────────────┼──────────────────────────────────┼───────────────────┘
                   │ AG-UI SSE (POST /api/agent/chat) │ REST (/api/feed, /api/snapshots)
┌──────────────────▼──────────────────────────────────▼───────────────────┐
│                    FastAPI + Google ADK Backend (api/)                   │
│  • ADK Agent (`portfolio_analyst`) with deterministic etf_utils tools   │
│  • AG-UI SSE Event Streamer + A2UI Declarative Surface Builder          │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ Python imports
┌──────────────────────────────────▼──────────────────────────────────────┐
│                      Core Python Package (etf_utils/)                   │
│  Existing: config, database, data_provider, metrics, backtesting,       │
│            platform_check, data_io                                      │
│  New:      market_cache (DuckDB), factor_data, factors, optimizer_2027, │
│            risk_scenarios                                               │
└──────────────────┬──────────────────────────────────┬───────────────────┘
                   │                                  │
┌──────────────────▼───────────────┐  ┌───────────────▼───────────────────┐
│  SQLite (data/etf_portfolio.db)  │  │  DuckDB (data/market_cache.duckdb)│
│  Portfolio & App State           │  │  Historical Market & Factor Data  │
│  • portfolio_meta, portfolios    │  │  • daily_prices (AV > yfinance)   │
│  • screened_etfs, trades         │  │  • factor_returns (Iter 2)        │
│  • analysis_snapshots, feed_posts│  └───────────────────────────────────┘
└──────────────────────────────────┘
```

## 3. Tech Stack & Conventions
- **Python (`>=3.13`, managed via `uv`):** `etf_utils/` + `api/` (FastAPI, `google-adk`, `uvicorn`, `scikit-learn`/`statsmodels` or `numpy`/`scipy` for ridge/OLS). Never use `pip`.
- **Frontend (`web/`):** React 19 + TypeScript + Vite + Tailwind CSS + Recharts (or Vega-Lite) for A2UI chart primitives.
- **Storage Split (Dual-DB Invariant):**
  - **SQLite (`data/etf_portfolio.db`, `etf_utils.database`):** All portfolio, screening, trade, version-lock, snapshot, and feed state (`portfolio_meta`, `raw_etf_data`, `screened_etfs`, `portfolios`, `benchmark_etfs`, `rebalancing_trades`, `analysis_snapshots`, `feed_posts`, `etf_factor_exposures`).
  - **DuckDB (`data/market_cache.duckdb`, `etf_utils.market_cache`):** All historical daily market & factor time-series data (`daily_prices`, and in Iteration 2 `factor_returns`), preferring `alphavantage` over spike-sanitized `yfinance` for fast offline-first analytics.
- **Testing:**
  - Python unit tests in `tests/` (`uv run pytest tests/ -v`, fast, mocked/offline).
  - Backend API tests via FastAPI `TestClient`.
  - Frontend unit/build checks (`npm run build`, `npm test` / Vitest).

## 4. Non-Negotiable Invariants
1. **Locked Years Immutable:** `portfolio_year=2025` is locked (`is_locked=1`). Never mutate 2025 rows. `2026` remains untouched unless explicitly modified by notebook 03.
2. **Existing Tests Must Pass:** All 117 existing unit tests in `tests/` must continue to pass without regression.
3. **No Arbitrary Code Execution from Agent:** The chat UI renders only declarative **A2UI** components from the registered catalog; the agent never emits raw `<script>` or unsanitized HTML.
4. **ISA Eligibility Preserved:** 2027 candidate ETFs must pass `platform_check` (InvestEngine / Trading212) and UCITS distributing rules (except accumulating ETCs for `preciousMetals` / `commodities`).
5. **External Link to Static Book:** The web dashboard header/nav includes a direct link to the published Jupyter Book (`https://nairraks.github.io/etf-isa-portfolio`).
