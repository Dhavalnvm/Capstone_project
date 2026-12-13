"""Paths, env and YAML access. The only module that knows where files live."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]          # backend/
load_dotenv(ROOT / ".env")

CONFIGS_DIR = ROOT / "configs"
RAW_DIR = Path(os.getenv("DATA_RAW_DIR", ROOT / "data" / "raw"))
PROCESSED_DIR = ROOT / "data" / "processed"
SYNTH_DIR = ROOT / "data" / "synthetic"
CHROMA_DIR = ROOT / "data" / "chroma"
ARTIFACTS_DIR = Path(os.getenv("ARTIFACTS_DIR", ROOT / "artifacts"))
CORPUS_DIR = ROOT / "src" / "rag" / "corpus"

SUBSETS = ("FD001", "FD002", "FD003", "FD004")


@lru_cache(maxsize=None)
def load_yaml(name: str) -> dict:
    with open(CONFIGS_DIR / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


def data_cfg() -> dict:
    return load_yaml("data.yaml")


def check_subset(subset: str) -> str:
    if subset not in SUBSETS:
        raise ValueError(f"Unknown subset {subset!r}; expected one of {SUBSETS}")
    return subset


def expand_subsets(arg: str) -> list[str]:
    return list(SUBSETS) if arg == "all" else [check_subset(arg)]