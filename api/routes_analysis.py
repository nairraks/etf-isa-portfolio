"""REST endpoints for 2025 (and future 2026) portfolio analysis tabs."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .services_analysis import (
    compare_2025_vs_2026_data,
    get_performance_and_risk_data,
    get_portfolio_summary_data,
    get_screening_data,
)

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.get("/compare/2025-2026")
def analysis_compare():
    return compare_2025_vs_2026_data()


@router.get("/{year}/summary")
def analysis_summary(year: int):
    if year not in (2025, 2026):
        raise HTTPException(status_code=400, detail="Only years 2025 and 2026 are supported in Iteration 1.")
    return get_portfolio_summary_data(year=year)


@router.get("/{year}/performance")
def analysis_performance(year: int):
    if year not in (2025, 2026):
        raise HTTPException(status_code=400, detail="Only years 2025 and 2026 are supported in Iteration 1.")
    return get_performance_and_risk_data(year=year)


@router.get("/{year}/screening")
def analysis_screening(year: int, asset_class: str | None = None):
    if year not in (2025, 2026):
        raise HTTPException(status_code=400, detail="Only years 2025 and 2026 are supported in Iteration 1.")
    return get_screening_data(year=year, asset_class=asset_class)
