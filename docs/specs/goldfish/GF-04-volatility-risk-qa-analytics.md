# Goldfish Spec GF-04: Volatility, Tail-Risk & Stress-Test Q&A Analytics

- **Parent Elephant Spec:** [01-factor-and-barra-model.md](../elephant/01-factor-and-barra-model.md), [03-agui-a2ui-protocol.md](../elephant/03-agui-a2ui-protocol.md)
- **Dependencies:** `GF-02`, `GF-03`
- **File Ownership:**
  - Create: `etf_utils/risk_scenarios.py`
  - Create: `tests/test_risk_scenarios.py`

## Scope & Responsibilities
Provide deterministic, fast risk & volatility Q&A primitives consumed by the Google ADK agent:
1. **Volatility & Tail Risk:** Historical & factor-implied volatility, rolling 30d/90d/252d vol, parametric & historical VaR(95%, 99%), CVaR (Expected Shortfall), and max drawdown attribution by ETF & factor.
2. **Factor Stress Scenarios:** Given a shock dictionary (e.g., `{"MKT_RF": -0.15, "TERM": -0.05, "FX_GBP": 0.05}`), propagate shocks through $b_p = B^T w$ to compute shocked portfolio P&L, per-ETF impact, and post-shock volatility.
3. **Preset Stress Library:**
   - `rate_hike_100bps`
   - `equity_drawdown_15pct`
   - `gbp_rally_10pct`
   - `stagflation_shock`
   - `value_momentum_rotation`

## Public Interface
- `compute_volatility_and_tail_risk(year: int, confidence: float = 0.95) -> VolatilityRiskReport`
- `run_factor_stress_test(year: int, shocks: dict[str, float] | None = None, preset: str | None = None) -> StressTestReport`
- `list_stress_presets() -> list[dict]`

## Acceptance Gate
- `uv run pytest tests/test_risk_scenarios.py -v` passes with deterministic synthetic fixtures.
- CVaR >= VaR invariant verified for all test cases.
