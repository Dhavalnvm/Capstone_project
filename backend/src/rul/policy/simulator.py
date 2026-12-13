"""Replay held-out run-to-failure engines under three removal policies.
  fixed          remove every engine at a fixed cycle count
  p10_threshold  remove at the first cycle where the calibrated lower-quantile RUL <= margin
  oracle         remove `oracle_margin` cycles before true failure (upper bound)
An engine whose trigger comes at or after its failure cycle fails in service (AOG)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from rul.config import data_cfg, load_yaml
from rul.data.loader import load_train
from rul.data.schema import UNIT
from rul.data.splits import split_units
from rul.policy.costs import total_cost


@dataclass
class PolicyData:
    unit: list[int]
    life: list[int]                 # failure cycle per engine
    p10: list[np.ndarray]           # calibrated p10 RUL at cycles 1..life, per engine


def build_policy_data(bundle) -> PolicyData:
    from rul.inference.scorer import predict_frame          # local import: scorer is a sibling package

    cfg = data_cfg()
    df = load_train(bundle.subset)
    units = split_units(df[UNIT].unique(), cfg["val_frac"], cfg["calib_frac"], cfg["seed"])
    pred = predict_frame(bundle, df[df[UNIT].isin(units["calib"])])
    out = PolicyData([], [], [])
    for u, g in pred.sort_values(["unit_id", "cycle"]).groupby("unit_id"):
        out.unit.append(int(u))
        out.life.append(len(g))                              # cycles are 1..T, so life = T
        out.p10.append(g["rul_p10"].to_numpy())
    return out


def _fixed(s):
    return lambda life, p10: int(s)


def _threshold(m):
    def f(life, p10):
        idx = np.flatnonzero(p10 <= m)
        return int(idx[0]) + 1 if idx.size else None
    return f


def _oracle(margin):
    return lambda life, p10: max(1, int(life) - int(margin))


def _outcome(trigger, life: int) -> tuple[bool, float]:
    if trigger is None or trigger >= life:
        return True, 0.0                                     # failed in service
    return False, float(life - trigger)                      # removed with `wasted` cycles left


def _evaluate(data: PolicyData, name: str, param: float, fn) -> dict:
    fails, wasted = 0, 0.0
    for life, p10 in zip(data.life, data.p10):
        failed, w = _outcome(fn(life, p10), int(life))
        fails += int(failed)
        wasted += w
    n = len(data.life)
    return {"policy": name, "param": float(param), "n_engines": n, "n_failures": fails,
            "n_removed": n - fails, "wasted_sum": wasted, "mean_wasted_cycles": wasted / n}


def run_all(data: PolicyData, cfg: dict | None = None) -> pd.DataFrame:
    cfg = cfg or load_yaml("policy.yaml")
    fixed = sorted(set(cfg["fixed_cycles"]) | {cfg.get("reference_fixed", 120)})
    rows = [_evaluate(data, "fixed", s, _fixed(s)) for s in fixed]
    rows += [_evaluate(data, "p10_threshold", m, _threshold(m)) for m in cfg["margins"]]
    rows.append(_evaluate(data, "oracle", cfg["oracle_margin"], _oracle(cfg["oracle_margin"])))
    return pd.DataFrame(rows)


def compare(data: PolicyData, ratio: float, cfg: dict | None = None) -> pd.DataFrame:
    """Every policy at one AOG:removal cost ratio, measured against the reference fixed schedule.
    unscheduled_avoided: failures of the reference minus failures of the policy.
    life_recovered_cycles: reduction in mean wasted cycles per engine (read it together with failures)."""
    cfg = cfg or load_yaml("policy.yaml")
    s = run_all(data, cfg)
    s["cost"] = [total_cost(int(r.n_failures), int(r.n_removed), float(r.wasted_sum), ratio, cfg)
                 for r in s.itertuples()]
    ref = s[(s.policy == "fixed") & (s.param == cfg.get("reference_fixed", 120))].iloc[0]
    s["unscheduled_avoided"] = int(ref.n_failures) - s.n_failures
    s["life_recovered_cycles"] = ref.mean_wasted_cycles - s.mean_wasted_cycles
    s["cost_saving_vs_reference"] = ref.cost - s.cost
    s["cost_ratio"] = float(ratio)
    return s