# Goldfish Spec GF-02: Barra-Style Factor Risk & Attribution Engine

- **Parent Elephant Spec:** [01-factor-and-barra-model.md](../elephant/01-factor-and-barra-model.md)
- **Dependencies:** `GF-01`
- **File Ownership:**
  - Create: `etf_utils/factors.py`
  - Create: `tests/test_factors.py`

## Scope & Responsibilities
1. **ETF Return Alignment:** Convert ETF price series from `DataProvider` to GBP-adjusted excess returns aligned with `get_factor_matrix()`.
2. **Ridge-Regularized Factor Regression:** Estimate per-ETF factor loadings ($\beta_{i,k}$), $t$-stats, $R^2$, and specific volatility ($\sigma_{\epsilon,i}$) over configurable rolling windows (default 252d).
3. **Barra Structural Risk Decomposition:** Compute factor covariance $\Sigma_f$ (sample or EWMA $\lambda=0.94$), portfolio factor exposure $b_p = B^T w$, total variance $\sigma_p^2 = b_p^T \Sigma_f b_p + w^T \Delta w$, and Marginal Contribution to Risk (MCTR) per factor and per ETF.
4. **Return Attribution:** Decompose historical portfolio return over `[start_date, end_date]` into factor contributions + residual $\alpha$.

## Public Interface
- `estimate_etf_exposures(tickers: list[str], factor_df: pd.DataFrame, window: int = 252, ridge_alpha: float = 1.0) -> FactorExposureResult`
- `decompose_portfolio_risk(weights: pd.Series, exposures: FactorExposureResult, factor_cov: pd.DataFrame) -> RiskDecomposition`
- `attribute_portfolio_returns(weights: pd.Series, etf_returns: pd.DataFrame, factor_df: pd.DataFrame, exposures: FactorExposureResult) -> ReturnAttribution`

## Acceptance Gate
- `uv run pytest tests/test_factors.py -v` passes with synthetic factor/ETF datasets verifying:
  - Sum of factor risk contributions + specific risk contribution equals total portfolio volatility $\sigma_p$ within `1e-6`.
  - Pure single-factor synthetic ETF recovers $\beta \approx 1.0$ and $R^2 > 0.95$.
