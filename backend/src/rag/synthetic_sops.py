"""Writes (a) clearly labelled SYNTHETIC SOP documents and (b) model cards built from real saved metrics.
    python -m rag.synthetic_sops"""
from __future__ import annotations

import json

from rul.config import ARTIFACTS_DIR, CORPUS_DIR, data_cfg, load_yaml
from rul.registry.active import active_tag, available_subsets

BANNER = "> SYNTHETIC EXAMPLE: written for this demo project. Not a real airline, MRO or OEM procedure.\n\n"


def _sops() -> dict[str, str]:
    a, p, d = load_yaml("alerts.yaml"), load_yaml("policy.yaml"), data_cfg()
    nominal = int(round((1 - d["conformal_alpha"]) * 100))
    return {
        "sop_01_alert_handling.md": BANNER + f"""# SOP-01 Alert handling (synthetic)
Alerts are driven by the lower-quantile (p10) predicted remaining useful life (RUL), in flight cycles.

| Level | Trigger | Action |
|---|---|---|
| watch | p10 RUL <= {a['watch']} cycles, or health score >= {a['health_watch']} | Add to weekly review. No change to the plan. |
| warning | p10 RUL <= {a['warning']} cycles | Reliability engineer reviews the engine within one shift and drafts a removal window. |
| critical | p10 RUL <= {a['critical']} cycles | Notify planning immediately and schedule removal at the next maintenance opportunity. |

An alert is raised only when an engine's level rises, not on every cycle. A health score at or above {a['health_watch']} alone raises at most a watch.
""",
        "sop_02_removal_criteria.md": BANNER + f"""# SOP-02 Removal criteria (synthetic)
Remove an engine when its p10 RUL falls to the removal margin chosen by planning. The simulator compares margins of 0 to 40 cycles.
Rules of thumb for this demo: a critical alert (p10 RUL <= {a['critical']}) means remove at the next opportunity. A warning (p10 RUL <= {a['warning']}) means plan the removal. A watch never triggers removal on its own.
Always use p10, not the median (p50). Removing on the median accepts roughly a 50% chance that the engine is already past its predicted life.
""",
        "sop_03_escalation.md": BANNER + """# SOP-03 Escalation (synthetic)
Roles in this demo: Reliability Engineer on duty, Maintenance Planning, Fleet Operations Control.
- warning: Reliability Engineer informs Maintenance Planning within one shift.
- critical: Reliability Engineer informs Maintenance Planning and Fleet Operations Control immediately and records the decision.
- Any disagreement between the model and an inspection finding is escalated to the Reliability lead, and the inspection finding wins.
""",
        "sop_04_reading_intervals.md": BANNER + f"""# SOP-04 Reading prediction intervals (synthetic)
Each prediction has p10, p50 and p90 RUL. The p10 to p90 band is a {nominal}% interval, calibrated with split conformal prediction on engines held out from training.
A wide band means high uncertainty: act on p10. Early in an engine's life the model reports a capped RUL of about {d['cap']} cycles, so a prediction near {d['cap']} means "healthy, no sign of wear yet", not a precise forecast.
Predictions use a window of the last {d['window']} cycles. Engines with fewer cycles are padded by repeating their first reading, so very early predictions are less reliable.
""",
        "sop_05_cost_assumptions.md": BANNER + f"""# SOP-05 Cost assumptions in the policy simulator (synthetic)
C-MAPSS contains no cost data, so every cost here is an assumption. A planned removal costs {p['removal_cost']} unit. Wasted life is valued at {p['removal_cost']} per {p['life_ref_cycles']} unused cycles. An in-service failure (aircraft on ground) costs the AOG ratio times one removal.
The ratio is swept over {p['cost_ratios']} rather than fixed, because the true ratio depends on the operator.
The simulator replays held-out run-to-failure engines under three policies: a fixed schedule, a p10 threshold, and an oracle that removes just before true failure.
""",
        "sop_06_scope_and_limits.md": BANNER + """# SOP-06 Scope and limits (synthetic)
The data is NASA C-MAPSS: simulated turbofan run-to-failure trajectories in four subsets (FD001 to FD004) that differ in operating conditions and fault modes. No real engine is involved.
Results do not transfer to real engines without retraining and validation on real data. Subsets with six operating conditions (FD002, FD004) are harder than single-condition subsets (FD001, FD003).
""",
    }


def _model_card(s: str, m: dict) -> str:
    t, c = m["test"], m["test"]["conformal"]
    rows = "\n".join(f"| {k} | {t[k]['rmse']:.2f} | {t[k]['nasa']:.0f} | {t[k]['rmse_capped_truth']:.2f} |"
                     for k in ("lgbm", "cnn", "lstm", "ensemble"))
    return f"""# Model card {s}
Trained on {m['engines']['train']} engines, with {m['engines']['val']} validation and {m['engines']['calib']} calibration engines held out. RUL cap {m['cap']}, window {m['window']} cycles, {len(m['sensors'])} sensors, health channel {'on' if m['use_health'] else 'off'}.

Official test set (last window of each test engine):

| Model | RMSE vs raw truth | NASA score | RMSE vs capped truth |
|---|---|---|---|
{rows}

Conformal 10/90 band: coverage {c['coverage']:.2f} against nominal {c['nominal']:.2f}, mean width {c['mean_width']:.1f} cycles.
Lower NASA score is better, and late predictions are penalised more than early ones. These figures come from a single split and a single test set.
"""


def main() -> None:
    sop_dir, card_dir = CORPUS_DIR / "sops_synthetic", CORPUS_DIR / "model_cards"
    sop_dir.mkdir(parents=True, exist_ok=True)
    card_dir.mkdir(parents=True, exist_ok=True)
    for name, text in _sops().items():
        (sop_dir / name).write_text(text, encoding="utf-8")
    print(f"wrote {len(_sops())} synthetic SOPs to {sop_dir}")
    for s in available_subsets():
        path = ARTIFACTS_DIR / s / active_tag(s) / "metrics.json"
        if path.exists():
            (card_dir / f"model_card_{s}.md").write_text(
                _model_card(s, json.loads(path.read_text(encoding="utf-8"))), encoding="utf-8")
            print(f"wrote model card for {s}")


if __name__ == "__main__":
    main()