"""Data-driven sensor selection per subset. Writes configs/sensors/FDxxx.yaml with a reason per drop.

    python -m rul.data.sensors --subset all
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
import yaml
from scipy.stats import spearmanr

from rul.config import CONFIGS_DIR, data_cfg, expand_subsets
from rul.data.conditions import ConditionNormalizer
from rul.data.loader import load_train
from rul.data.schema import CYCLE, SENSOR_COLS, UNIT


def select_sensors(df_norm: pd.DataFrame, min_std: float, min_trend: float) -> tuple[list[str], dict]:
    selected, report = [], {}
    for s in SENSOR_COLS:
        std = float(df_norm[s].std())
        rhos = []
        for _, g in df_norm.groupby(UNIT):
            if len(g) > 2 and g[s].nunique() > 1:
                rhos.append(spearmanr(g[CYCLE], g[s])[0])
        trend = float(abs(np.nanmean(rhos))) if rhos else 0.0
        if std < min_std:
            reason = "constant"
        elif trend < min_trend:
            reason = "no consistent trend"
        else:
            reason = "kept"
            selected.append(s)
        report[s] = {"std": round(std, 5), "trend": round(trend, 3), "decision": reason}
    return selected, report


def build_for_subset(subset: str) -> dict:
    cfg = data_cfg()
    train = load_train(subset)
    norm = ConditionNormalizer(cfg["n_clusters"][subset], cfg["seed"]).fit(train)
    sel, rep = select_sensors(norm.transform(train), **cfg["sensor_selection"])
    out = {"subset": subset, "selected": sel, "report": rep}
    path = CONFIGS_DIR / "sensors" / f"{subset}.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(out, sort_keys=False), encoding="utf-8")
    print(f"{subset}: kept {len(sel)} sensors -> {path}")
    return out


def get_sensors(subset: str) -> list[str]:
    """Selected sensors for a subset; computes and caches them if the YAML does not exist yet."""
    path = CONFIGS_DIR / "sensors" / f"{subset}.yaml"
    if not path.exists():
        build_for_subset(subset)
    return yaml.safe_load(path.read_text(encoding="utf-8"))["selected"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default="all")
    for s in expand_subsets(ap.parse_args().subset):
        build_for_subset(s)