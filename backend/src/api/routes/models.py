from __future__ import annotations

import json

from fastapi import APIRouter

from api.deps import db_call
from api.schemas import ModelRow, ModelsResponse
from db.clickhouse import queries
from rul.config import ARTIFACTS_DIR, SUBSETS
from rul.registry.active import active_tag, model_version

router = APIRouter(tags=["models"])


def _from_artifacts() -> list[ModelRow]:
    rows = []
    for s in SUBSETS:
        p = ARTIFACTS_DIR / s / active_tag(s) / "metrics.json"
        if not p.exists():
            continue
        m = json.loads(p.read_text(encoding="utf-8"))
        for mtype in ("lgbm", "cnn", "lstm", "ensemble"):
            b = m["test"][mtype]
            rows.append(ModelRow(
                model_version=model_version(s), model_type=mtype, subset=s, rul_cap=m["cap"],
                window_len=m["window"], rmse=b["rmse"], nasa_score=b["nasa"],
                coverage_80=m["test"]["conformal"]["coverage"] if mtype == "ensemble" else 0.0,
                mlflow_run_id="", is_active=1))
    return rows


@router.get("/models", response_model=ModelsResponse)
async def get_models(subset: str | None = None):
    active = {s: model_version(s) for s in SUBSETS if (ARTIFACTS_DIR / s / active_tag(s) / "bundle.pt").exists()}
    try:
        rows = await db_call(queries.list_models, subset)
        models = [ModelRow(**{**r, "created_at": str(r.get("created_at"))}) for r in rows]
        source = "clickhouse"
    except Exception:                                         # noqa: BLE001  (fall back to saved metrics files)
        models, source = _from_artifacts(), "artifacts"
        if subset:
            models = [m for m in models if m.subset == subset]
    return ModelsResponse(source=source, active=active, models=models)