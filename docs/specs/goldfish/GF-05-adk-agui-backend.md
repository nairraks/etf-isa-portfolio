# Goldfish Spec GF-05: Google ADK + AG-UI FastAPI Server

- **Parent Elephant Spec:** [03-agui-a2ui-protocol.md](../elephant/03-agui-a2ui-protocol.md), [04-snapshot-feed-and-dashboard.md](../elephant/04-snapshot-feed-and-dashboard.md)
- **Iteration:** 1 (no dependency on Factor/Barra engine)
- **Dependencies:** `analysis_snapshots` & `feed_posts` DB tables (`GF-03a`)
- **File Ownership:**
  - Create: `api/__init__.py`
  - Create: `api/main.py`
  - Create: `api/agent.py`
  - Create: `api/agui_stream.py`
  - Create: `api/routes_analysis.py` (REST endpoints for 2025 & 2026 analysis tabs)
  - Create: `api/routes_feed.py`
  - Create: `tests/test_api.py`
  - Modify: `pyproject.toml` (add `fastapi`, `uvicorn`, `google-adk`, `sse-starlette`)

## Scope & Responsibilities
1. **Google ADK Agent (`api/agent.py`):** Define `etf_portfolio_analyst` using `google-adk` with deterministic tools wrapping existing `etf_utils`:
   - *Iteration 1A:* `get_portfolio_summary(year=2025)`, `get_portfolio_performance_and_risk(year=2025)`, `get_screening_details(year=2025)`, `create_snapshot_draft(...)`.
   - *Iteration 1B:* Enable `year=2026` + `compare_2025_vs_2026()`.
2. **Analysis REST Routes (`api/routes_analysis.py`):** Expose `GET /api/analysis/{year}/summary` and `GET /api/analysis/{year}/performance` (serving `2025` in Iteration 1A; adding `2026` & `GET /api/analysis/compare/2025-2026` in Iteration 1B).
3. **AG-UI SSE Endpoint (`POST /api/agent/chat`):** Stream ADK responses as AG-UI protocol events (`RUN_STARTED`, `TEXT_MESSAGE_*`, `TOOL_CALL_*`, `STATE_DELTA`, `CUSTOM` for A2UI, `RUN_FINISHED`).
4. **Snapshot & Feed REST Routes (`api/routes_feed.py`):**
   - `POST /api/snapshots`
   - `GET /api/feed`
   - `PATCH /api/feed/{post_id}`
   - `POST /api/feed/export-book`

## Acceptance Gate
- `uv run pytest tests/test_api.py -v` passes using FastAPI `TestClient` with mocked ADK runner verifying AG-UI SSE event ordering and Snapshot/Feed CRUD round-trips.
