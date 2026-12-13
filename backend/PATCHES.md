# Two function-level patches (apply by hand)

## backend/src/rag/retriever.py : replace `citation`
    def citation(meta: dict) -> str:
        title = meta.get("title", "unknown")
        page = meta.get("page", -1)
        text = f"{title}, p. {page}" if isinstance(page, int) and page > 0 else title
        if meta.get("is_synthetic") and "synthetic" not in title.lower():
            text += " (synthetic example)"
        return text

## backend/src/agent/tools.py : replace `simulate_policy`
    def simulate_policy(policy: str = "all", cost_ratio: float = 10.0, subset: str | None = None) -> dict:
        s = _subset(subset)
        data = _policy_data(s)
        df = compare(data, cost_ratio)
        if policy != "all":
            df = df[df.policy == policy]
        ref = load_yaml("policy.yaml").get("reference_fixed", 120)

        best = df.loc[df.groupby("policy")["cost"].idxmin()]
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
