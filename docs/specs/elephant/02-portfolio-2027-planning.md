# Elephant Spec 02: 2027 Portfolio Planning (Preserving 2026 Split)

## 1. Objective
Design the `portfolio_year = 2027` portfolio construction and comparison workflow so that it **preserves the 2026 4-asset-class split** while using **factor-based risk & return optimization** to improve expected risk-adjusted returns.

## 2. Baseline 2026 Split (Observed in `data/etf_portfolio.db`)
The 2026 portfolio (`17` ETFs) has the following asset-class allocation:

| Asset Class | 2026 Cash Weight (`final_cash_weights`) | 2026 Risk Weight (`final_risk_weights`) | ETF Count |
|---|---:|---:|---:|
| `equity` | 51.0% | 67.03% | 8 |
| `bonds` | 43.0% | 18.80% | 4 |
| `commodities` | 4.0% | 8.75% | 3 |
| `preciousMetals` | 2.0% | 5.42% | 2 |

For **2027**, the optimizer preserves these target asset-class bands (default: exact 2026 cash weights `51 / 43 / 4 / 2` with optional configurable tolerance $\pm 3\%$, or matching risk-weight targets) unless the user explicitly overrides them in a what-if simulation.

## 3. Factor-Tilted 2027 Optimization
Within each asset class, instead of relying solely on trailing 1y/3y/5y return-per-risk ratios:
1. **Candidate Universe:** Screened ETFs from `screened_etfs` (InvestEngine/Trading212 eligible, distributing for equity/bonds, accumulating ETCs allowed for commodities/preciousMetals), plus optional factor-ETF candidates (e.g., Quality, Value, Momentum, Minimum Volatility UCITS ETFs).
2. **Objective Function:** Maximize factor-adjusted Sharpe / Information Ratio subject to:
   - Asset-class weight constraints (preserving 2026 split)
   - Max single-ETF cap (e.g., $\le 20\%$) & min position floor ($\ge 1\%$)
   - **Factor Exposure Guardrails:** Cap unintended concentration (e.g., `FX_GBP` or single-factor risk contribution $\le 45\%$ of systematic risk) while permitting positive tilts toward `RMW` (Quality), `UMD` (Momentum), and `HML` (Value).
   - **Turnover / Rebalancing Awareness:** Optionally penalize turnover relative to `2026` holdings.

## 4. Versioning, Timeline & Comparison
- **Target Implementation Window:** **April 2027** (aligned with the UK Stocks & Shares ISA tax-year reset).
- `portfolio_meta` gains `year = 2027` (`is_locked = 0`, mutable planning draft).
- Between now and April 2027, `save_portfolio(df, year=2027)` persists iterative candidate 2027 portfolios for factor analysis and what-if testing; `lock_portfolio(2027)` is only invoked once the April 2027 ISA allocation is executed.
- **3-Year Comparison:** All analytics & UI tools support comparing `2025` (locked) vs `2026` (current) vs `2027` (draft/proposed) on:
  - Expected/historical return, annualized volatility, Sharpe, Max Drawdown, VaR/CVaR (95%)
  - Factor exposure profile ($b_p$) and factor risk contributions
  - Asset-class and regional breakdown
