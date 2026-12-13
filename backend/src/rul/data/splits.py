"""Split by engine unit, never by row. Official test engines are untouched until the final report."""
from __future__ import annotations

import numpy as np
from sklearn.model_selection import GroupKFold


def split_units(units, val_frac: float, calib_frac: float, seed: int) -> dict[str, np.ndarray]:
    u = np.random.default_rng(seed).permutation(np.unique(units))
    n_val = max(1, round(len(u) * val_frac))
    n_cal = max(1, round(len(u) * calib_frac))
    return {"val": np.sort(u[:n_val]), "calib": np.sort(u[n_val:n_val + n_cal]),
            "train": np.sort(u[n_val + n_cal:])}


def group_kfold_indices(groups: np.ndarray, n_splits: int = 5):
    """Row-index folds with whole engines kept together."""
    dummy = np.zeros(len(groups))
    yield from GroupKFold(n_splits=n_splits).split(dummy, groups=groups)