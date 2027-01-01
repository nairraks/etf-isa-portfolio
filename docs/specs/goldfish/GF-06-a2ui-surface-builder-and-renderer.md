# Goldfish Spec GF-06: Google A2UI Surface Builder & React Renderer

- **Parent Elephant Spec:** [03-agui-a2ui-protocol.md](../elephant/03-agui-a2ui-protocol.md)
- **Dependencies:** `GF-05`
- **File Ownership:**
  - Create: `api/a2ui/__init__.py`
  - Create: `api/a2ui/surfaces.py`
  - Create: `web/src/a2ui/types.ts`
  - Create: `web/src/a2ui/A2UIRenderer.tsx`
  - Create: `web/src/a2ui/components/*.tsx` (6 catalog components)

## Scope & Responsibilities
1. **Backend A2UI Surface Builders (`api/a2ui/surfaces.py`):** Convert tool outputs (`FactorExposureResult`, `RiskDecomposition`, `StressTestReport`, `PortfolioComparison`) into valid A2UI JSON messages (`surfaceUpdate`, `dataModelUpdate`, `beginRendering`).
2. **Frontend A2UI Renderer (`web/src/a2ui/A2UIRenderer.tsx`):** Safely render registered A2UI component types:
   - `PortfolioComparisonCard`
   - `FactorExposureChart`
   - `RiskDecompositionPanel`
   - `StressScenarioTable`
   - `AllocationSimulator2027`
   - `SnapshotActionFooter`
3. **Action Dispatching:** Wire interactive A2UI controls (slider changes, "Re-run Stress", "Publish Snapshot") back to AG-UI / REST callbacks.

## Acceptance Gate
- Every A2UI surface produced by `api/a2ui/surfaces.py` validates against a shared JSON schema / TypeScript type.
- `npm run build` and component unit tests pass in `web/`.
