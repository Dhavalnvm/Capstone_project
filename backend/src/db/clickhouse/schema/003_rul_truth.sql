CREATE TABLE IF NOT EXISTS {db}.rul_truth (
    subset LowCardinality(String),
    unit_id UInt16,
    true_rul UInt16
) ENGINE = MergeTree
ORDER BY (subset, unit_id);