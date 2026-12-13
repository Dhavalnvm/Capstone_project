from __future__ import annotations

import json

from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse

from api.deps import get_bus, get_replay

router = APIRouter(tags=["stream"])


@router.get("/stream")
async def stream(bus=Depends(get_bus), replay=Depends(get_replay)):
    """Live feed. Events: status, tick (all engines' latest predictions), alert."""
    async def gen():
        yield {"event": "status", "data": json.dumps(replay.status())}
        async for ev in bus.listen():
            yield {"event": ev["type"], "data": json.dumps(ev)}

    return EventSourceResponse(gen(), ping=15)