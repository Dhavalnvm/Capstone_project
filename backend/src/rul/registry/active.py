"""Which trained run is live for each subset. artifacts/<subset>/ACTIVE holds the tag (default: main)."""
from __future__ import annotations

from rul.config import ARTIFACTS_DIR, SUBSETS
from rul.registry.bundle import ModelBundle


def active_tag(subset: str) -> str:
    p = ARTIFACTS_DIR / subset / "ACTIVE"
    return p.read_text(encoding="utf-8").strip() if p.exists() else "main"


def set_active(subset: str, tag: str) -> None:
    if not bundle_path(subset, tag).exists():
        raise FileNotFoundError(f"no trained bundle for {subset}/{tag}")
    (ARTIFACTS_DIR / subset / "ACTIVE").write_text(tag, encoding="utf-8")


def bundle_path(subset: str, tag: str):
    return ARTIFACTS_DIR / subset / tag / "bundle.pt"


def model_version(subset: str, tag: str | None = None) -> str:
    return f"{subset}-{tag or active_tag(subset)}"


def available_subsets() -> list[str]:
    return [s for s in SUBSETS if bundle_path(s, active_tag(s)).exists()]


def load_active_bundle(subset: str) -> ModelBundle:
    return ModelBundle.load(bundle_path(subset, active_tag(subset)))