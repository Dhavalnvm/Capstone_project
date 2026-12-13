"""Integration tests. They skip themselves when ClickHouse is not reachable or not loaded."""
import pytest

try:
    from db.clickhouse.client import ping
    _UP = bool(ping())
except Exception:                                         # noqa: BLE001
    _UP = False

pytestmark = pytest.mark.skipif(not _UP, reason="ClickHouse not reachable")

if _UP:
    from db.clickhouse import queries


def test_counts_has_loaded_tables():
    c = queries.counts()
    assert c["cycles"] > 0 and c["rul_truth"] > 0


def test_engine_ids_and_truth():
    ids = queries.engine_ids("FD001")
    assert len(ids) == 100
    assert queries.true_rul("FD001", ids[0]) is not None


def test_sensor_names_are_whitelisted():
    with pytest.raises(ValueError):
        queries.engine_sensors("FD001", 1, ["s1; DROP TABLE cycles"], "test")


def test_fleet_returns_list():
    assert isinstance(queries.fleet("FD001", "FD001-main", 5), list)
