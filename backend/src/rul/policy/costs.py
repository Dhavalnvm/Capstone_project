"""Cost model for the policy simulation. C-MAPSS has no cost data, so every number is an assumption
stated in configs/policy.yaml. Unit: one planned removal costs `removal_cost`."""
from __future__ import annotations

import pandas as pd

from rul.config import load_yaml


def total_cost(n_failures: int, n_removed: int, wasted_sum: float, ratio: float,
               cfg: dict | None = None) -> float:
    """failure (AOG): removal_cost * ratio.  planned removal: removal_cost + wasted life valued at removal_cost/life_ref per cycle."""
    cfg = cfg or load_yaml("policy.yaml")
    rc = cfg["removal_cost"]
    return float(n_failures * rc * ratio + n_removed * rc + rc * wasted_sum / cfg["life_ref_cycles"])


def cost_sweep(summary: pd.DataFrame, ratios=None, cfg: dict | None = None) -> pd.DataFrame:
    cfg = cfg or load_yaml("policy.yaml")
    ratios = ratios or cfg["cost_ratios"]
    rows = []
    for r in summary.itertuples():
        for ratio in ratios:
            rows.append({"policy": r.policy, "param": r.param, "cost_ratio": float(ratio),
                         "total_cost": total_cost(int(r.n_failures), int(r.n_removed),
                                                  float(r.wasted_sum), ratio, cfg)})
    return pd.DataFrame(rows)


def best_per_policy(sweep: pd.DataFrame) -> pd.DataFrame:
    """For each policy family and cost ratio, the parameter value with the lowest total cost."""
    idx = sweep.groupby(["policy", "cost_ratio"])["total_cost"].idxmin()
    return sweep.loc[idx].reset_index(drop=True)