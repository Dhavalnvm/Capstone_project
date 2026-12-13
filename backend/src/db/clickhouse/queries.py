"""Read paths for the API and the agent tools. Everything is parameterised; no caller-supplied SQL."""
from __future__ import annotations

import pandas as pd

from db.clickhouse.client import insert_df, query_df, query_rows
from rul.data.schema import SENSOR_COLS

ALERT_NAMES = {0: "ok", 1: "watch", 2: "warning", 3: "critical"}


def fleet(subset: str, model_version: str, limit: int = 300) -> list[dict]:
    """Latest prediction per engine, riskiest (lowest p10 RUL) first."""
    rows = query_rows(
        """SELECT unit_id,
                  maxMerge(last_cycle) AS cycle,
                  argMaxMerge(rul_p10) AS rul_p10, argMaxMerge(rul_p50) AS rul_p50,
                  argMaxMerge(rul_p90) AS rul_p90, argMaxMerge(health) AS health_score,
                  argMaxMerge(alert_code) AS alert_code
           FROM {db}.fleet_latest
           WHERE subset = {subset:String} AND model_version = {mv:String}
           GROUP BY unit_id ORDER BY rul_p10 ASC LIMIT {limit:UInt32}""",
        {"subset": subset, "mv": model_version, "limit": limit})
    for r in rows:
        r["alert_level"] = ALERT_NAMES[int(r.pop("alert_code"))]
    return rows


def engine_history(subset: str, unit_id: int, model_version: str) -> list[dict]:
    return query_rows(
        """SELECT cycle, rul_p10, rul_p50, rul_p90, health_score, toString(alert_level) AS alert_level
           FROM {db}.predictions FINAL
           WHERE subset = {subset:String} AND unit_id = {uid:UInt16} AND model_version = {mv:String}
           ORDER BY cycle""",
        {"subset": subset, "uid": unit_id, "mv": model_version})


def engine_sensors(subset: str, unit_id: int, sensors: list[str], split: str = "test") -> pd.DataFrame:
    bad = [s for s in sensors if s not in SENSOR_COLS]
    if bad or split not in ("train", "test"):
        raise ValueError(f"invalid sensors {bad} or split {split!r}")
    cols = ", ".join(sensors)
    return query_df(
        f"""SELECT cycle, {cols} FROM {{db}}.cycles FINAL
            WHERE subset = {{subset:String}} AND split = {{split:String}} AND unit_id = {{uid:UInt16}}
            ORDER BY cycle""",
        {"subset": subset, "split": split, "uid": unit_id})


def engine_ids(subset: str, split: str = "test") -> list[int]:
    rows = query_rows("SELECT DISTINCT unit_id FROM {db}.cycles WHERE subset = {s:String} "
                      "AND split = {sp:String} ORDER BY unit_id", {"s": subset, "sp": split})
    return [int(r["unit_id"]) for r in rows]


def true_rul(subset: str, unit_id: int) -> float | None:
    rows = query_rows("SELECT true_rul FROM {db}.rul_truth WHERE subset = {s:String} AND unit_id = {u:UInt16}",
                      {"s": subset, "u": unit_id})
    return float(rows[0]["true_rul"]) if rows else None


def list_models(subset: str | None = None) -> list[dict]:
    where = "WHERE subset = {s:String}" if subset else ""
    return query_rows(f"SELECT * FROM {{db}}.model_registry FINAL {where} ORDER BY created_at DESC",
                      {"s": subset} if subset else None)


def recent_alerts(limit: int = 50, subset: str | None = None) -> list[dict]:
    where = "WHERE subset = {s:String}" if subset else ""
    return query_rows(
        f"""SELECT subset, unit_id, cycle, toString(level) AS level, reason, rul_p10, created_at
            FROM {{db}}.alerts {where} ORDER BY created_at DESC LIMIT {{limit:UInt32}}""",
        {"s": subset, "limit": limit} if subset else {"limit": limit})


def save_policy_runs(df: pd.DataFrame, subset: str, model_version: str) -> None:
    """df: output of rul.policy.simulator.compare()."""
    out = pd.DataFrame({
        "subset": subset, "model_version": model_version, "policy": df["policy"],
        "param": df["param"].astype("float32"), "cost_ratio": df["cost_ratio"].astype("float32"),
        "n_engines": df["n_engines"].astype("uint16"), "n_failures": df["n_failures"].astype("uint16"),
        "unscheduled_avoided": df["unscheduled_avoided"].astype("int16"),
        "life_recovered_cycles": df["life_recovered_cycles"].astype("float32"),
        "total_cost": df["cost"].astype("float64")})
    insert_df("policy_runs", out)


def counts() -> dict[str, int]:
    tables = ("cycles", "rul_truth", "predictions", "alerts", "model_registry", "policy_runs")
    return {t: int(query_rows(f"SELECT count() AS n FROM {{db}}.{t}")[0]["n"]) for t in tables}


if __name__ == "__main__":
    print(counts())