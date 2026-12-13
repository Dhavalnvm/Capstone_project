"""Response models. FastAPI serves them in /openapi.json, and openapi-typescript turns them into the frontend's types."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from agent.schemas import Subset


class FleetRow(BaseModel):
    engine_id: int
    cycle: int
    rul_p10: float
    rul_p50: float
    rul_p90: float
    health_score: float
    alert_level: str


class FleetResponse(BaseModel):
    subset: str
    model_version: str
    n_engines: int
    alert_counts: dict[str, int]
    engines: list[FleetRow]


class AlertRow(BaseModel):
    subset: str
    unit_id: int
    cycle: int
    level: str
    reason: str
    rul_p10: float
    created_at: str


class HistoryPoint(BaseModel):
    cycle: int
    rul_p10: float
    rul_p50: float
    rul_p90: float
    health_score: float
    alert_level: str


class SensorSeries(BaseModel):
    name: str
    values: list[float]


class EngineResponse(BaseModel):
    subset: str
    engine_id: int
    model_version: str
    last_cycle: Optional[int]
    true_rul_after_last_observed_cycle: Optional[float]
    history: list[HistoryPoint]
    sensor_cycles: list[int]
    sensors: list[SensorSeries]


class PolicyRequest(BaseModel):
    subset: Optional[Subset] = None
    cost_ratio: float = Field(10.0, ge=1, le=1000)
    save: bool = False


class PolicyRow(BaseModel):
    policy: str
    param: float
    n_failures: int
    mean_wasted_cycles: float
    cost: float
    unscheduled_avoided: int
    life_recovered_cycles: float


class SweepRow(BaseModel):
    policy: str
    param: float
    cost_ratio: float
    total_cost: float


class PolicyResponse(BaseModel):
    subset: str
    cost_ratio: float
    n_held_out_engines: int
    reference: str
    rows: list[PolicyRow]
    sweep: list[SweepRow]
    saved: bool
    caveat: str


class ModelRow(BaseModel):
    model_version: str
    model_type: str
    subset: str
    rul_cap: int
    window_len: int
    rmse: float
    nasa_score: float
    coverage_80: float
    mlflow_run_id: str
    is_active: int
    created_at: Optional[str] = None


class ModelsResponse(BaseModel):
    source: str
    active: dict[str, str]
    models: list[ModelRow]


class ReplayStart(BaseModel):
    subset: Subset
    speed: float = Field(2.0, gt=0, le=200)
    start_cycle: int = Field(1, ge=1)
    end_cycle: Optional[int] = Field(None, ge=1)


class SpeedRequest(BaseModel):
    speed: float = Field(gt=0, le=200)


class ReplayStatus(BaseModel):
    type: str = "status"
    state: str
    subset: Optional[str]
    tick: int
    max_tick: int
    end_cycle: int
    speed: float
    model_version: Optional[str]
    n_engines: int


class ScoreBatchRequest(BaseModel):
    subset: Optional[Subset] = None


class ScoreBatchResponse(BaseModel):
    subset: str
    model_version: str
    rows_written: int
    n_engines: int