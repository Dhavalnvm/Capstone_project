CREATE TABLE IF NOT EXISTS {db}.alerts (
    alert_id UUID DEFAULT generateUUIDv4(),
    subset LowCardinality(String),
    unit_id UInt16,
    cycle UInt16,
    level Enum8('watch' = 1, 'warning' = 2, 'critical' = 3),
    reason String,
    rul_p10 Float32,
    created_at DateTime64(3) DEFAULT now64(3)
) ENGINE = MergeTree
ORDER BY (created_at, subset, unit_id)
TTL toDateTime(created_at) + INTERVAL 180 DAY;