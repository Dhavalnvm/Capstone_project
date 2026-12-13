"""Official test protocol: score the last window of each test engine against RUL_FD00X.txt."""
from __future__ import annotations

import numpy as np

from rul.config import data_cfg
from rul.data.loader import load_rul, load_test
from rul.data.windows import WindowSet, make_windows
from rul.evaluation.metrics import interval_coverage, nasa_score, rmse


def test_windows(bundle, subset: str) -> tuple[WindowSet, np.ndarray]:
    prepared = bundle.prepare(load_test(subset))
    ws = make_windows(prepared, bundle.feature_cols, bundle.window, None, last_only=True)
    y_true = load_rul(subset)
    if len(y_true) != len(ws.X):
        raise ValueError(f"{subset}: {len(ws.X)} test windows vs {len(y_true)} RUL rows")
    return ws, y_true


def score_block(y_true: np.ndarray, med: np.ndarray, cap: int) -> dict:
    yc = np.minimum(y_true, cap)
    return {"rmse": rmse(y_true, med), "nasa": nasa_score(y_true, med),
            "rmse_capped_truth": rmse(yc, med), "nasa_capped_truth": nasa_score(yc, med)}


def evaluate(bundle, ws: WindowSet, y_true: np.ndarray, extra: dict | None = None) -> dict:
    cap = bundle.cap
    parts = bundle.predict_parts(ws.X)
    out = {k: score_block(y_true, v[:, 1], cap) for k, v in parts.items()}
    for name, med in (extra or {}).items():
        out[name] = score_block(y_true, med, cap)
    ens = bundle.blend(parts)
    out["ensemble"] = score_block(y_true, ens[:, 1], cap)
    y_cap = np.minimum(y_true, cap)
    cal = bundle.predict(ws.X, calibrated=True)
    out["ensemble"]["raw_band_coverage"] = interval_coverage(y_cap, ens[:, 0], ens[:, 2])
    out["conformal"] = {"coverage": interval_coverage(y_cap, cal[:, 0], cal[:, 2]),
                        "mean_width": float(np.mean(cal[:, 2] - cal[:, 0])),
                        "nominal": 1 - data_cfg()["conformal_alpha"]}
    return out