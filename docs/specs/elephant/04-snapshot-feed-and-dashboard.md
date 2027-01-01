# Elephant Spec 04: Snapshot Publishing, Dashboard Feed & Static Book Link

## 1. Objective
Allow the user to capture any factor, volatility, risk, or 2027-planning insight from the chat interface as an immutable **Snapshot** and publish it to a **Dashboard Feed** of investment ideas and analyses, while connecting seamlessly to the existing Jupyter Book on GitHub Pages.

## 2. Snapshot Data Model (`data/etf_portfolio.db`)

### `analysis_snapshots`
| Column | Type | Description |
|---|---|---|
| `snapshot_id` | TEXT PK | UUIDv4 |
| `created_at` | TEXT | ISO-8601 UTC timestamp |
| `portfolio_year` | INTEGER | e.g., `2025`, `2026`, or `2027` |
| `question_prompt` | TEXT | User's original Q&A prompt |
| `analysis_type` | TEXT | `factor_exposure` \| `volatility_risk` \| `stress_test` \| `plan_2027` \| `attribution` |
| `a2ui_surface_json` | TEXT | Frozen A2UI JSON (`surfaceUpdate` + `dataModelUpdate`) |
| `metrics_summary_json` | TEXT | Key scalar metrics (vol, Sharpe, VaR, top factor) for feed filtering/sorting |

### `feed_posts`
| Column | Type | Description |
|---|---|---|
| `post_id` | TEXT PK | UUIDv4 |
| `snapshot_id` | TEXT FK | References `analysis_snapshots(snapshot_id)` |
| `title` | TEXT | User-edited headline |
| `thesis_markdown` | TEXT | User's investment idea / commentary |
| `tags_json` | TEXT | JSON array of tags (e.g., `["2027-plan", "volatility", "quality-tilt"]`) |
| `is_pinned` | INTEGER | `0` or `1` |
| `is_archived` | INTEGER | `0` or `1` |
| `published_at` | TEXT | ISO-8601 UTC timestamp |

## 3. REST API Endpoints (`api/`)
- `POST /api/snapshots` — Persist a frozen A2UI snapshot + optional immediate publish to `feed_posts`.
- `GET /api/feed?tag=&year=&type=&archived=0` — List feed posts joined with their frozen A2UI snapshot.
- `PATCH /api/feed/{post_id}` — Update title, thesis, tags, pin, or archive status.
- `POST /api/feed/{post_id}/promote-2027` — If snapshot contains a `plan_2027` allocation, save it as the `year=2027` draft in `portfolios`.
- `POST /api/feed/export-book` — (Optional helper) Exports pinned/selected feed posts to `content/97_investment_feed.md` for Jupyter Book inclusion.

## 4. Dashboard Tabs, Feed UX & GitHub Pages Link
- **Top Navigation Bar:**
  - **Iteration 1A Tabs (First):** **2025 Analysis** | **Analyst Chat** | **Dashboard Feed**
  - **Iteration 1B Tab (Next):** **2026 Analysis** (plus 2025-vs-2026 comparison)
  - **Iteration 2 Tab (Later):** **Factor Analysis** (Barra risk decomposition & April 2027 planning)
  - **External Link Badge:** **Jupyter Book (GitHub Pages)** -> `https://nairraks.github.io/etf-isa-portfolio` (opens in new tab).
- **2025 Analysis Tab (Iteration 1A) & 2026 Analysis Tab (Iteration 1B):**
  - Powered directly by existing `etf_utils` (`database.load_portfolio()`, `load_screened_etfs()`, `load_rebalancing_trades()`, `metrics.py`, `backtesting.py`).
  - Displays holdings & asset-class weights, TWR/MWR & blended-benchmark comparison, rolling volatility/Sharpe/beta, and (in 1B) 2025-vs-2026 counterfactual metrics.
- **Feed Features:**
  - Filter by `portfolio_year` (`2025`, `2026`, `2027`), `analysis_type`, or `#tag`.
  - Each Feed Card renders the **exact frozen A2UI surface** interactively (using the same A2UI React renderer as Chat) alongside the user's thesis.
  - **Side-by-Side Compare:** Select any 2 snapshots in the feed to compare their metrics and factor profiles.
