import numpy as np
import pandas as pd

from rul.data.schema import CYCLE, UNIT
from rul.data.windows import make_windows, window_one


def test_window_one_shape_and_front_padding():
    arr = np.arange(6, dtype=np.float32).reshape(3, 2)
    w = window_one(arr, 4)
    assert w.shape == (3, 4, 2)
    assert (w[0] == arr[0]).all()                       # first window is the first row repeated
    assert (w[2][0] == arr[0]).all() and (w[2][1] == arr[0]).all()
    assert (w[2][2] == arr[1]).all() and (w[2][3] == arr[2]).all()


def _two_engines():
    return pd.DataFrame({UNIT: [1] * 6 + [2] * 4, CYCLE: list(range(1, 7)) + list(range(1, 5)),
                         "s2": [1.0] * 6 + [2.0] * 4, "y": list(range(6, 0, -1)) + list(range(4, 0, -1))})


def test_windows_never_cross_engine_boundary():
    ws = make_windows(_two_engines(), ["s2"], window=5, target_col="y")
    assert ws.X.shape == (10, 5, 1)
    assert (ws.X[ws.unit == 1] == 1.0).all()
    assert (ws.X[ws.unit == 2] == 2.0).all()


def test_target_aligned_with_last_row_of_window():
    df = _two_engines()
    ws = make_windows(df, ["s2"], window=3, target_col="y")
    expect = df.sort_values([UNIT, CYCLE])["y"].to_numpy(np.float32)
    assert np.array_equal(ws.y, expect)


def test_last_only_gives_one_window_per_engine_at_final_cycle():
    ws = make_windows(_two_engines(), ["s2"], window=5, last_only=True)
    assert ws.X.shape[0] == 2
    assert ws.cycle.tolist() == [6, 4]


def test_unsorted_input_is_handled():
    df = _two_engines().sample(frac=1.0, random_state=0)
    ws = make_windows(df, ["s2"], window=3, target_col="y")
    assert ws.cycle[:6].tolist() == [1, 2, 3, 4, 5, 6]
