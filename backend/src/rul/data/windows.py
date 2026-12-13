"""Per-engine sliding windows. A window never crosses an engine boundary.
Engines (or early cycles) shorter than the window are padded at the start by repeating the first row,
so every cycle gets a window. That is also what live scoring does."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from rul.data.schema import CYCLE, UNIT


@dataclass
class WindowSet:
    X: np.ndarray                  # (N, W, F) float32
    y: np.ndarray | None           # (N,) or None
    unit: np.ndarray               # (N,)
    cycle: np.ndarray              # (N,) cycle at the window's last row


def window_one(arr: np.ndarray, window: int) -> np.ndarray:
    """arr (T, F) -> (T, W, F), one window ending at every cycle, front-padded."""
    pad = np.repeat(arr[:1], window - 1, axis=0)
    padded = np.concatenate([pad, arr], axis=0)
    win = sliding_window_view(padded, window, axis=0)          # (T, F, W)
    return np.ascontiguousarray(np.transpose(win, (0, 2, 1)))


def make_windows(df: pd.DataFrame, feature_cols: list[str], window: int,
                 target_col: str | None = None, last_only: bool = False) -> WindowSet:
    xs, ys, us, cs = [], [], [], []
    for unit, g in df.groupby(UNIT, sort=True):
        g = g.sort_values(CYCLE)
        win = window_one(g[feature_cols].to_numpy(np.float32), window)
        sl = slice(-1, None) if last_only else slice(None)
        xs.append(win[sl])
        us.append(np.full(len(win[sl]), unit))
        cs.append(g[CYCLE].to_numpy()[sl])
        if target_col:
            ys.append(g[target_col].to_numpy(np.float32)[sl])
    return WindowSet(np.concatenate(xs), np.concatenate(ys) if target_col else None,
                     np.concatenate(us), np.concatenate(cs))