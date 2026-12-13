from __future__ import annotations

from fastapi import APIRouter, Request

from api.deps import bundle, db_call, resolve_subset
from api.schemas import ScoreBatchRequest, ScoreBatchResponse
from db import fleet
from rul.data.loader import load_test
from rul.inference.scorer import score_frame
from rul.registry.active import model_version

router = APIRouter(tags=["scoring"])


def _work(subset: str) -> tuple[int, int]:
    mv = model_version(subset)
    out = score_frame(bundle(subset), load_test(subset), mv)    # every cycle of every test engine
    return fleet.write_predictions(out), int(out["unit_id"].nunique())


@router.post("/score/batch", response_model=ScoreBatchResponse)
async def score_batch(req: ScoreBatchRequest, request: Request):
    """Scores the whole test fleet at once and writes predictions to ClickHouse (no alerts are recorded)."""
    s = resolve_subset(request, req.subset)
    n, engines = await db_call(_work, s)
    return ScoreBatchResponse(subset=s, model_version=model_version(s), rows_written=n, n_engines=engines)