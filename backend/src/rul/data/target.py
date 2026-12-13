"""Engineer the RUL target: max_cycle - cycle, then cap (piecewise-linear)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from rul.data.schema import CYCLE, RUL, RUL_CAPPED, UNIT


def add_rul(df: pd.DataFrame, cap: int | None = None) -> pd.DataFrame:
    out = df.copy()
    life = out.groupby(UNIT)[CYCLE].transform("max")
    out[RUL] = (life - out[CYCLE]).astype(float)
    out[RUL_CAPPED] = out[RUL].clip(upper=cap) if cap else out[RUL]
    return out


def cap_rul(rul, cap: int):
    return np.minimum(np.asarray(rul, dtype=float), cap)