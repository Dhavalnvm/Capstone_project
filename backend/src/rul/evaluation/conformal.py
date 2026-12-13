"""Split-conformal calibration of the 10/90 quantile band (conformalized quantile regression).
Calibrate on held-out engines, restricted to the degrading region (true RUL below the cap), so the
easy flat region does not shrink the correction."""
from __future__ import annotations

import math

import numpy as np


def conformal_qhat(y: np.ndarray, lo: np.ndarray, hi: np.ndarray, alpha: float) -> float:
    scores = np.maximum(lo - y, y - hi)
    n = len(scores)
    if n == 0:
        return 0.0
    k = min(n, math.ceil((n + 1) * (1 - alpha)))
    return float(np.sort(scores)[k - 1])