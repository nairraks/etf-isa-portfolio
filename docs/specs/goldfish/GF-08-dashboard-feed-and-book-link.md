# Goldfish Spec GF-08: Dashboard Feed UI & GitHub Pages Link

- **Parent Elephant Spec:** [04-snapshot-feed-and-dashboard.md](../elephant/04-snapshot-feed-and-dashboard.md)
- **Iteration:** 1 (Factor Analysis tab will be added in Iteration 2)
- **Dependencies:** `GF-03a`, `GF-05`, `GF-06`, `GF-07`
- **File Ownership:**
  - Create: `web/src/analysis/YearAnalysisTab.tsx` (reusable for **2025 Analysis** and **2026 Analysis** tabs)
  - Create: `web/src/feed/DashboardFeed.tsx`
  - Create: `web/src/feed/FeedCard.tsx`
  - Create: `web/src/feed/CompareSnapshotsModal.tsx`
  - Create: `web/src/components/TopNav.tsx`

## Scope & Responsibilities
1. **Top Navigation (`TopNav.tsx`):**
   - *Iteration 1A Tabs:* **2025 Analysis** | **Analyst Chat** | **Dashboard Feed**
   - *Iteration 1B Tab:* **2026 Analysis** (added once 1A is verified)
   - *Iteration 2 Tab:* **Factor Analysis** (placeholder/extension slot)
   - Direct external link badge to the static Jupyter Book: `https://nairraks.github.io/etf-isa-portfolio` (`target="_blank" rel="noopener noreferrer"`).
2. **Year Analysis Tab (`YearAnalysisTab.tsx`):**
   - Fetches `/api/analysis/{year}/summary` and `/api/analysis/{year}/performance` (starting with `year=2025` in Iteration 1A; reused for `year=2026` in Iteration 1B).
   - Renders holdings breakdown, asset-class split, TWR/MWR & blended-benchmark chart, and rolling volatility/Sharpe/beta.
3. **Dashboard Feed (`DashboardFeed.tsx` & `FeedCard.tsx`):**
   - Fetches `GET /api/feed` with filters for `portfolio_year`, `analysis_type`, `tag`, and pinned/archived state.
   - Renders each post's title, thesis, tags, timestamp, and **frozen A2UI surface** via `A2UIRenderer` in read-only/interactive-inspect mode.
   - Actions: Pin/Unpin, Archive, and **Export to Book** (`POST /api/feed/export-book`).
4. **Side-by-Side Comparison (`CompareSnapshotsModal.tsx`):** Select 2 feed cards to compare scalar metrics side by side.

## Acceptance Gate
- `npm run build` and Vitest feed-filtering/comparison tests pass.
- TopNav renders the live link to `https://nairraks.github.io/etf-isa-portfolio`.
