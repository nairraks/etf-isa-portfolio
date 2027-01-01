# Goldfish Spec GF-01: Factor Data Ingestion & Caching

- **Parent Elephant Spec:** [01-factor-and-barra-model.md](../elephant/01-factor-and-barra-model.md)
- **Dependencies:** None
- **File Ownership:**
  - Create: `etf_utils/factor_data.py`
  - Create: `tests/test_factor_data.py`
  - Update: `pyproject.toml` (only if adding `pandas-datareader` or `statsmodels`; prefer pure `requests` + `pandas` + `zipfile` for Ken French CSVs)

## Scope & Responsibilities
1. **Ken French Data Library Fetcher:** Download and parse Developed/Global 5-Factor (`MKT_RF`, `SMB`, `HML`, `RMW`, `CMA`) + Momentum (`UMD`) CSVs into normalized decimal returns, cached under `data/factors/`.
2. **AQR Open Factor Loader (optional/graceful fallback):** Load `BAB` and `QMJ` if available/cached.
3. **Market-Proxy Factor Builder:** Construct `TERM`, `CREDIT`, `INFL`, `CMDTY_GOLD`, and `FX_GBP` daily/monthly excess returns using existing `DataProvider` and `calculate_dynamic_rfr()`.
4. **Optional `BarraLoader`:** Read standardized CSVs from `data/factors/barra/` when present; return `None` otherwise.
5. **DB Caching:** Persist/load via `save_factor_returns()` / `load_factor_returns()` (or return DataFrames ready for `GF-03`).

## Public Interface
- `fetch_french_factors(universe: str = "developed", frequency: str = "daily", force_refresh: bool = False) -> pd.DataFrame`
- `build_macro_and_asset_factors(start_date: str, end_date: str, frequency: str = "daily") -> pd.DataFrame`
- `get_factor_matrix(start_date: str, end_date: str, frequency: str = "daily") -> pd.DataFrame`
- `load_barra_csvs(barra_dir: Path | None = None) -> BarraDataset | None`

## Acceptance Gate
- `uv run pytest tests/test_factor_data.py -v` passes completely offline using mocked HTTP/DataProvider fixtures.
- All factor columns match the 11-factor schema in Elephant Spec 01, indexed by UTC/ISO `date`.
