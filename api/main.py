"""FastAPI application entrypoint for the etf-isa-portfolio web dashboard."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from etf_utils.database import init_db

from .agui_stream import stream_agui_chat
from .routes_analysis import router as analysis_router
from .routes_chat import router as chat_router
from .routes_feed import router as feed_router

app = FastAPI(
    title="ETF ISA Portfolio — ADK + AG-UI + A2UI API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
app.include_router(analysis_router)
app.include_router(chat_router)
app.include_router(feed_router)


class ChatRequest(BaseModel):
    prompt: str
    year: int = 2025
    thread_id: str | None = None
    run_id: str | None = None


@app.get("/api/health")
def health():
    return {"status": "ok", "iteration": "1A"}


@app.post("/api/agent/chat")
async def agent_chat(req: ChatRequest):
    return StreamingResponse(
        stream_agui_chat(
            prompt=req.prompt,
            year=req.year,
            thread_id=req.thread_id,
            run_id=req.run_id,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
