"""REST endpoints for persistent SQLite chat sessions & message history."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from etf_utils.database import (
    create_chat_session,
    delete_chat_session,
    get_chat_messages,
    list_chat_sessions,
)

router = APIRouter(prefix="/api/chat", tags=["chat"])


class CreateSessionRequest(BaseModel):
    title: str = "New Analysis Chat"
    portfolio_year: int = 2026


@router.get("/sessions")
def get_sessions(limit: int = 50):
    return {"sessions": list_chat_sessions(limit=limit)}


@router.post("/sessions")
def post_session(req: CreateSessionRequest):
    return create_chat_session(title=req.title, portfolio_year=req.portfolio_year)


@router.get("/sessions/{session_id}/messages")
def get_session_messages(session_id: str):
    return {"session_id": session_id, "messages": get_chat_messages(session_id)}


@router.delete("/sessions/{session_id}")
def remove_session(session_id: str):
    deleted = delete_chat_session(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Chat session not found")
    return {"deleted": True, "session_id": session_id}
