"""Write paths: predictions, alerts, model registry. Also: python -m db.fleet registers the active bundles."""
from __future__ import annotations

import pandas as pd

from db.clickhouse.client import command, insert_df
from rul.config import ARTIFACTS_DIR

_PRED_COLS = ["subset", "unit_id", "cycle", "model_version", "rul_p10", "rul_p50", "rul_p90",
              "health_score", "alert_level"]


def write_predictions(df: pd.DataFrame) -> int:
    out = df[_PRED_COLS].copy()
    out[["unit_id", "cycle"]] = out[["unit_id", "cycle"]].astype("uint16")
    out[["rul_p10", "rul_p50", "rul_p90", "health_score"]] = \
        out[["rul_p10", "rul_p50", "rul_p90", "health_score"]].astype("float32")
    insert_df("predictions", out)
    return len(out)


def write_alerts(events: list[dict]) -> int:
    if not events:
        return 0
    out = pd.DataFrame(events)[["subset", "unit_id", "cycle", "level", "reason", "rul_p10"]].copy()
    out[["unit_id", "cycle"]] = out[["unit_id", "cycle"]].astype("uint16")
    out["rul_p10"] = out["rul_p10"].astype("float32")
    insert_df("alerts", out)
    return len(out)


def reset_replay() -> None:
    """Clear everything the live replay wrote. The static tables are untouched."""
    for table in ("predictions", "fleet_latest", "alerts"):
        command(f"TRUNCATE TABLE {{db}}.{table}")


def register_model(bundle, model_version: str, mlflow_run_id: str = "", active: bool = True) -> int:
    test = bundle.meta.get("metrics", {}).get("test", {})
    rows = []
    for mtype in ("lgbm", "cnn", "lstm", "ensemble"):
        b = test.get(mtype)
        if not b:
            continue
        rows.append({
            "model_version": model_version, "model_type": mtype, "subset": bundle.subset,
            "rul_cap": bundle.cap, "window_len": bundle.window, "rmse": b["rmse"], "nasa_score": b["nasa"],
            "coverage_80": test.get("conformal", {}).get("coverage", 0.0) if mtype == "ensemble" else 0.0,
            "mlflow_run_id": mlflow_run_id, "is_active": int(active)})
    if not rows:
        return 0
    df = pd.DataFrame(rows).astype({"rul_cap": "uint16", "window_len": "uint16", "rmse": "float32",
                                    "nasa_score": "float32", "coverage_80": "float32", "is_active": "uint8"})
    insert_df("model_registry", df)
    return len(df)


def main() -> None:
    from rul.registry.active import active_tag, available_subsets, load_active_bundle, model_version

    for s in available_subsets():
        tag = active_tag(s)
        run_file = ARTIFACTS_DIR / s / tag / "mlflow_run_id.txt"
        run_id = run_file.read_text(encoding="utf-8").strip() if run_file.exists() else ""
        n = register_model(load_active_bundle(s), model_version(s), run_id)
        print(f"{s}: registered {n} rows for {model_version(s)}")


if __name__ == "__main__":
    main()