# SQL

ClickHouse database initialization scripts, time-series table DDLs, and analytical queries for CogniStream.

- `01_init_clickhouse.sql` – Creates `cognistream` database, time-series `developer_events` (`ReplacingMergeTree`, monthly partitioning, `(team_id, developer_id, event_timestamp, event_id)` sort key), and `ingestion_runs`.
- `02_basic_activity_metrics.sql` – Analytical ClickHouse SQL queries for daily event volume, developer summaries (`commit_pushed` counts & IDE hours), hourly interruption density, and mid-review KPI totals.
