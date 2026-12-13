"""Per-engine rolling window of prepared feature rows. Front-padding repeats the engine's first row,
exactly as training windows do, so live scores match offline scores."""
from __future__ import annotations

from collections import deque

import numpy as np


class EngineBuffer:
    def __init__(self, window: int):
        self.window = window
        self._rows: dict[int, deque] = {}

    def push(self, unit: int, vec: np.ndarray) -> None:
        self._rows.setdefault(unit, deque(maxlen=self.window)).append(np.asarray(vec, dtype=np.float32))

    def window_for(self, unit: int) -> np.ndarray:
        arr = np.stack(self._rows[unit])
        if len(arr) < self.window:
            arr = np.concatenate([np.repeat(arr[:1], self.window - len(arr), axis=0), arr])
        return arr

    def reset(self, unit: int | None = None) -> None:
        if unit is None:
            self._rows.clear()
        else:
            self._rows.pop(unit, None)

    def size(self, unit: int) -> int:
        return len(self._rows.get(unit, ()))