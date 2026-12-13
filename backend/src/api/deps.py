from __future__ import annotations

import asyncio
import os
from functools import lru_cache

from fastapi import HTTPException, Request, Security
from fastapi.security import APIKeyHeader, APIKeyQuery

from rul.config import SUBSETS
from rul.policy.simulator import build_policy_data
from rul.registry.active import active_tag, available_subsets, load_active_bundle

_header = APIKeyHeader(name="X-API-Key", auto_error=False)
_query = APIKeyQuery(name="api_key", auto_error=False)      # EventSource cannot send headers


def check_key(h: str | None = Security(_header), q: str | None = Security(_query)) -> None:
    """Stub: if API_KEY is set in the environment, require it. Unset means open (demo mode)."""
    key = os.getenv("API_KEY")
    if key and key not in (h, q):
        raise HTTPException(401, "invalid or missing API key")


def get_bus(request: Request):
    return request.app.state.bus


def get_replay(request: Request):
    return request.app.state.replay


def default_subset(app) -> str:
    if app.state.replay.subset:
        return app.state.replay.subset
    avail = available_subsets()
    return avail[0] if avail else "FD001"


def resolve_subset(request: Request, subset: str | None) -> str:
    s = subset or default_subset(request.app)
    if s not in SUBSETS:
        raise HTTPException(422, f"unknown subset {s!r}; expected one of {SUBSETS}")
    return s


async def db_call(fn, *args):
    """Run a blocking database call off the event loop and turn failures into a 503."""
    try:
        return await asyncio.to_thread(fn, *args)
    except HTTPException:
        raise
    except FileNotFoundError as exc:
        raise HTTPException(404, f"missing model or data file: {exc}") from exc
    except Exception as exc:                                  # noqa: BLE001
        raise HTTPException(503, f"{type(exc).__name__}: {exc}") from exc


@lru_cache(maxsize=4)
def cached_bundle(subset: str, tag: str):
    return load_active_bundle(subset)


@lru_cache(maxsize=4)
def _policy_data(subset: str, tag: str):
    return build_policy_data(cached_bundle(subset, tag))


def policy_data(subset: str):
    return _policy_data(subset, active_tag(subset))


def bundle(subset: str):
    return cached_bundle(subset, active_tag(subset))