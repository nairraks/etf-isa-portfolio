"""REST endpoints for Snapshot Capture & Dashboard Feed."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from etf_utils.database import (
    list_feed_posts,
    load_snapshot,
    publish_feed_post,
    save_snapshot,
    update_feed_post,
)

router = APIRouter(prefix="/api", tags=["feed"])


class CreateSnapshotRequest(BaseModel):
    portfolio_year: int = 2025
    analysis_type: str = "volatility_risk"
    question_prompt: str = ""
    a2ui_surface: dict[str, Any]
    metrics_summary: dict[str, Any] = Field(default_factory=dict)
    publish_to_feed: bool = True
    title: str = "Portfolio Analysis Snapshot"
    thesis_markdown: str = ""
    tags: list[str] = Field(default_factory=list)
    is_pinned: bool = False


class UpdateFeedPostRequest(BaseModel):
    title: str | None = None
    thesis_markdown: str | None = None
    tags: list[str] | None = None
    is_pinned: bool | None = None
    is_archived: bool | None = None


@router.post("/snapshots")
def create_snapshot(req: CreateSnapshotRequest):
    snapshot_id = save_snapshot(
        portfolio_year=req.portfolio_year,
        analysis_type=req.analysis_type,
        a2ui_surface=req.a2ui_surface,
        question_prompt=req.question_prompt,
        metrics_summary=req.metrics_summary,
    )
    post_id = None
    if req.publish_to_feed:
        post_id = publish_feed_post(
            snapshot_id=snapshot_id,
            title=req.title,
            thesis_markdown=req.thesis_markdown,
            tags=req.tags,
            is_pinned=req.is_pinned,
        )
    return {"snapshot_id": snapshot_id, "post_id": post_id}


@router.get("/snapshots/{snapshot_id}")
def get_snapshot(snapshot_id: str):
    snap = load_snapshot(snapshot_id)
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return snap


@router.get("/feed")
def get_feed(
    year: int | None = None,
    analysis_type: str | None = None,
    tag: str | None = None,
    archived: bool = False,
):
    return {
        "posts": list_feed_posts(
            year=year,
            analysis_type=analysis_type,
            tag=tag,
            include_archived=archived,
        )
    }


@router.patch("/feed/{post_id}")
def patch_feed_post(post_id: str, req: UpdateFeedPostRequest):
    updated = update_feed_post(
        post_id=post_id,
        title=req.title,
        thesis_markdown=req.thesis_markdown,
        tags=req.tags,
        is_pinned=req.is_pinned,
        is_archived=req.is_archived,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Feed post not found or no fields changed")
    return {"updated": True, "post_id": post_id}
