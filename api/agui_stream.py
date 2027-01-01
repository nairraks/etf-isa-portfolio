"""AG-UI Server-Sent Events (SSE) protocol streamer."""

from __future__ import annotations

import json
import uuid
from typing import AsyncGenerator

from etf_utils.database import append_chat_message, get_chat_messages

from .agent import run_analyst_turn


def _sse_event(payload: dict) -> str:
    return f"data: {json.dumps(payload)}\n\n"


async def stream_agui_chat(
    prompt: str,
    year: int = 2025,
    thread_id: str | None = None,
    run_id: str | None = None,
) -> AsyncGenerator[str, None]:
    """Yield AG-UI compliant SSE events for a single user chat turn, persisted in SQLite."""
    tid = thread_id or str(uuid.uuid4())
    rid = run_id or str(uuid.uuid4())
    msg_id = f"msg-{uuid.uuid4().hex[:10]}"

    yield _sse_event({"type": "RUN_STARTED", "threadId": tid, "runId": rid})

    try:
        prior_messages = get_chat_messages(tid)
        append_chat_message(session_id=tid, role="user", content=prompt, portfolio_year=year)

        result = await run_analyst_turn(prompt=prompt, year=year, history=prior_messages)

        # Emit tool call lifecycle events
        tool_names = []
        for tc in result.get("tool_calls", []):
            tool_names.append(tc["name"])
            tc_id = f"tc-{uuid.uuid4().hex[:8]}"
            yield _sse_event({
                "type": "TOOL_CALL_START",
                "toolCallId": tc_id,
                "toolCallName": tc["name"],
                "parentMessageId": msg_id,
            })
            yield _sse_event({
                "type": "TOOL_CALL_ARGS",
                "toolCallId": tc_id,
                "delta": json.dumps(tc["args"]),
            })
            yield _sse_event({
                "type": "TOOL_CALL_END",
                "toolCallId": tc_id,
            })

        # Emit text message stream
        yield _sse_event({"type": "TEXT_MESSAGE_START", "messageId": msg_id, "role": "assistant"})
        text = result["text"]
        chunk_size = 64
        for i in range(0, len(text), chunk_size):
            yield _sse_event({
                "type": "TEXT_MESSAGE_CONTENT",
                "messageId": msg_id,
                "delta": text[i : i + chunk_size],
            })
        yield _sse_event({"type": "TEXT_MESSAGE_END", "messageId": msg_id})

        # Emit Google A2UI surface via AG-UI CUSTOM event
        if result.get("a2ui_surface"):
            yield _sse_event({
                "type": "CUSTOM",
                "name": "a2ui",
                "value": result["a2ui_surface"],
            })

        # Persist assistant turn + A2UI surface in SQLite
        append_chat_message(
            session_id=tid,
            role="assistant",
            content=text,
            tool_calls=tool_names,
            a2ui_surface=result.get("a2ui_surface"),
            portfolio_year=year,
        )

        # Update shared agent state
        yield _sse_event({
            "type": "STATE_SNAPSHOT",
            "snapshot": {
                "thread_id": tid,
                "portfolio_year": year,
                "agent_mode": result.get("mode", "deterministic_fallback"),
                "last_surface_id": result["a2ui_surface"]["surfaceId"] if result.get("a2ui_surface") else None,
            },
        })
        yield _sse_event({"type": "RUN_FINISHED", "threadId": tid, "runId": rid})
    except Exception as exc:
        yield _sse_event({"type": "RUN_ERROR", "message": str(exc)})
