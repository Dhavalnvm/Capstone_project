import numpy as np
import pandas as pd

from rul.data.schema import CYCLE, RUL, RUL_CAPPED, UNIT
from rul.data.target import add_rul, cap_rul


def _df():
    return pd.DataFrame({UNIT: [1] * 5 + [2] * 3, CYCLE: [1, 2, 3, 4, 5, 1, 2, 3]})


def test_rul_counts_down_to_zero_per_engine():
    out = add_rul(_df())
    assert out[out[UNIT] == 1][RUL].tolist() == [4, 3, 2, 1, 0]
    assert out[out[UNIT] == 2][RUL].tolist() == [2, 1, 0]


def test_cap_is_piecewise_linear():
    out = add_rul(_df(), cap=2)
    assert out[out[UNIT] == 1][RUL_CAPPED].tolist() == [2, 2, 2, 1, 0]


def test_no_cap_leaves_target_unchanged():
    out = add_rul(_df())
    assert (out[RUL] == out[RUL_CAPPED]).all()


def test_input_not_mutated():
    df = _df()
    add_rul(df, cap=3)
    assert RUL not in df.columns


def test_cap_rul_array():
    assert np.array_equal(cap_rul([10, 125, 200], 125), [10, 125, 125])
