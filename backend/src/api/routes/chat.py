from __future__ import annotations

import json

from fastapi import APIRouter, Request
from sse_starlette.sse import EventSourceResponse

from agent.graph import run_agent
from agent.schemas import ChatRequest

router = APIRouter(tags=["assistant"])


@router.post("/chat")
async def chat(req: ChatRequest, request: Request):
    """Streams: stage, plan, tool_start, tool_result, token, final, error, done."""
    lock = request.app.state.llm_lock                          # one LLM request at a time on a local GPU

    async def gen():
        async with lock:
            async for ev in run_agent(req.message, req.history):
                yield {"event": ev["type"], "data": json.dumps(ev, default=str)}
        yield {"event": "done", "data": "{}"}

    return EventSourceResponse(gen())