from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from api.deps import db_call, resolve_subset
from api.schemas import EngineResponse, HistoryPoint, SensorSeries
from db.clickhouse import queries
from rul.data.sensors import get_sensors
from rul.registry.active import model_version

router = APIRouter(tags=["engines"])


@router.get("/engines/{engine_id}", response_model=EngineResponse)
async def get_engine(request: Request, engine_id: int, subset: str | None = None):
    s = resolve_subset(request, subset)
    mv = model_version(s)
    hist = await db_call(queries.engine_history, s, engine_id, mv)
    truth = await db_call(queries.true_rul, s, engine_id)
    sensors = get_sensors(s)
    df = await db_call(queries.engine_sensors, s, engine_id, sensors, "test")
    if df.empty and not hist:
        raise HTTPException(404, f"engine {engine_id} not found in {s}")
    last = hist[-1]["cycle"] if hist else None
    if last is not None:                                      # show only what the replay has reached
        df = df[df["cycle"] <= last]
    return EngineResponse(
        subset=s, engine_id=engine_id, model_version=mv, last_cycle=last,
        true_rul_after_last_observed_cycle=truth,
        history=[HistoryPoint(**h) for h in hist],
        sensor_cycles=df["cycle"].astype(int).tolist(),
        sensors=[SensorSeries(name=c, values=df[c].astype(float).tolist()) for c in sensors])