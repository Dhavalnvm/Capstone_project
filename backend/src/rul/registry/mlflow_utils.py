"""MLflow logging. Failure here must never break training, so everything is wrapped."""
from __future__ import annotations

import os
from pathlib import Path


def _flatten(metrics: dict) -> dict[str, float]:
    out: dict[str, float] = {}
    for model, block in metrics["test"].items():
        for k, v in block.items():
            if isinstance(v, (int, float)):
                out[f"test_{model}_{k}"] = float(v)
    for model, v in metrics["val_rmse_degrading"].items():
        out[f"val_rmse_{model}"] = float(v)
    out["qhat"] = float(metrics["qhat"])
    out["seconds"] = float(metrics["seconds"])
    return out


def log_run(bundle, metrics: dict, out_dir: Path) -> str | None:
    """Log params, metrics and the saved artifacts. Returns the run id, or None if MLflow is unavailable."""
    try:
        import mlflow

        mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "file:./mlruns"))
        mlflow.set_experiment("rul-cmapss")
        with mlflow.start_run(run_name=f"{bundle.subset}-{bundle.meta.get('tag', 'main')}") as run:
            mlflow.log_params({
                "subset": bundle.subset, "cap": bundle.cap, "window": bundle.window,
                "n_sensors": len(bundle.sensor_cols), "use_health": bundle.health is not None,
                "n_nets": len(bundle.nets), "quick": metrics.get("quick", False),
                "lgbm_cycle": metrics.get("lgbm_cycle", True)})
            mlflow.log_metrics(_flatten(metrics))
            mlflow.log_artifacts(str(out_dir))
            (Path(out_dir) / "mlflow_run_id.txt").write_text(run.info.run_id, encoding="utf-8")
            return run.info.run_id
    except Exception as exc:                                  # noqa: BLE001
        print(f"[mlflow] logging skipped: {exc}")
        return None