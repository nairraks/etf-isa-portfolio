"""Declarative Google A2UI surface builders for Iteration 1A."""

from __future__ import annotations

import uuid
from typing import Any


def _make_surface(
    surface_id: str,
    root_id: str,
    components: list[dict[str, Any]],
    data_model: dict[str, Any],
) -> dict[str, Any]:
    """Build a canonical A2UI v0.8-style surface bundle."""
    return {
        "surfaceId": surface_id,
        "surfaceUpdate": {
            "surfaceId": surface_id,
            "components": components,
        },
        "dataModelUpdate": {
            "surfaceId": surface_id,
            "contents": data_model,
        },
        "beginRendering": {
            "surfaceId": surface_id,
            "root": root_id,
        },
    }


def build_portfolio_summary_surface(
    summary: dict[str, Any],
    question_prompt: str = "",
) -> dict[str, Any]:
    """Build an A2UI surface for portfolio holdings and asset-class split."""
    year = summary["year"]
    sid = f"portfolio-summary-{year}-{uuid.uuid4().hex[:8]}"
    components = [
        {
            "id": "root",
            "component": {
                "Column": {
                    "children": ["summary_card", "snapshot_footer"],
                }
            },
        },
        {
            "id": "summary_card",
            "component": {
                "PortfolioComparisonCard": {
                    "title": f"{year} Portfolio Allocation & Holdings",
                    "year": year,
                    "isLocked": summary.get("is_locked", False),
                    "totalInvestment": summary.get("total_investment", 0.0),
                    "holdingsCount": summary.get("holdings_count", 0),
                    "assetClasses": summary.get("asset_classes", []),
                    "holdings": summary.get("holdings", []),
                }
            },
        },
        {
            "id": "snapshot_footer",
            "component": {
                "SnapshotActionFooter": {
                    "surfaceId": sid,
                    "portfolioYear": year,
                    "analysisType": "portfolio_summary",
                    "questionPrompt": question_prompt,
                    "suggestedTitle": f"FY{year} Portfolio Allocation Snapshot",
                    "suggestedTags": [str(year), "allocation", "holdings"],
                    "metricsSummary": {
                        "total_investment": summary.get("total_investment", 0.0),
                        "holdings_count": summary.get("holdings_count", 0),
                    },
                }
            },
        },
    ]
    return _make_surface(sid, "root", components, {"summary": summary})


def build_performance_risk_surface(
    perf: dict[str, Any],
    question_prompt: str = "",
) -> dict[str, Any]:
    """Build an A2UI surface for volatility, drawdown, Sharpe, and TWR risk analysis."""
    year = perf["year"]
    sid = f"perf-risk-{year}-{uuid.uuid4().hex[:8]}"
    metrics = perf.get("metrics", {})
    components = [
        {
            "id": "root",
            "component": {
                "Column": {
                    "children": ["risk_panel", "snapshot_footer"],
                }
            },
        },
        {
            "id": "risk_panel",
            "component": {
                "RiskDecompositionPanel": {
                    "title": f"{year} Performance, Volatility & Risk",
                    "year": year,
                    "periodStart": perf.get("start_date", ""),
                    "periodEnd": perf.get("end_date", ""),
                    "cumulativeReturnPct": metrics.get("cumulative_return_pct", 0.0),
                    "annualizedReturnPct": metrics.get("annualized_return_pct", 0.0),
                    "annualizedVolPct": metrics.get("annualized_vol_pct", 0.0),
                    "sharpeRatio": metrics.get("sharpe_ratio", 0.0),
                    "maxDrawdownPct": metrics.get("max_drawdown_pct", 0.0),
                    "benchmarkReturnPct": metrics.get("benchmark_return_pct"),
                    "beta": metrics.get("beta"),
                    "trackingErrorPct": metrics.get("tracking_error_pct"),
                    "informationRatio": metrics.get("information_ratio"),
                    "series": perf.get("series", []),
                }
            },
        },
        {
            "id": "snapshot_footer",
            "component": {
                "SnapshotActionFooter": {
                    "surfaceId": sid,
                    "portfolioYear": year,
                    "analysisType": "volatility_risk",
                    "questionPrompt": question_prompt,
                    "suggestedTitle": f"FY{year} Volatility & Risk Snapshot",
                    "suggestedTags": [str(year), "volatility", "risk", "sharpe"],
                    "metricsSummary": {
                        "cumulative_return_pct": metrics.get("cumulative_return_pct", 0.0),
                        "annualized_vol_pct": metrics.get("annualized_vol_pct", 0.0),
                        "sharpe_ratio": metrics.get("sharpe_ratio", 0.0),
                        "max_drawdown_pct": metrics.get("max_drawdown_pct", 0.0),
                    },
                }
            },
        },
    ]
    return _make_surface(sid, "root", components, {"performance": perf})


def build_screening_surface(
    screening: dict[str, Any],
    question_prompt: str = "",
) -> dict[str, Any]:
    """Build an A2UI surface for screened ETFs and platform eligibility."""
    year = screening["year"]
    sid = f"screening-{year}-{uuid.uuid4().hex[:8]}"
    components = [
        {
            "id": "root",
            "component": {
                "Column": {
                    "children": ["screening_card", "snapshot_footer"],
                }
            },
        },
        {
            "id": "screening_card",
            "component": {
                "PortfolioComparisonCard": {
                    "title": f"{year} Screened ETFs ({screening.get('count', 0)})",
                    "year": year,
                    "isLocked": True,
                    "totalInvestment": 0.0,
                    "holdingsCount": screening.get("count", 0),
                    "assetClasses": screening.get("by_asset_class", []),
                    "holdings": screening.get("etfs", []),
                }
            },
        },
        {
            "id": "snapshot_footer",
            "component": {
                "SnapshotActionFooter": {
                    "surfaceId": sid,
                    "portfolioYear": year,
                    "analysisType": "screening",
                    "questionPrompt": question_prompt,
                    "suggestedTitle": f"FY{year} Screened ETF Universe",
                    "suggestedTags": [str(year), "screening", "etfs"],
                    "metricsSummary": {"count": screening.get("count", 0)},
                }
            },
        },
    ]
    return _make_surface(sid, "root", components, {"screening": screening})


def build_monthly_pnl_surface(
    monthly_data: dict[str, Any],
    question_prompt: str = "",
) -> dict[str, Any]:
    """Build an A2UI surface for month-by-month PnL & return bar chart."""
    year = monthly_data["year"]
    sid = f"monthly-pnl-{year}-{uuid.uuid4().hex[:8]}"
    components = [
        {
            "id": "root",
            "component": {
                "Column": {
                    "children": ["monthly_chart", "snapshot_footer"],
                }
            },
        },
        {
            "id": "monthly_chart",
            "component": {
                "MonthlyPnlChart": {
                    "title": f"FY{year} Month-by-Month Return & P&L Breakdown",
                    "year": year,
                    "periodStart": monthly_data.get("start_date", ""),
                    "periodEnd": monthly_data.get("end_date", ""),
                    "totalReturnPct": monthly_data.get("total_return_pct", 0.0),
                    "months": monthly_data.get("months", []),
                }
            },
        },
        {
            "id": "snapshot_footer",
            "component": {
                "SnapshotActionFooter": {
                    "surfaceId": sid,
                    "portfolioYear": year,
                    "analysisType": "monthly_pnl",
                    "questionPrompt": question_prompt,
                    "suggestedTitle": f"FY{year} Monthly P&L Breakdown",
                    "suggestedTags": [str(year), "monthly-pnl", "performance"],
                    "metricsSummary": {
                        "total_return_pct": monthly_data.get("total_return_pct", 0.0),
                        "months_count": len(monthly_data.get("months", [])),
                    },
                }
            },
        },
    ]
    return _make_surface(sid, "root", components, {"monthly_pnl": monthly_data})


def build_asset_class_heatmap_surface(
    heatmap_data: dict[str, Any],
    question_prompt: str = "",
) -> dict[str, Any]:
    """Build an A2UI surface for asset-class monthly return heatmap and correlation matrix."""
    year = heatmap_data["year"]
    sid = f"asset-heatmap-{year}-{uuid.uuid4().hex[:8]}"
    components = [
        {
            "id": "root",
            "component": {
                "Column": {
                    "children": ["heatmap_card", "snapshot_footer"],
                }
            },
        },
        {
            "id": "heatmap_card",
            "component": {
                "AssetClassHeatmapCard": {
                    "title": f"FY{year} Asset-Class Monthly Returns & Correlation Matrix",
                    "year": year,
                    "periodStart": heatmap_data.get("start_date", ""),
                    "periodEnd": heatmap_data.get("end_date", ""),
                    "assetClasses": heatmap_data.get("asset_classes", []),
                    "matrix": heatmap_data.get("matrix", []),
                    "correlations": heatmap_data.get("correlations", []),
                    "negativePairs": heatmap_data.get("negative_pairs", []),
                }
            },
        },
        {
            "id": "snapshot_footer",
            "component": {
                "SnapshotActionFooter": {
                    "surfaceId": sid,
                    "portfolioYear": year,
                    "analysisType": "asset_class_heatmap",
                    "questionPrompt": question_prompt,
                    "suggestedTitle": f"FY{year} Asset-Class Heatmap & Correlations",
                    "suggestedTags": [str(year), "heatmap", "correlation", "asset-classes"],
                    "metricsSummary": {
                        "asset_classes": len(heatmap_data.get("asset_classes", [])),
                        "negative_pairs": len(heatmap_data.get("negative_pairs", [])),
                    },
                }
            },
        },
    ]
    return _make_surface(sid, "root", components, {"heatmap": heatmap_data})
