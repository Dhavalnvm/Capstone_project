"""python -m rul.evaluation.report [--tag main]: per-subset results table."""
from __future__ import annotations

import argparse
import json

from rul.config import ARTIFACTS_DIR, SUBSETS


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="main")
    tag = ap.parse_args().tag
    lines = [f"# Test results (tag: {tag})", "",
             "| Subset | Model | RMSE (raw truth) | NASA score | RMSE (capped truth) |",
             "|---|---|---|---|---|"]
    cov = ["", "| Subset | Raw band coverage | Conformal coverage | Nominal | Mean width |", "|---|---|---|---|---|"]
    for s in SUBSETS:
        path = ARTIFACTS_DIR / s / tag / "metrics.json"
        if not path.exists():
            continue
        t = json.loads(path.read_text(encoding="utf-8"))["test"]
        for model in ("lgbm", "cnn", "lstm", "ensemble"):
            b = t[model]
            lines.append(f"| {s} | {model} | {b['rmse']:.2f} | {b['nasa']:.0f} | {b['rmse_capped_truth']:.2f} |")
        c = t["conformal"]
        cov.append(f"| {s} | {t['ensemble']['raw_band_coverage']:.2f} | {c['coverage']:.2f} | "
                   f"{c['nominal']:.2f} | {c['mean_width']:.1f} |")
    text = "\n".join(lines + cov)
    print(text)
    (ARTIFACTS_DIR / f"report_{tag}.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()