# Goldfish Spec GF-07: React Chat Workspace & Snapshot Capture

- **Parent Elephant Spec:** [03-agui-a2ui-protocol.md](../elephant/03-agui-a2ui-protocol.md), [04-snapshot-feed-and-dashboard.md](../elephant/04-snapshot-feed-and-dashboard.md)
- **Dependencies:** `GF-06`
- **File Ownership:**
  - Create: `web/package.json`, `web/tsconfig.json`, `web/vite.config.ts`, `web/index.html`
  - Create: `web/src/App.tsx`, `web/src/main.tsx`
  - Create: `web/src/chat/ChatWorkspace.tsx`
  - Create: `web/src/chat/useAguiStream.ts`
  - Create: `web/src/chat/SnapshotModal.tsx`

## Scope & Responsibilities
1. **AG-UI Client Hook (`useAguiStream.ts`):** Connects to `POST /api/agent/chat` via SSE, parses AG-UI events, maintains streaming assistant text, tool-call status pills, shared state (`portfolio_year`), and A2UI surfaces.
2. **Chat Workspace (`ChatWorkspace.tsx`):**
   - Portfolio year selector (`2025`, `2026`, `2027 Draft`).
   - Guided Volatility & Risk Q&A starter chips (e.g., *"Decompose 2026 factor risk"*, *"Stress test +100bps rates"*, *"Optimize 2027 keeping 2026 split"*).
   - Inline `A2UIRenderer` for every agent-emitted surface.
3. **Snapshot Capture Modal (`SnapshotModal.tsx`):** Triggered from any A2UI `SnapshotActionFooter`, allowing the user to edit Title, Thesis (Markdown), and Tags before calling `POST /api/snapshots`.

## Acceptance Gate
- `npm run build` succeeds with zero TypeScript errors.
- Vitest test verifies AG-UI SSE parsing and SnapshotModal submission payload.
