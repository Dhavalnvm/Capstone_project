CREATE TABLE IF NOT EXISTS {db}.cycles (
    subset LowCardinality(String),
    split Enum8('train' = 1, 'test' = 2),
    unit_id UInt16,
    cycle UInt16,
    op1 Float32, op2 Float32, op3 Float32,
    s1 Float32, s2 Float32, s3 Float32, s4 Float32, s5 Float32, s6 Float32, s7 Float32,
    s8 Float32, s9 Float32, s10 Float32, s11 Float32, s12 Float32, s13 Float32, s14 Float32,
    s15 Float32, s16 Float32, s17 Float32, s18 Float32, s19 Float32, s20 Float32, s21 Float32,
    ingested_at DateTime64(3) DEFAULT now64(3)
) ENGINE = ReplacingMergeTree(ingested_at)
PARTITION BY subset
ORDER BY (subset, split, unit_id, cycle);