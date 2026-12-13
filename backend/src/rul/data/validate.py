"""Fail loudly on a bad or partial download."""
from __future__ import annotations

from rul.config import data_cfg
from rul.data.loader import load_rul, load_test, load_train
from rul.data.schema import COLUMNS, CYCLE, UNIT


def _check_frame(df, label: str) -> int:
    if list(df.columns) != COLUMNS:
        raise ValueError(f"{label}: wrong columns")
    if df.isna().any().any():
        raise ValueError(f"{label}: contains NaN")
    g = df.groupby(UNIT)[CYCLE]
    if not ((g.min() == 1) & (g.max() == g.size())).all():
        raise ValueError(f"{label}: cycles are not 1..T for every engine")
    return int(g.ngroups)


def validate_subset(subset: str) -> dict:
    exp = data_cfg()["expected_engines"][subset]
    n_train = _check_frame(load_train(subset), f"train_{subset}")
    n_test = _check_frame(load_test(subset), f"test_{subset}")
    n_rul = len(load_rul(subset))
    if (n_train, n_test) != (exp["train"], exp["test"]):
        raise ValueError(f"{subset}: engines train/test {n_train}/{n_test}, expected {exp}")
    if n_rul != n_test:
        raise ValueError(f"{subset}: {n_rul} RUL rows for {n_test} test engines")
    return {"subset": subset, "train_engines": n_train, "test_engines": n_test, "rul_rows": n_rul}


if __name__ == "__main__":
    from rul.config import SUBSETS

    for s in SUBSETS:
        print(validate_subset(s))