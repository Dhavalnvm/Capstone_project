"""Everything needed for inference, saved and loaded as one unit: normaliser, health scorer, nets, weights, conformal q."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from rul.data.conditions import ConditionNormalizer
from rul.data.schema import HEALTH
from rul.models.anomaly import HealthScorer
from rul.models.ensemble import blend
from rul.training.trainer import build_model, predict

_FIELDS = ("subset", "cap", "window", "sensor_cols", "cond", "health", "nets", "weights",
           "qhat", "y_scale", "meta")


@dataclass
class ModelBundle:
    subset: str
    cap: int
    window: int
    sensor_cols: list[str]
    cond: ConditionNormalizer
    health: HealthScorer | None
    nets: list[dict]                       # {"kind", "cfg", "seed", "state"}
    weights: dict[str, float]
    qhat: float = 0.0
    y_scale: float = 125.0
    meta: dict = field(default_factory=dict)

    def __post_init__(self):
        self._models: dict[int, torch.nn.Module] = {}

    @property
    def feature_cols(self) -> list[str]:
        return self.sensor_cols + ([HEALTH] if self.health is not None else [])

    def prepare(self, df_raw: pd.DataFrame) -> pd.DataFrame:
        out = self.cond.transform(df_raw)
        if self.health is not None:
            out[HEALTH] = self.health.score(out[self.sensor_cols].to_numpy(np.float32))
        return out

    def _net(self, i: int) -> torch.nn.Module:
        if i not in self._models:
            n = self.nets[i]
            m = build_model(n["kind"], len(self.feature_cols), n["cfg"])
            m.load_state_dict(n["state"])
            self._models[i] = m.eval()
        return self._models[i]

    def predict_parts(self, X: np.ndarray) -> dict[str, np.ndarray]:
        """Per-architecture predictions (N, 3), averaged over seeds. CPU inference."""
        acc: dict[str, list[np.ndarray]] = {}
        for i, n in enumerate(self.nets):
            acc.setdefault(n["kind"], []).append(predict(self._net(i), X, self.y_scale, "cpu"))
        return {k: np.mean(v, axis=0) for k, v in acc.items()}

    def blend(self, parts: dict[str, np.ndarray]) -> np.ndarray:
        return blend(parts, self.weights)

    def predict(self, X: np.ndarray, calibrated: bool = True) -> np.ndarray:
        out = self.blend(self.predict_parts(X)).copy()
        if calibrated:
            out[:, 0] -= self.qhat
            out[:, 2] += self.qhat
        return np.sort(np.clip(out, 0.0, None), axis=1)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({f: getattr(self, f) for f in _FIELDS}, path)

    @classmethod
    def load(cls, path: Path) -> "ModelBundle":
        return cls(**torch.load(path, map_location="cpu", weights_only=False))