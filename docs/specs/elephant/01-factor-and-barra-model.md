# Elephant Spec 01: Open-Source Barra-Style Factor Model

## 1. Objective
Provide institutional-grade, Barra-style factor exposure estimation, risk decomposition, and return attribution for the UK UCITS ETF portfolio using **open-source factor data** (with an optional CSV adapter for licensed Barra exports).

## 2. Factor Universe (11 Core Factors)

### 2.1 Equity Style & Market Factors (Open Academic Data)
Sourced from **Kenneth French Data Library** (Developed / Global / Europe / EM daily & monthly CSVs) and **AQR** open factor datasets (cached locally in `data/factors/` and `factor_returns` table):
1. `MKT_RF` — Global/Developed Equity Market excess return
2. `SMB` — Size (Small Minus Big)
3. `HML` — Value (High Minus Low)
4. `RMW` — Profitability / Quality (Robust Minus Weak)
5. `CMA` — Investment / Conservative (Conservative Minus Aggressive)
6. `UMD` — Momentum (Up Minus Down)

### 2.2 Fixed Income, Real-Asset & Currency Factors (Market Proxies)
Constructed deterministically from `DataProvider` (yfinance / AlphaVantage) + `FRED_API_KEY` (SONIA/Treasury yields):
7. `TERM` — Duration / Term premium (long-dated sovereigns minus cash/SONIA)
8. `CREDIT` — Credit spread excess return (IG corporate bond ETF minus duration-matched sovereigns)
9. `INFL` — Inflation breakeven proxy (index-linked gilts/TIPS minus nominal sovereigns)
10. `CMDTY_GOLD` — Broad commodities (`CMOP.L`) & gold (`SGLN.L`) orthogonalized real-asset factor
11. `FX_GBP` — GBP/USD + GBP/EUR basket return (captures unhedged currency exposure of LSE-listed UCITS ETFs)

### 2.3 Optional Licensed Barra Adapter
- `BarraLoader` reads standardized CSVs from `data/factors/barra/` (`exposures.csv`, `covariance.csv`, `specific_risk.csv`) if present, allowing drop-in replacement without changing downstream consumers.

## 3. Mathematical Specification

### 3.1 Return Alignment & Currency
- All ETF prices from `DataProvider` are converted/aligned to **GBP** total/price returns (matching ISA base currency) at daily and monthly frequencies.
- Risk-free rate $R_f$ uses `calculate_dynamic_rfr()` (SONIA via FRED) with `RISK_FREE_RATE` fallback.

### 3.2 Factor Exposure Estimation ($B$)
For each ETF $i$, estimate factor loadings $\beta_{i,k}$ over a rolling window (default 252 trading days or 36 months) via **Ridge-regularized OLS** (L2 penalty $\lambda$ tuned to prevent multicollinearity between `MKT_RF`, `TERM`, and `FX_GBP`):
$$R_{i,t} - R_{f,t} = \alpha_i + \sum_{k=1}^{K} \beta_{i,k} F_{k,t} + \epsilon_{i,t}$$

### 3.3 Barra Structural Risk Decomposition
Given portfolio weights vector $w \in \mathbb{R}^N$, ETF factor exposure matrix $B \in \mathbb{R}^{N \times K}$, factor covariance matrix $\Sigma_f \in \mathbb{R}^{K \times K}$ (with optional EWMA decay $\lambda = 0.94$), and diagonal idiosyncratic variance matrix $\Delta = \text{diag}(\sigma_{\epsilon,1}^2, \dots, \sigma_{\epsilon,N}^2)$:
- **Portfolio Factor Exposure:** $b_p = B^T w \in \mathbb{R}^K$
- **Total Portfolio Variance:**
  $$\sigma_p^2 = w^T (B \Sigma_f B^T + \Delta) w = \underbrace{b_p^T \Sigma_f b_p}_{\text{Systematic Variance}} + \underbrace{w^T \Delta w}_{\text{Specific Variance}}$$
- **Factor Marginal Contribution to Risk (MCTR):**
  $$\text{MCTR}_f = \frac{\Sigma_f b_p}{\sigma_p}, \quad \text{RC}_{f,k} = b_{p,k} \cdot \text{MCTR}_{f,k}$$
  where $\sum_{k=1}^K \text{RC}_{f,k} + \text{RC}_{\text{specific}} = \sigma_p$.

### 3.4 Factor Return Attribution
Over any period $[t_0, t_1]$ (e.g., FY2025, YTD 2026):
$$R_p = \sum_{k=1}^K b_{p,k} F_k + \alpha_p + \text{interaction/residual}$$

## 4. Persistence (`data/market_cache.duckdb` + `data/etf_portfolio.db`)
- **DuckDB (`data/market_cache.duckdb`):** `daily_prices(ticker, date, close, source, cached_at)` and `factor_returns(date, factor_name, return_value, frequency, source, updated_at)` — columnar time-series storage.
- **SQLite (`data/etf_portfolio.db`):** `etf_factor_exposures(ticker, as_of_date, factor_name, beta, t_stat, r_squared, specific_vol, model_version)` — portfolio-linked metadata.
