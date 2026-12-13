CREATE TABLE IF NOT EXISTS {db}.policy_runs (
    run_id UUID DEFAULT generateUUIDv4(),
    subset LowCardinality(String),
    model_version String,
    policy LowCardinality(String),
    param Float32,
    cost_ratio Float32,
    n_engines UInt16,
    n_failures UInt16,
    unscheduled_avoided Int16,
    life_recovered_cycles Float32,
    total_cost Float64,
    created_at DateTime DEFAULT now()
) ENGINE = MergeTree
ORDER BY (created_at, policy);