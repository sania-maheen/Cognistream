# SQL

ClickHouse database initialization scripts, time-series table DDLs, and analytical queries for developer flow-state, interruption, and team performance metrics.

- `01_init_clickhouse.sql` – Creates the `cognistream` database, time-series `developer_events` (`ReplacingMergeTree`, monthly partitioning, `(team_id, developer_id, event_timestamp, event_id)` sort key), and `ingestion_runs` audit log.
