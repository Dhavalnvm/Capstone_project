"""uv run uvicorn api.main:app --reload --port 8000     (ONE worker: the live bus is in-process)"""
from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent import tools
from api.deps import check_key, default_subset
from api.routes import chat, engines, fleet, models, policy, replay, score, stream
from db.clickhouse.client import ping
from live.bus import Bus
from live.replay import ReplayController
from live.sink import Sink
from rul.registry.active import available_subsets


@asynccontextmanager
async def lifespan(app: FastAPI):
    bus = Bus()
    app.state.db_ok = await asyncio.to_thread(ping)
    app.state.bus = bus
    app.state.replay = ReplayController(bus, Sink() if app.state.db_ok else None)
    app.state.llm_lock = asyncio.Semaphore(1)
    tools.CONTEXT.subset_fn = lambda: default_subset(app)
    yield
    await app.state.replay.stop()


app = FastAPI(title="RUL turbofan API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
                   allow_methods=["*"], allow_headers=["*"])

for r in (fleet.router, engines.router, policy.router, chat.router, models.router,
          replay.router, stream.router, score.router):
    app.include_router(r, dependencies=[Depends(check_key)])


def _ollama_up() -> bool:
    try:
        return httpx.get(os.getenv("OLLAMA_BASE_URL", "http://localhost:11434") + "/api/tags",
                         timeout=1.5).status_code == 200
    except Exception:                                         # noqa: BLE001
        return False


@app.get("/health", tags=["meta"])
async def health():
    return {"status": "ok", "clickhouse": await asyncio.to_thread(ping), "ollama": await asyncio.to_thread(_ollama_up),
            "subsets_with_models": available_subsets(), "replay": app.state.replay.status()}