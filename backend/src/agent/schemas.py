from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Subset = Literal["FD001", "FD002", "FD003", "FD004"]


class EngineArgs(BaseModel):
    engine_id: int = Field(ge=1, le=1000)
    subset: Optional[Subset] = None


class FleetArgs(BaseModel):
    top_n: int = Field(10, ge=1, le=50)
    max_p10: Optional[float] = None
    subset: Optional[Subset] = None


class PolicyArgs(BaseModel):
    policy: Literal["all", "fixed", "p10_threshold", "oracle"] = "all"
    cost_ratio: float = Field(10.0, ge=1, le=1000)
    subset: Optional[Subset] = None


class SearchArgs(BaseModel):
    query: str = Field(min_length=2, max_length=300)
    k: int = Field(4, ge=1, le=8)


class PlanStep(BaseModel):
    tool: Literal["get_engine_rul", "fleet_summary", "explain_engine", "simulate_policy", "search_docs"]
    args: dict = Field(default_factory=dict)


class Plan(BaseModel):
    steps: list[PlanStep] = Field(default_factory=list, max_length=3)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    history: list[dict] = Field(default_factory=list)