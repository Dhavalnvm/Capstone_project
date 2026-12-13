"""One-time load of the raw C-MAPSS files.   python -m db.load_cmapss [--reset]"""
from __future__ import annotations

import argparse

import pandas as pd

from db.clickhouse.client import command, insert_df, query_rows
from rul.config import SUBSETS
from rul.data.loader import load_rul, load_test, load_train
from rul.data.schema import OP_COLS, SENSOR_COLS
from rul.data.validate import validate_subset


def _cycles_frame(subset: str, split: str) -> pd.DataFrame:
    df = (load_train if split == "train" else load_test)(subset).rename(columns={"unit": "unit_id"})
    df.insert(0, "split", split)
    df.insert(0, "subset", subset)
    df["unit_id"] = df["unit_id"].astype("uint16")
    df["cycle"] = df["cycle"].astype("uint16")
    df[OP_COLS + SENSOR_COLS] = df[OP_COLS + SENSOR_COLS].astype("float32")
    return df


def _truth_frame(subset: str) -> pd.DataFrame:
    units = sorted(load_test(subset)["unit"].unique())
    rul = load_rul(subset)
    return pd.DataFrame({"subset": subset, "unit_id": pd.Series(units, dtype="uint16"),
                         "true_rul": pd.Series(rul, dtype="float64").round().astype("uint16")})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true", help="truncate cycles and rul_truth first")
    a = ap.parse_args()
    if a.reset:
        command("TRUNCATE TABLE {db}.cycles")
        command("TRUNCATE TABLE {db}.rul_truth")
    for s in SUBSETS:
        have = query_rows("SELECT count() AS n FROM {db}.cycles WHERE subset = {s:String}", {"s": s})[0]["n"]
        if have:
            print(f"{s}: {have} rows already loaded, skipping (use --reset to reload)")
            continue
        print(validate_subset(s))
        for split in ("train", "test"):
            df = _cycles_frame(s, split)
            insert_df("cycles", df)
            print(f"  {s} {split}: {len(df)} rows")
        insert_df("rul_truth", _truth_frame(s))


if __name__ == "__main__":
    main()