import numpy as np
import pandas as pd
import pytest

from rul.data.schema import COLUMNS, CYCLE, UNIT
from rul.data.validate import _check_frame


def _frame(lengths=(5, 4)) -> pd.DataFrame:
    rows = []
    for u, n in enumerate(lengths, start=1):
        for c in range(1, n + 1):
            rows.append([u, c, *np.random.default_rng(c).normal(size=len(COLUMNS) - 2)])
    return pd.DataFrame(rows, columns=COLUMNS)


def test_valid_frame_passes():
    _check_frame(_frame(), "ok")


def test_wrong_columns():
    with pytest.raises(ValueError, match="wrong columns"):
        _check_frame(_frame().drop(columns=["s21"]), "bad")


def test_nan_rejected():
    df = _frame()
    df.loc[3, "s5"] = np.nan
    with pytest.raises(ValueError, match="NaN"):
        _check_frame(df, "bad")


def test_cycle_gap_rejected():
    df = _frame()
    df = df[~((df[UNIT] == 1) & (df[CYCLE] == 3))]
    with pytest.raises(ValueError, match="not 1"):
        _check_frame(df, "bad")
