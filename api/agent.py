"""Google ADK portfolio analyst agent (with deterministic offline fallback)."""

from __future__ import annotations

import logging
import os
from typing import Any

from dotenv import load_dotenv

load_dotenv(override=True)
logger = logging.getLogger(__name__)

from .a2ui import (
    build_asset_class_heatmap_surface,
    build_monthly_pnl_surface,
    build_performance_risk_surface,
    build_portfolio_summary_surface,
    build_screening_surface,
)
from .services_analysis import (
    compare_2025_vs_2026_data,
    get_asset_class_monthly_returns_and_correlations,
    get_monthly_pnl_data,
    get_performance_and_risk_data,
    get_portfolio_summary_data,
    get_screening_data,
)

# ---------------------------------------------------------------------------
# Deterministic Tool Functions (shared by Google ADK & local fallback)
# ---------------------------------------------------------------------------

def get_portfolio_summary(year: int = 2025) -> dict[str, Any]:
    """Get holdings, asset-class weights, and total investment for a portfolio year."""
    return get_portfolio_summary_data(year=year)


def get_portfolio_performance_and_risk(year: int = 2025) -> dict[str, Any]:
    """Get cumulative return, annualized volatility, Sharpe ratio, max drawdown, and beta."""
    return get_performance_and_risk_data(year=year)


def get_screening_details(year: int = 2025, asset_class: str = "") -> dict[str, Any]:
    """Get screened ETF candidates for a portfolio year, optionally filtered by asset_class."""
    return get_screening_data(year=year, asset_class=asset_class or None)


def compare_2025_vs_2026() -> dict[str, Any]:
    """Compare FY25 (locked) vs FY26 (current 4-asset-class) portfolio weights and performance."""
    return compare_2025_vs_2026_data()


def get_monthly_pnl_breakdown(year: int = 2026) -> dict[str, Any]:
    """Get month-by-month return (%) and estimated P&L (£) breakdown for a portfolio year."""
    return get_monthly_pnl_data(year=year)


def get_asset_class_heatmap_and_correlations(year: int = 2026) -> dict[str, Any]:
    """Get monthly returns broken down by asset class (equity, bonds, commodities, preciousMetals) and their pairwise correlation matrix."""
    return get_asset_class_monthly_returns_and_correlations(year=year)


def has_gemini_credentials() -> bool:
    """Return True if a real Google/Gemini API key is configured in the environment."""
    key = (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()
    return bool(key) and not key.startswith("your_")


def build_adk_agent():
    """Construct the Google ADK Agent instance."""
    from google.adk.agents import Agent

    return Agent(
        name="etf_portfolio_analyst",
        model=os.getenv("ADK_MODEL", "gemini-2.5-flash"),
        description="Systematic UK ETF ISA portfolio analyst for 2025 and 2026 performance, volatility, and holdings.",
        instruction=(
            "You are a quantitative UK Stocks & Shares ISA ETF portfolio analyst. "
            "Support both the locked 2025 portfolio and the 2026 4-asset-class portfolio. "
            "Always call the deterministic tools (`get_portfolio_summary`, "
            "`get_portfolio_performance_and_risk`, `get_monthly_pnl_breakdown`, "
            "`get_asset_class_heatmap_and_correlations`, `get_screening_details`, `compare_2025_vs_2026`) before "
            "quoting numbers. Be concise, accurate, and highlight risk-adjusted metrics "
            "(volatility, Sharpe, max drawdown, beta). When the user asks to plot or chart "
            "monthly PnL, asset-class heatmaps, or correlations, call the appropriate tool and summarize key takeaways "
            "without drawing ASCII art charts (the UI renders an interactive chart/heatmap automatically)."
        ),
        tools=[
            get_portfolio_summary,
            get_portfolio_performance_and_risk,
            get_monthly_pnl_breakdown,
            get_asset_class_heatmap_and_correlations,
            get_screening_details,
            compare_2025_vs_2026,
        ],
    )


async def run_analyst_turn(
    prompt: str,
    year: int = 2025,
    history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run one analyst turn and return narrative text, tool_calls, and A2UI surface."""
    lower = prompt.lower()

    # Determine primary analytical intent & build deterministic A2UI surface
    tool_calls: list[dict[str, Any]] = []
    surface: dict[str, Any] | None = None
    if any(k in lower for k in ("heatmap", "asset class", "asset-class", "correlation", "negative corr", "diversif")):
        data = get_asset_class_heatmap_and_correlations(year=year)
        tool_calls.append({"name": "get_asset_class_heatmap_and_correlations", "args": {"year": year}, "result": {"asset_classes": len(data["asset_classes"])}})
        surface = build_asset_class_heatmap_surface(data, question_prompt=prompt)
        fallback_text = (
            f"Here is the **FY{year} asset-class monthly return heatmap and correlation matrix** "
            f"({data.get('start_date', '')} to {data.get('end_date', '')})."
        )
    elif any(k in lower for k in ("month", "monthly", "pnl", "p&l", "breakdown")):
        data = get_monthly_pnl_breakdown(year=year)
        tool_calls.append({"name": "get_monthly_pnl_breakdown", "args": {"year": year}, "result": {"months": len(data["months"])}})
        surface = build_monthly_pnl_surface(data, question_prompt=prompt)
        fallback_text = (
            f"Here is the **FY{year} month-by-month P&L breakdown** "
            f"({data.get('start_date', '')} to {data.get('end_date', '')}, "
            f"total TWR **{data.get('total_return_pct', 0):.2f}%**)."
        )
    elif any(k in lower for k in ("screen", "candidate", "etf list", "ter", "eligible")):
        data = get_screening_details(year=year)
        tool_calls.append({"name": "get_screening_details", "args": {"year": year}, "result": {"count": data["count"]}})
        surface = build_screening_surface(data, question_prompt=prompt)
        fallback_text = (
            f"Here is the **{year} screened ETF universe** ({data['count']} ETFs) "
            f"across {len(data['by_asset_class'])} asset classes. You can snapshot this view to your Dashboard Feed."
        )
    elif any(k in lower for k in ("vol", "risk", "sharpe", "drawdown", "return", "twr", "perf", "beta", "plot", "chart", "curve")):
        data = get_portfolio_performance_and_risk(year=year)
        tool_calls.append({"name": "get_portfolio_performance_and_risk", "args": {"year": year}, "result": data["metrics"]})
        surface = build_performance_risk_surface(data, question_prompt=prompt)
        m = data["metrics"]
        fallback_text = (
            f"For the **{year} portfolio** ({data['start_date']} to {data['end_date']}): "
            f"cumulative return is **{m.get('cumulative_return_pct', 0):.2f}%**, "
            f"annualized volatility is **{m.get('annualized_vol_pct', 0):.2f}%**, "
            f"Sharpe ratio is **{m.get('sharpe_ratio', 0):.2f}**, "
            f"and max drawdown is **{m.get('max_drawdown_pct', 0):.2f}%**."
        )
    elif any(k in lower for k in ("holding", "allocation", "weight", "split", "summary")):
        data = get_portfolio_summary(year=year)
        tool_calls.append({"name": "get_portfolio_summary", "args": {"year": year}, "result": {"holdings_count": data["holdings_count"]}})
        surface = build_portfolio_summary_surface(data, question_prompt=prompt)
        ac_str = ", ".join(f"{a['asset_class']}: {a['cash_weight_pct']}%" for a in data["asset_classes"])
        fallback_text = (
            f"Your **{year} portfolio** holds **{data['holdings_count']} ETFs** "
            f"with total allocation **£{data['total_investment']:,.0f}** ({ac_str})."
        )
    else:
        data = get_portfolio_summary(year=year)
        tool_calls.append({"name": "get_portfolio_summary", "args": {"year": year}, "result": {"holdings_count": data["holdings_count"]}})
        ac_str = ", ".join(f"{a['asset_class']}: {a['cash_weight_pct']}%" for a in data["asset_classes"])
        fallback_text = (
            f"Your **{year} portfolio** holds **{data['holdings_count']} ETFs** "
            f"with total allocation **£{data['total_investment']:,.0f}** ({ac_str})."
        )

    # If Gemini/ADK credentials are present, enrich the narrative via Google ADK Runner
    narrative = fallback_text
    mode = "deterministic_fallback"
    if has_gemini_credentials():
        try:
            from google.adk.runners import Runner
            from google.adk.sessions import InMemorySessionService
            from google.genai import types

            agent = build_adk_agent()
            session_service = InMemorySessionService()
            session = await session_service.create_session(
                app_name="etf_isa_portfolio", user_id="isa_user"
            )
            runner = Runner(agent=agent, app_name="etf_isa_portfolio", session_service=session_service)
            history_ctx = ""
            if history:
                recent = history[-6:]
                lines = [f"{m['role'].upper()}: {m['content'][:400]}" for m in recent if m.get("content")]
                if lines:
                    history_ctx = "Prior conversation:\n" + "\n".join(lines) + "\n\n"

            content = types.Content(
                role="user",
                parts=[types.Part.from_text(text=f"{history_ctx}[Portfolio Year: {year}] {prompt}")],
            )
            chunks: list[str] = []
            async for event in runner.run_async(
                user_id="isa_user", session_id=session.id, new_message=content
            ):
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        if getattr(part, "text", None):
                            chunks.append(part.text)
            if chunks:
                narrative = "\n".join(chunks)
                mode = "google_adk"
        except Exception as exc:
            # Graceful fallback to deterministic summary if ADK call fails
            logger.exception("Google ADK turn failed, falling back to deterministic mode: %s", exc)

    return {
        "mode": mode,
        "text": narrative,
        "tool_calls": tool_calls,
        "a2ui_surface": surface,
    }
