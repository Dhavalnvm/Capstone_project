CREATE TABLE IF NOT EXISTS {db}.predictions (
    subset LowCardinality(String),
    unit_id UInt16,
    cycle UInt16,
    model_version LowCardinality(String),
    rul_p10 Float32,
    rul_p50 Float32,
    rul_p90 Float32,
    health_score Float32,
    alert_level Enum8('ok' = 0, 'watch' = 1, 'warning' = 2, 'critical' = 3),
    predicted_at DateTime64(3) DEFAULT now64(3)
) ENGINE = ReplacingMergeTree(predicted_at)
PARTITION BY subset
ORDER BY (subset, unit_id, cycle, model_version);