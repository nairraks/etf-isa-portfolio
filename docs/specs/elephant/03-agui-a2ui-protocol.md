# Elephant Spec 03: Google ADK + AG-UI + A2UI Protocol

## 1. Objective
Enable conversational, interactive portfolio, factor, and volatility/risk Q&A using **Google ADK** as the agent runtime, **AG-UI** as the streaming transport protocol, and **Google A2UI** as the declarative UI protocol.

## 2. Backend Agent Runtime (Google ADK)
- **Agent Name:** `etf_portfolio_analyst` (built with `google-adk`, using Gemini model configured via `GEMINI_API_KEY` / Vertex AI).
- **Iteration 1 Deterministic Toolset (Existing Notebook / `etf_utils` Data):**
  1. `get_portfolio_summary(year: int)` — Holdings, asset-class split, cash/risk weights (`2025` or `2026`).
  2. `get_portfolio_performance_and_risk(year: int)` — Return, annualized volatility, Sharpe, max drawdown, beta, tracking error, information ratio (`metrics.py` + `backtesting.py`).
  3. `compare_2025_vs_2026()` — 2025 locked vs. 2026 portfolio weights, risk/return metrics, and counterfactual comparison (mirroring notebook `05_backtesting`).
  4. `get_screening_details(year: int, asset_class: str | None)` — Screened ETFs, TER, region, InvestEngine/Trading212 availability.
  5. `create_snapshot_draft(title: str, thesis: str, tags: list[str], surface_payload: dict)` — Prepares a snapshot for user confirmation/publishing.
- **Iteration 2 Deterministic Toolset (Factor & Barra + April 2027):**
  6. `get_factor_exposures(year: int, frequency: str)` — Factor betas ($B$), $R^2$, systematic vs. specific vol.
  7. `get_factor_attribution(year: int, start_date: str, end_date: str)` — Factor return attribution vs. $\alpha$.
  8. `run_stress_scenario(year: int, shocks: dict[str, float])` — Factor shock simulation (e.g., `{"TERM": -0.05, "MKT_RF": -0.15, "FX_GBP": 0.05}`).
  9. `simulate_2027_portfolio(tilts: dict[str, float], preserve_2026_split: bool)` — Runs `optimizer_2027` and returns 2026-vs-2027 comparison.

## 3. AG-UI Streaming Transport (`POST /api/agent/chat`)
The FastAPI endpoint translates Google ADK events into standard **AG-UI** Server-Sent Events (SSE):
- `RUN_STARTED` / `RUN_FINISHED` / `RUN_ERROR`
- `TEXT_MESSAGE_START` / `TEXT_MESSAGE_CONTENT` / `TEXT_MESSAGE_END`
- `TOOL_CALL_START` / `TOOL_CALL_ARGS` / `TOOL_CALL_END`
- `STATE_SNAPSHOT` / `STATE_DELTA` (tracks active `portfolio_year`, active scenario, latest A2UI surface ID)
- `CUSTOM` event (`name: "a2ui"`) carrying A2UI JSON messages (`surfaceUpdate`, `dataModelUpdate`, `beginRendering`).

## 4. Google A2UI Declarative Component Catalog
The React A2UI renderer (`web/src/a2ui/`) maps declarative A2UI component types to vetted, interactive React components:

| A2UI Component Type | Props / Data Model | Interactive Capabilities |
|---|---|---|
| `PortfolioComparisonCard` | `years`, `metrics` (return, vol, Sharpe, VaR) | Toggle cash vs. risk weights |
| `FactorExposureChart` | `factors[]`, `betas[]`, `mctr[]` | Switch between Exposure ($\beta$) and Risk Contribution (%) |
| `RiskDecompositionPanel` | `total_vol`, `systematic_vol`, `specific_vol`, `var_95`, `cvar_95` | Drill down into top risk-contributing ETFs |
| `StressScenarioTable` | `scenarios[]` (baseline vs. shocked P&L & vol) | Adjust shock sliders & re-run via AG-UI action |
| `AllocationSimulator2027` | `sleeves[]`, `factor_tilts{}` | Interactive sliders preserving 2026 split; "Apply to 2027 Draft" |
| `SnapshotActionFooter` | `snapshot_id`, `suggested_title`, `tags[]` | Opens inline thesis editor -> **"Publish to Feed"** |
