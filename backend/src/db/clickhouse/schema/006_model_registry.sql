CREATE TABLE IF NOT EXISTS {db}.model_registry (
    model_version String,
    model_type LowCardinality(String),
    subset LowCardinality(String),
    rul_cap UInt16,
    window_len UInt16,
    rmse Float32,
    nasa_score Float32,
    coverage_80 Float32,
    mlflow_run_id String,
    is_active UInt8,
    created_at DateTime DEFAULT now()
) ENGINE = ReplacingMergeTree(created_at)
ORDER BY (model_version, subset, model_type);