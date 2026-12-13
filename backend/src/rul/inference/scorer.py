"""Score engines with a ModelBundle. Used by live replay, batch scoring and the policy simulator.
The LLM never calls this directly: it goes through the agent tools."""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from rul.config import load_yaml
from rul.data.schema import CYCLE, HEALTH, UNIT
from rul.data.windows import make_windows
from rul.inference.buffer import EngineBuffer

LEVELS = ["ok", "watch", "warning", "critical"]


def alert_levels(p10: np.ndarray, health: np.ndarray, cfg: dict | None = None) -> np.ndarray:
    cfg = cfg or load_yaml("alerts.yaml")
    p10, health = np.asarray(p10, float), np.asarray(health, float)
    lvl = np.zeros(len(p10), dtype=int)
    lvl[p10 <= cfg["watch"]] = 1
    lvl[p10 <= cfg["warning"]] = 2
    lvl[p10 <= cfg["critical"]] = 3
    lvl = np.where((health >= cfg["health_watch"]) & (lvl < 1), 1, lvl)
    return np.array(LEVELS)[lvl]


def alert_reason(level: str, p10: float, health: float, cfg: dict | None = None) -> str:
    cfg = cfg or load_yaml("alerts.yaml")
    if level == "ok":
        return ""
    if level in cfg and p10 <= cfg[level]:
        return f"lower-quantile RUL {p10:.0f} cycles <= {level} threshold {cfg[level]}"
    return f"health score {health:.2f} >= {cfg['health_watch']}"


@dataclass
class Prediction:
    subset: str
    unit_id: int
    cycle: int
    model_version: str
    rul_p10: float
    rul_p50: float
    rul_p90: float
    health_score: float
    alert_level: str
    reason: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class Scorer:
    """Streaming scorer: push new cycles, get predictions. One rolling buffer per engine."""

    def __init__(self, bundle, model_version: str, alerts_cfg: dict | None = None):
        self.bundle, self.model_version = bundle, model_version
        self.alerts_cfg = alerts_cfg or load_yaml("alerts.yaml")
        self.buffer = EngineBuffer(bundle.window)

    def reset(self) -> None:
        self.buffer.reset()

    def score_rows(self, rows: pd.DataFrame) -> list[Prediction]:
        """rows: raw C-MAPSS rows (unit, cycle, op1-3, s1-s21), typically one new cycle per engine.
        Several cycles of the same engine in one call are handled in cycle order."""
        if rows.empty:
            return []
        rows = rows.sort_values([CYCLE, UNIT])
        prepared = self.bundle.prepare(rows)
        vals = prepared[self.bundle.feature_cols].to_numpy(np.float32)
        units, cycles = prepared[UNIT].to_numpy(), prepared[CYCLE].to_numpy()
        health = prepared[HEALTH].to_numpy() if HEALTH in prepared else np.zeros(len(prepared))
        wins = []
        for u, v in zip(units, vals):
            self.buffer.push(int(u), v)
            wins.append(self.buffer.window_for(int(u)))
        pred = self.bundle.predict(np.stack(wins), calibrated=True)
        levels = alert_levels(pred[:, 0], health, self.alerts_cfg)
        return [Prediction(self.bundle.subset, int(u), int(c), self.model_version,
                           float(p[0]), float(p[1]), float(p[2]), float(h), str(lv),
                           alert_reason(str(lv), float(p[0]), float(h), self.alerts_cfg))
                for u, c, p, h, lv in zip(units, cycles, pred, health, levels)]


def predict_frame(bundle, df: pd.DataFrame) -> pd.DataFrame:
    """Predictions at every cycle of every engine in df (offline / backfill)."""
    prepared = bundle.prepare(df).sort_values([UNIT, CYCLE])
    ws = make_windows(prepared, bundle.feature_cols, bundle.window)
    pred = bundle.predict(ws.X, calibrated=True)
    health = prepared[HEALTH].to_numpy() if HEALTH in prepared else np.zeros(len(prepared))
    return pd.DataFrame({"unit_id": ws.unit.astype(int), "cycle": ws.cycle.astype(int),
                         "rul_p10": pred[:, 0], "rul_p50": pred[:, 1], "rul_p90": pred[:, 2],
                         "health_score": health.astype(np.float32)})


def score_frame(bundle, df: pd.DataFrame, model_version: str, alerts_cfg: dict | None = None) -> pd.DataFrame:
    """predict_frame plus subset, model_version and alert_level: columns match the ClickHouse predictions table."""
    out = predict_frame(bundle, df)
    out.insert(0, "subset", bundle.subset)
    out["model_version"] = model_version
    out["alert_level"] = alert_levels(out["rul_p10"].to_numpy(), out["health_score"].to_numpy(), alerts_cfg)
    return out


class AlertTracker:
    """Emit an alert event only when an engine's level rises, not on every cycle."""

    def __init__(self):
        self._last: dict[tuple[str, int], int] = {}

    def update(self, preds: list[Prediction]) -> list[dict]:
        events = []
        for p in preds:
            lvl = LEVELS.index(p.alert_level)
            key = (p.subset, p.unit_id)
            if lvl > self._last.get(key, 0):
                events.append({"subset": p.subset, "unit_id": p.unit_id, "cycle": p.cycle,
                               "level": p.alert_level, "reason": p.reason, "rul_p10": p.rul_p10})
            self._last[key] = lvl
        return events

    def reset(self) -> None:
        self._last.clear()