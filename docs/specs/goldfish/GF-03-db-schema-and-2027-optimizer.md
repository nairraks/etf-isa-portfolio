# Goldfish Spec GF-03: SQLite Schema Extensions & 2027 Optimizer

- **Parent Elephant Specs:** [02-portfolio-2027-planning.md](../elephant/02-portfolio-2027-planning.md), [04-snapshot-feed-and-dashboard.md](../elephant/04-snapshot-feed-and-dashboard.md)
- **Dependencies:** `GF-02`
- **File Ownership:**
  - Modify: `data/schema.sql`
  - Modify: `etf_utils/database.py`
  - Create: `etf_utils/optimizer_2027.py`
  - Create: `tests/test_optimizer_2027.py`
  - Modify: `tests/test_database.py` (add tests for new tables; keep all existing tests passing)

## Scope & Responsibilities
1. **SQLite Schema (`init_db()`):** Add 4 new tables idempotently (`CREATE TABLE IF NOT EXISTS`):
   - `factor_returns`, `etf_factor_exposures`, `analysis_snapshots`, `feed_posts`.
   - Seed `portfolio_meta` row for `year = 2027` (`is_locked = 0`, mutable planning draft ahead of April 2027 ISA deployment) without touching `2025` or `2026`.
2. **DB CRUD Functions in `etf_utils/database.py`:**
   - `save_factor_returns()`, `load_factor_returns()`
   - `save_etf_exposures()`, `load_etf_exposures()`
   - `save_snapshot()`, `load_snapshot()`
   - `publish_feed_post()`, `list_feed_posts()`, `update_feed_post()`
3. **2027 Factor-Tilted Optimizer (`etf_utils/optimizer_2027.py`):**
   - Preserves 2026 4-asset-class split (`51% equity / 43% bonds / 4% commodities / 2% preciousMetals`, configurable tolerance).
   - Optimizes weights over `screened_etfs` using `scipy.optimize.minimize` to maximize factor-adjusted Sharpe subject to max position cap, min floor, and factor-risk concentration guardrails.
   - Provides `compare_portfolio_years(years=[2025, 2026, 2027])`.

## Acceptance Gate
- `uv run pytest tests/test_database.py tests/test_optimizer_2027.py -v` passes.
- All 117 existing unit tests pass with zero regressions.
- Optimizer output weights sum to `100.0%` and respect 2026 asset-class bands within tolerance.
