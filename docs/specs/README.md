# Elephant & Goldfish Design Specifications

This directory contains the spec-driven design documentation for the `etf-isa-portfolio` Web Dashboard, Google ADK + AG-UI + A2UI Chat, Snapshot Feed, and Factor/Barra Analysis initiative.

## Phased Delivery Strategy

- **Iteration 1A (Vertical Slice — 2025 Tab First + ADK/AG-UI/A2UI + Feed):**
  - Ships the React + FastAPI web app with the **2025 Analysis** tab (locked FY25 portfolio, TWR/MWR, blended benchmark, volatility/Sharpe/drawdown), **Analyst Chat** (Google ADK + AG-UI + A2UI scoped to 2025), **Dashboard Feed** (snapshots), and the static GitHub Pages book link.
  - **Goal:** Verify the end-to-end ADK + AG-UI + A2UI + Feed experience on `2025` first.
- **Iteration 1B (Add 2026 Analysis Tab & 2025-vs-2026 Comparison):**
  - Adds the **2026 Analysis** tab (`51/43/4/2` 4-asset-class portfolio, screening rankings, live performance) and `compare_2025_vs_2026` counterfactual tools/surfaces.
- **Iteration 2 ("Factor Analysis" Tab + Barra Model + April 2027 Planning):**
  - Adds the open-source Barra-style factor engine, volatility/stress-test factor scenarios, and an extra **Factor Analysis** tab (+ April 2027 planning) into the existing dashboard.

---

## Spec Index

### Elephant Specs (`docs/specs/elephant/`)
- [00-system-architecture.md](./elephant/00-system-architecture.md) — Topology, Iteration 1 vs. Iteration 2 boundaries, invariants
- [01-factor-and-barra-model.md](./elephant/01-factor-and-barra-model.md) — *(Iteration 2)* Open-source Barra-style factor model ($\Sigma = B \Sigma_f B^T + \Delta$)
- [02-portfolio-2027-planning.md](./elephant/02-portfolio-2027-planning.md) — *(Iteration 2)* April 2027 planning preserving the 2026 4-class split
- [03-agui-a2ui-protocol.md](./elephant/03-agui-a2ui-protocol.md) — Google ADK agent, AG-UI SSE transport, A2UI component catalog (Iter 1 & Iter 2)
- [04-snapshot-feed-and-dashboard.md](./elephant/04-snapshot-feed-and-dashboard.md) — Tabs (`2025 Analysis`, `2026 Analysis`, `Analyst Chat`, `Dashboard Feed`, Iter 2 `Factor Analysis`), Snapshot immutability, GitHub Pages link

### Goldfish Specs (`docs/specs/goldfish/`)

#### Iteration 1 — Web Dashboard (2025 & 2026 Analysis + ADK/AG-UI/A2UI + Feed)
| ID | Title | Primary Ownership | Depends On |
|---|---|---|---|
| `GF-03a` (part of `GF-03`) | Snapshot & Feed DB Tables (`analysis_snapshots`, `feed_posts`) | `etf_utils/database.py`, `data/schema.sql` | — |
| `GF-05` | Google ADK + AG-UI FastAPI Server (2025/2026 tools + Feed REST) | `api/` (excluding `api/a2ui/`) | `GF-03a` |
| `GF-06` | Google A2UI Surface Builder & React Renderer | `api/a2ui/`, `web/src/a2ui/` | `GF-05` |
| `GF-07` | React Chat Workspace & Snapshot Capture | `web/src/chat/`, `web/src/App.tsx` | `GF-06` |
| `GF-08` | Dashboard Tabs (`2025 Analysis`, `2026 Analysis`, `Dashboard Feed`) & Book Link | `web/src/feed/`, `web/src/analysis/`, `web/src/components/TopNav.tsx` | `GF-03a`, `GF-06`, `GF-07` |

#### Iteration 2 — "Factor Analysis" Tab, Barra Model & April 2027 Planning
| ID | Title | Primary Ownership | Depends On |
|---|---|---|---|
| `GF-01` | Factor Data Ingestion & Caching | `etf_utils/factor_data.py` | — |
| `GF-02` | Barra-Style Factor Risk & Attribution Engine | `etf_utils/factors.py` | `GF-01` |
| `GF-03` | Factor DB Tables & April 2027 Optimizer | `etf_utils/database.py`, `etf_utils/optimizer_2027.py`, `data/schema.sql` | `GF-02` |
| `GF-04` | Volatility, Tail-Risk & Factor Stress-Test Q&A | `etf_utils/risk_scenarios.py` | `GF-02`, `GF-03` |
| `Iter 2 UI/API` | Wire `Factor Analysis` tab + Factor ADK tools + A2UI Factor surfaces | `api/`, `web/src/factors/` | `GF-04`, Iter 1 |
