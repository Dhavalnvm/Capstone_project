"""Train one subset end to end: split by engine, fit transforms on train engines only, train LightGBM +
CNN + LSTM, tune the blend on val engines, calibrate the band on calib engines, score the official test set."""
from __future__ import annotations

import json
import time

import numpy as np

from rul.config import ARTIFACTS_DIR, check_subset, data_cfg, load_yaml
from rul.data.conditions import ConditionNormalizer
from rul.data.features import window_features
from rul.data.loader import load_train
from rul.data.schema import HEALTH, RUL_CAPPED, UNIT
from rul.data.sensors import get_sensors
from rul.data.splits import split_units
from rul.data.target import add_rul
from rul.data.windows import make_windows
from rul.evaluation.conformal import conformal_qhat
from rul.evaluation.last_window import evaluate, test_windows
from rul.evaluation.metrics import rmse
from rul.models.anomaly import HealthScorer
from rul.models.baseline_lgbm import fit_lgbm
from rul.models.ensemble import blend, tune_weight
from rul.registry.bundle import ModelBundle
from rul.training.trainer import fit, predict


def train_subset(subset: str, cap: int | None = None, use_health: bool = True, quick: bool = False,
                 tag: str = "main", verbose: bool = True, save: bool = True, lgbm_cycle: bool = True):
    check_subset(subset)
    t0 = time.time()
    cfg = data_cfg()
    cap = cap or cfg["cap"]
    window, seed = cfg["window"], cfg["seed"]
    sensors = get_sensors(subset)

    df = add_rul(load_train(subset), cap)
    units = split_units(df[UNIT].unique(), cfg["val_frac"], cfg["calib_frac"], seed)
    raw = {k: df[df[UNIT].isin(u)] for k, u in units.items()}

    cond = ConditionNormalizer(cfg["n_clusters"][subset], seed).fit(raw["train"])   # train engines only
    normed = {k: cond.transform(v) for k, v in raw.items()}

    health, cols = None, list(sensors)
    if use_health:
        health = HealthScorer(sensors, load_yaml("anomaly.yaml"), seed).fit(normed["train"])
        for v in normed.values():
            v[HEALTH] = health.score(v[sensors].to_numpy(np.float32))
        cols = sensors + [HEALTH]

    ws = {k: make_windows(v, cols, window, RUL_CAPPED) for k, v in normed.items()}
    Xtr, ytr, Xv, yv, Xc, yc = (ws["train"].X, ws["train"].y, ws["val"].X, ws["val"].y,
                                ws["calib"].X, ws["calib"].y)
    late_v, late_c = yv < cap, yc < cap            # degrading region: true RUL below the cap
    if verbose:
        print(f"{subset}: train/val/calib engines = "
              f"{len(units['train'])}/{len(units['val'])}/{len(units['calib'])}, "
              f"windows = {len(Xtr)}/{len(Xv)}/{len(Xc)}, features = {len(cols)}, "
              f"window = {window}, lgbm_cycle = {lgbm_cycle}")

    # 1) LightGBM baseline on rolling-window features (cycle count optional)
    cyc = lambda w: w.cycle if lgbm_cycle else None
    f_tr = window_features(Xtr, cyc(ws["train"]))
    f_v = window_features(Xv, cyc(ws["val"]))
    lgbm = fit_lgbm(f_tr, ytr, f_v, yv, seed)

    # 2) deep nets, several seeds each; early stopping on the degrading region only
    nets, val_preds = [], {"cnn": [], "lstm": []}
    for kind, name in (("cnn", "train_cnn.yaml"), ("lstm", "train_lstm.yaml")):
        tcfg = load_yaml(name)
        for s in (tcfg["seeds"][:1] if quick else tcfg["seeds"]):
            m = fit(kind, tcfg, Xtr, ytr, Xv, yv, y_scale=cap, seed=s,
                    epochs=12 if quick else None, verbose=False, val_mask=late_v)
            nets.append({"kind": kind, "cfg": tcfg, "seed": s, "state": m.state_dict()})
            val_preds[kind].append(predict(m, Xv, cap))
            if verbose:
                print(f"  trained {kind} seed={s}")

    # 3) blend weight on val engines, conformal q on calib engines
    pv = {k: np.mean(v, axis=0) for k, v in val_preds.items()}
    w = tune_weight(pv["cnn"][late_v, 1], pv["lstm"][late_v, 1], yv[late_v])
    weights = {"cnn": w, "lstm": 1.0 - w}
    bundle = ModelBundle(subset, cap, window, list(sensors), cond, health, nets, weights, 0.0, float(cap),
                         {"tag": tag, "use_health": use_health, "quick": quick})
    ens_c = bundle.blend(bundle.predict_parts(Xc))
    bundle.qhat = conformal_qhat(yc[late_c], ens_c[late_c, 0], ens_c[late_c, 2], cfg["conformal_alpha"])

    # 4) official test set: last window of each test engine
    ws_test, y_true = test_windows(bundle, subset)
    lgbm_med = lgbm.predict(window_features(ws_test.X, cyc(ws_test)))
    test = evaluate(bundle, ws_test, y_true, extra={"lgbm": lgbm_med})

    ens_v = blend(pv, weights)
    metrics = {
        "subset": subset, "cap": cap, "use_health": use_health, "quick": quick, "window": window,
        "lgbm_cycle": lgbm_cycle, "sensors": sensors, "weights": weights, "qhat": bundle.qhat,
        "engines": {k: int(len(u)) for k, u in units.items()},
        "val_rmse_degrading": {
            "lgbm": rmse(yv[late_v], lgbm.predict(f_v)[late_v]),
            "cnn": rmse(yv[late_v], pv["cnn"][late_v, 1]),
            "lstm": rmse(yv[late_v], pv["lstm"][late_v, 1]),
            "ensemble": rmse(yv[late_v], ens_v[late_v, 1])},
        "test": test, "seconds": round(time.time() - t0, 1)}
    bundle.meta["metrics"] = metrics

    if save:
        out = ARTIFACTS_DIR / subset / tag
        out.mkdir(parents=True, exist_ok=True)
        bundle.save(out / "bundle.pt")
        (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return bundle, metrics