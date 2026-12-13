from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, Query, Request

from api.deps import db_call, resolve_subset
from api.schemas import AlertRow, FleetResponse, FleetRow
from db.clickhouse import queries
from rul.registry.active import model_version

router = APIRouter(tags=["fleet"])


@router.get("/fleet", response_model=FleetResponse)
async def get_fleet(request: Request, subset: str | None = None, limit: int = Query(300, ge=1, le=1000),
                    max_p10: float | None = None):
    s = resolve_subset(request, subset)
    mv = model_version(s)
    rows = await db_call(queries.fleet, s, mv, limit)
    if max_p10 is not None:
        rows = [r for r in rows if r["rul_p10"] <= max_p10]
    return FleetResponse(
        subset=s, model_version=mv, n_engines=len(rows),
        alert_counts=dict(Counter(r["alert_level"] for r in rows)),
        engines=[FleetRow(engine_id=r["unit_id"], cycle=r["cycle"], rul_p10=r["rul_p10"], rul_p50=r["rul_p50"],
                          rul_p90=r["rul_p90"], health_score=r["health_score"], alert_level=r["alert_level"])
                 for r in rows])


@router.get("/alerts", response_model=list[AlertRow])
async def get_alerts(request: Request, subset: str | None = None, limit: int = Query(50, ge=1, le=500)):
    rows = await db_call(queries.recent_alerts, limit, subset)
    return [AlertRow(subset=r["subset"], unit_id=r["unit_id"], cycle=r["cycle"], level=r["level"],
                     reason=r["reason"], rul_p10=r["rul_p10"], created_at=str(r["created_at"])) for r in rows]