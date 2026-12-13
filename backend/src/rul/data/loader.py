"""Read the space-separated C-MAPSS files. Tolerates hash-prefixed names like 9eb512e0-train_FD001.txt."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from rul.config import RAW_DIR, check_subset
from rul.data.schema import COLUMNS


def _find(kind: str, subset: str) -> Path:
    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Raw data folder does not exist: {RAW_DIR}")
    target = f"{kind}_{subset}".lower()
    hits = sorted(p for p in RAW_DIR.rglob("*")
                  if p.is_file() and target in p.name.lower() and ".txt" in p.name.lower())
    if hits:
        return hits[0]
    found = [str(p.relative_to(RAW_DIR)) for p in RAW_DIR.rglob("*") if p.is_file()][:20]
    raise FileNotFoundError(
        f"No file matching '{target}*.txt' under {RAW_DIR}. Files found there: {found or 'none'}")

def _read(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=r"\s+", header=None)
    if df.shape[1] != len(COLUMNS):
        raise ValueError(f"{path.name}: expected {len(COLUMNS)} columns, got {df.shape[1]}")
    df.columns = COLUMNS
    df["unit"] = df["unit"].astype(int)
    df["cycle"] = df["cycle"].astype(int)
    return df


def load_train(subset: str) -> pd.DataFrame:
    return _read(_find("train", check_subset(subset)))


def load_test(subset: str) -> pd.DataFrame:
    return _read(_find("test", check_subset(subset)))


def load_rul(subset: str) -> np.ndarray:
    """True RUL after the last observed cycle, one row per test engine in sorted unit order."""
    path = _find("RUL", check_subset(subset))
    return pd.read_csv(path, sep=r"\s+", header=None).iloc[:, 0].to_numpy(dtype=float)