CREATE DATABASE IF NOT EXISTS cognistream;

CREATE TABLE IF NOT EXISTS cognistream.developer_events
(
    event_id          String,
    source            LowCardinality(String),
    event_type        LowCardinality(String),
    developer_id      LowCardinality(String),
    developer_name    String,
    team_id           LowCardinality(String),
    team_name         String,
    event_timestamp   DateTime64(3, 'UTC'),
    event_date        Date MATERIALIZED toDate(event_timestamp),
    project_key       LowCardinality(String),
    repository        Nullable(String),
    session_id        Nullable(String),
    duration_seconds  UInt32 DEFAULT 0,
    is_interruption   UInt8 DEFAULT 0,
    metadata_json     String DEFAULT '{}',
    ingested_at       DateTime64(3, 'UTC') DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(ingested_at)
PARTITION BY toYYYYMM(event_timestamp)
ORDER BY (team_id, developer_id, event_timestamp, event_id)
SETTINGS index_granularity = 8192;

CREATE TABLE IF NOT EXISTS cognistream.ingestion_runs
(
    run_id            String,
    started_at        DateTime64(3, 'UTC'),
    completed_at      DateTime64(3, 'UTC'),
    records_read      UInt32,
    records_loaded    UInt32,
    duplicates_skipped UInt32,
    status            LowCardinality(String)
)
ENGINE = MergeTree()
ORDER BY (started_at, run_id);
