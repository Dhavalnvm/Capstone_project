from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from api.deps import db_call, get_replay
from api.schemas import ReplayStart, ReplayStatus, SpeedRequest
from rul.registry.active import available_subsets

router = APIRouter(prefix="/replay", tags=["replay"])


@router.get("/status", response_model=ReplayStatus)
async def status(replay=Depends(get_replay)):
    return replay.status()


@router.post("/start", response_model=ReplayStatus)
async def start(req: ReplayStart, replay=Depends(get_replay)):
    if req.subset not in available_subsets():
        raise HTTPException(404, f"no trained model for {req.subset}; run rul.training.train first")
    await replay.start(req.subset, req.speed, req.start_cycle, req.end_cycle)
    return replay.status()


@router.post("/pause", response_model=ReplayStatus)
async def pause(replay=Depends(get_replay)):
    replay.pause()
    return replay.status()


@router.post("/resume", response_model=ReplayStatus)
async def resume(replay=Depends(get_replay)):
    replay.resume()
    return replay.status()


@router.post("/speed", response_model=ReplayStatus)
async def speed(req: SpeedRequest, replay=Depends(get_replay)):
    replay.set_speed(req.speed)
    return replay.status()


@router.post("/stop", response_model=ReplayStatus)
async def stop(replay=Depends(get_replay)):
    await replay.stop()
    return replay.status()


@router.post("/reset", response_model=ReplayStatus)
async def reset(replay=Depends(get_replay)):
    """Stops the replay and clears predictions, fleet_latest and alerts from ClickHouse."""
    try:
        await replay.reset()
    except Exception as exc:                                  # noqa: BLE001
        raise HTTPException(503, f"database error: {exc}") from exc
    return replay.status()