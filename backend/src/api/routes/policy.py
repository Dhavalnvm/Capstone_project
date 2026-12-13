from __future__ import annotations

from fastapi import APIRouter, Request

from api.deps import db_call, policy_data, resolve_subset
from api.schemas import PolicyRequest, PolicyResponse, PolicyRow, SweepRow
from db.clickhouse import queries
from rul.config import load_yaml
from rul.policy.costs import best_per_policy, cost_sweep
from rul.policy.simulator import compare, run_all
from rul.registry.active import model_version

router = APIRouter(tags=["policy"])


def _work(subset: str, ratio: float):
    data = policy_data(subset)                                # first call scores the held-out engines (slow)
    return data, compare(data, ratio), best_per_policy(cost_sweep(run_all(data)))


@router.post("/policy/simulate", response_model=PolicyResponse)
async def simulate(req: PolicyRequest, request: Request):
    s = resolve_subset(request, req.subset)
    data, cmp, sweep = await db_call(_work, s, req.cost_ratio)
    saved = False
    if req.save:
        try:
            await db_call(queries.save_policy_runs, cmp, s, model_version(s))
            saved = True
        except Exception:                                     # noqa: BLE001  (db down: still return the result)
            pass
    return PolicyResponse(
        subset=s, cost_ratio=req.cost_ratio, n_held_out_engines=len(data.life),
        reference=f"fixed schedule at cycle {load_yaml('policy.yaml').get('reference_fixed', 120)}",
        rows=[PolicyRow(policy=r.policy, param=r.param, n_failures=int(r.n_failures),
                        mean_wasted_cycles=float(r.mean_wasted_cycles), cost=float(r.cost),
                        unscheduled_avoided=int(r.unscheduled_avoided),
                        life_recovered_cycles=float(r.life_recovered_cycles)) for r in cmp.itertuples()],
        sweep=[SweepRow(policy=r.policy, param=r.param, cost_ratio=r.cost_ratio, total_cost=r.total_cost)
               for r in sweep.itertuples()],
        saved=saved,
        caveat="Simulated on held-out training engines (test engines are truncated before failure). "
               "All costs are stated assumptions. Small sample.")