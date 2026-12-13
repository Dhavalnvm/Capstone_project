import numpy as np

from rul.data.splits import group_kfold_indices, split_units


def test_split_is_disjoint_and_complete():
    units = np.arange(1, 101)
    s = split_units(units, 0.15, 0.15, seed=42)
    parts = [set(s["train"]), set(s["val"]), set(s["calib"])]
    assert not (parts[0] & parts[1]) and not (parts[0] & parts[2]) and not (parts[1] & parts[2])
    assert set().union(*parts) == set(units)
    assert len(s["val"]) == 15 and len(s["calib"]) == 15 and len(s["train"]) == 70


def test_split_ignores_repeated_rows():
    rows = np.repeat(np.arange(1, 21), 50)                # 20 engines, 50 rows each
    s = split_units(rows, 0.15, 0.15, seed=1)
    assert len(s["train"]) + len(s["val"]) + len(s["calib"]) == 20


def test_split_is_reproducible_and_seed_sensitive():
    units = np.arange(1, 101)
    a, b, c = split_units(units, 0.15, 0.15, 7), split_units(units, 0.15, 0.15, 7), split_units(units, 0.15, 0.15, 8)
    assert np.array_equal(a["val"], b["val"])
    assert not np.array_equal(a["val"], c["val"])


def test_group_kfold_keeps_engines_together():
    groups = np.repeat(np.arange(1, 31), 10)
    for tr, te in group_kfold_indices(groups, n_splits=5):
        assert not (set(groups[tr]) & set(groups[te]))
