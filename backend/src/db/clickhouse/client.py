"""Thin clickhouse-connect wrapper. One shared client behind a lock, since the live sink and API threads share it."""
from __future__ import annotations

import os
import threading
from functools import lru_cache

import clickhouse_connect

import rul.config  # noqa: F401  (loads backend/.env)

_LOCK = threading.Lock()


def db_name() -> str:
    return os.getenv("CLICKHOUSE_DATABASE", "cmapss")


def _connect(database: str):
    return clickhouse_connect.get_client(
        host=os.getenv("CLICKHOUSE_HOST", "localhost"),
        port=int(os.getenv("CLICKHOUSE_PORT", "8123")),
        username=os.getenv("CLICKHOUSE_USER", "default"),
        password=os.getenv("CLICKHOUSE_PASSWORD", ""),
        database=database)


@lru_cache(maxsize=1)
def get_client():
    return _connect(db_name())


def get_admin_client():
    """Connects without the project database, so migrations can create it."""
    return _connect("default")


def sql(text: str) -> str:
    return text.replace("{db}", db_name())


def command(text: str, params: dict | None = None):
    with _LOCK:
        return get_client().command(sql(text), parameters=params)


def query_rows(text: str, params: dict | None = None) -> list[dict]:
    with _LOCK:
        res = get_client().query(sql(text), parameters=params)
    return [dict(zip(res.column_names, row)) for row in res.result_rows]


def query_df(text: str, params: dict | None = None):
    with _LOCK:
        return get_client().query_df(sql(text), parameters=params)


def insert_df(table: str, df) -> None:
    with _LOCK:
        get_client().insert_df(table, df)


def ping() -> bool:
    try:
        with _LOCK:
            get_client().command("SELECT 1")
        return True
    except Exception:                                         # noqa: BLE001
        return False