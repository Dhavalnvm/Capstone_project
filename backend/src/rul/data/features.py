"""Rolling-window summary features for the LightGBM baseline, computed from the same windows the nets use."""
from __future__ import annotations

import numpy as np


def window_features(X: np.ndarray, cycles: np.ndarray | None = None) -> np.ndarray:
    """X (N, W, F) -> (N, 6F [+1]): last, mean, std, min, max, slope per sensor (+ cycle count)."""
    _, W, _ = X.shape
    t = np.arange(W, dtype=np.float32) - (W - 1) / 2
    slope = np.einsum("nwf,w->nf", X, t) / float((t ** 2).sum())
    feats = [X[:, -1, :], X.mean(1), X.std(1), X.min(1), X.max(1), slope]
    if cycles is not None:
        feats.append(cycles.reshape(-1, 1).astype(np.float32))
    return np.concatenate(feats, axis=1).astype(np.float32)


def feature_names(cols: list[str], with_cycle: bool = True) -> list[str]:
    names = [f"{c}_{k}" for k in ("last", "mean", "std", "min", "max", "slope") for c in cols]
    return names + (["cycle"] if with_cycle else [])