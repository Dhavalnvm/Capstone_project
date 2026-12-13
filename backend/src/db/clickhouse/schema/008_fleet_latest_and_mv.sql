CREATE TABLE IF NOT EXISTS {db}.fleet_latest (
    subset LowCardinality(String),
    unit_id UInt16,
    model_version LowCardinality(String),
    last_cycle AggregateFunction(max, UInt16),
    rul_p10 AggregateFunction(argMax, Float32, UInt16),
    rul_p50 AggregateFunction(argMax, Float32, UInt16),
    rul_p90 AggregateFunction(argMax, Float32, UInt16),
    health AggregateFunction(argMax, Float32, UInt16),
    alert_code AggregateFunction(argMax, Int8, UInt16)
) ENGINE = AggregatingMergeTree
ORDER BY (subset, unit_id, model_version);

CREATE MATERIALIZED VIEW IF NOT EXISTS {db}.fleet_latest_mv TO {db}.fleet_latest AS
SELECT
    subset, unit_id, model_version,
    maxState(cycle) AS last_cycle,
    argMaxState(rul_p10, cycle) AS rul_p10,
    argMaxState(rul_p50, cycle) AS rul_p50,
    argMaxState(rul_p90, cycle) AS rul_p90,
    argMaxState(health_score, cycle) AS health,
    argMaxState(toInt8(alert_level), cycle) AS alert_code
FROM {db}.predictions
GROUP BY subset, unit_id, model_version;