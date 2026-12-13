"""python -m rul.training.train --subset FD001 [--quick] [--no-health] [--lgbm-no-cycle] [--cap 115] [--tag name]"""
from __future__ import annotations

import argparse

from rul.config import ARTIFACTS_DIR, expand_subsets
from rul.training.pipeline import train_subset


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default="FD001", help="FD001..FD004 or all")
    ap.add_argument("--cap", type=int, default=None)
    ap.add_argument("--no-health", action="store_true", help="ablation: drop the health-score channel")
    ap.add_argument("--lgbm-no-cycle", action="store_true", help="ablation: drop cycle count from LightGBM")
    ap.add_argument("--quick", action="store_true", help="1 seed per model, 12 epochs: smoke test")
    ap.add_argument("--tag", default="main")
    a = ap.parse_args()
    for subset in expand_subsets(a.subset):
        bundle, m = train_subset(subset, a.cap, not a.no_health, a.quick, a.tag,
                                 lgbm_cycle=not a.lgbm_no_cycle)
        t = m["test"]
        print(f"{subset} [{a.tag}] test RMSE  lgbm={t['lgbm']['rmse']:.2f}  cnn={t['cnn']['rmse']:.2f}  "
              f"lstm={t['lstm']['rmse']:.2f}  ensemble={t['ensemble']['rmse']:.2f}  "
              f"| NASA ensemble={t['ensemble']['nasa']:.0f}  "
              f"| band coverage={t['conformal']['coverage']:.2f} (nominal {t['conformal']['nominal']:.2f})  "
              f"| {m['seconds']}s")
        try:                                              # optional MLflow logging (Part 3)
            from rul.registry import mlflow_utils
            if hasattr(mlflow_utils, "log_run"):
                mlflow_utils.log_run(bundle, m, ARTIFACTS_DIR / subset / a.tag)
        except ImportError:
            pass


if __name__ == "__main__":
    main()