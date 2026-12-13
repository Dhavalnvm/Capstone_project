"""The only way the agent reaches data. Fixed, typed tools over ClickHouse, the saved models and Chroma:
no free-form SQL and no RUL computed by the LLM."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

from pydantic import ValidationError

from agent.schemas import EngineArgs, FleetArgs, PolicyArgs, SearchArgs
from db import clickhouse as _ch  # noqa: F401
from db.clickhouse import queries
from rag import retriever
from rul.config import load_yaml
from rul.data.loader import load_test
from rul.data.schema import HEALTH
from rul.policy.simulator import build_policy_data, compare
from rul.registry.active import load_active_bundle, model_version


@dataclass
class ToolContext:
    subset_fn: Callable[[], str] = lambda: "FD001"        # the API points this at the running replay's subset


CONTEXT = ToolContext()


def _subset(s: str | None) -> str:
    return s or CONTEXT.subset_fn()


def _r(x, n: int = 1):
    return None if x is None else round(float(x), n)


@lru_cache(maxsize=4)
def _bundle(subset: str):
    return load_active_bundle(subset)


@lru_cache(maxsize=4)
def _policy_data(subset: str):
    return build_policy_data(_bundle(subset))


@lru_cache(maxsize=4)
def _test_df(subset: str):
    return load_test(subset)


def get_engine_rul(engine_id: int, subset: str | None = None) -> dict:
    s = _subset(subset)
    hist = queries.engine_history(s, engine_id, model_version(s))
    if not hist:
        return {"error": f"no predictions for engine {engine_id} in {s} yet; start the live replay or run batch scoring"}
    last = hist[-1]
    first_alert = next((h["cycle"] for h in hist if h["alert_level"] != "ok"), None)
    return {"subset": s, "engine_id": engine_id, "latest_cycle": last["cycle"],
            "rul_p10_cycles": _r(last["rul_p10"]), "rul_p50_cycles": _r(last["rul_p50"]),
            "rul_p90_cycles": _r(last["rul_p90"]), "health_score": _r(last["health_score"], 2),
            "alert_level": last["alert_level"], "first_alert_cycle": first_alert, "cycles_scored": len(hist)}


def fleet_summary(top_n: int = 10, max_p10: float | None = None, subset: str | None = None) -> dict:
    s = _subset(subset)
    rows = queries.fleet(s, model_version(s), limit=1000)
    if not rows:
        return {"error": f"no fleet predictions for {s} yet; start the live replay or run batch scoring"}
    sel = [r for r in rows if max_p10 is None or r["rul_p10"] <= max_p10][:top_n]
    return {"subset": s, "n_engines": len(rows), "alert_counts": dict(Counter(r["alert_level"] for r in rows)),
            "n_matching": len([r for r in rows if max_p10 is None or r["rul_p10"] <= max_p10]),
            "engines": [{"engine_id": r["unit_id"], "cycle": r["cycle"], "rul_p10_cycles": _r(r["rul_p10"]),
                         "rul_p50_cycles": _r(r["rul_p50"]), "rul_p90_cycles": _r(r["rul_p90"]),
                         "alert_level": r["alert_level"]} for r in sel]}


def explain_engine(engine_id: int, subset: str | None = None) -> dict:
    s = _subset(subset)
    b, df = _bundle(s), _test_df(s)
    eng = df[df["unit"] == engine_id].sort_values("cycle")
    if eng.empty:
        return {"error": f"engine {engine_id} not found in {s} test data"}
    norm = b.cond.transform(eng)
    n = len(norm)
    base_n, rec_n = max(5, min(20, n // 3)), min(10, n)
    shift = (norm.iloc[-rec_n:][b.sensor_cols].mean() - norm.iloc[:base_n][b.sensor_cols].mean())
    top = shift.sort_values(key=lambda x: x.abs(), ascending=False).head(5)
    out = {"subset": s, "engine_id": engine_id, "cycles_observed": n, "baseline_cycles": base_n,
           "recent_cycles": rec_n,
           "top_drifting_sensors": [{"sensor": k, "shift_sigma": _r(v, 2), "direction": "up" if v > 0 else "down"}
                                    for k, v in top.items()],
           "note": "shift = recent mean minus the engine's own early-life mean, in standard deviations of the "
                   "training fleet's behaviour at the same operating condition"}
    if b.health is not None:
        h = b.prepare(eng)[HEALTH]
        out["health_start"], out["health_now"] = _r(h.iloc[:base_n].mean(), 2), _r(h.iloc[-rec_n:].mean(), 2)
    return out


def simulate_policy(policy: str = "all", cost_ratio: float = 10.0, subset: str | None = None) -> dict:
    s = _subset(subset)
    data = _policy_data(s)
    df = compare(data, cost_ratio)
    if policy != "all":
        df = df[df.policy == policy]
    ref = load_yaml("policy.yaml").get("reference_fixed", 120)

    best = df.loc[df.groupby("policy")["cost"].idxmin()]          # lowest-cost parameter per policy family
    ref_row = df[(df.policy == "fixed") & (df.param == ref)]
    picked = {}
    for role, frame in (("best_of_family", best), ("reference", ref_row)):
        for r in frame.itertuples():
            key = (r.policy, r.param)
            if key in picked:
                picked[key]["role"] += f" + {role}"
                continue
            picked[key] = {"role": role, "policy": r.policy, "param": r.param, "failures": int(r.n_failures),
                           "mean_wasted_cycles": _r(r.mean_wasted_cycles), "total_cost": _r(r.cost, 2),
                           "unscheduled_avoided_vs_reference": int(r.unscheduled_avoided),
                           "life_recovered_cycles_vs_reference": _r(r.life_recovered_cycles)}
    return {"subset": s, "cost_ratio": cost_ratio, "n_held_out_engines": len(data.life),
            "reference": f"fixed schedule at cycle {ref}",
            "rows": list(picked.values()),
            "how_to_read": "each policy family is shown at its lowest-cost parameter; compare families on "
                           "total_cost and failures, and always against the reference row",
            "caveat": "simulated on held-out training engines, all costs are stated assumptions, small sample"}

def search_docs(query: str, k: int = 4) -> dict:
    hits = retriever.search(query, k)
    if not hits:
        return {"passages": [], "note": "no relevant passages found"}
    return {"passages": [{"citation": h["citation"], "text": h["text"][:700],
                          "is_synthetic": h["is_synthetic"], "score": _r(h["score"], 2)} for h in hits]}


TOOLS = {
    "get_engine_rul": (get_engine_rul, EngineArgs, "latest RUL (p10/p50/p90), alert level and health for one engine"),
    "fleet_summary": (fleet_summary, FleetArgs, "riskiest engines ranked by p10 RUL, with alert counts"),
    "explain_engine": (explain_engine, EngineArgs, "which sensors drifted most for one engine"),
    "simulate_policy": (simulate_policy, PolicyArgs, "compare fixed, p10-threshold and oracle removal policies at a cost ratio"),
    "search_docs": (search_docs, SearchArgs, "search the paper, model cards and SOPs"),
}


def run_tool(name: str, args: dict | None) -> dict:
    if name not in TOOLS:
        return {"error": f"unknown tool {name}"}
    fn, model, _ = TOOLS[name]
    try:
        parsed = model(**(args or {}))
    except ValidationError as exc:
        return {"error": f"invalid arguments: {exc.errors()[0]['msg']}"}
    try:
        return fn(**parsed.model_dump(exclude_none=True))
    except Exception as exc:                                  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}