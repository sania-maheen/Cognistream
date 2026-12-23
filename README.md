# CogniStream – Developer Flow-State & Cognitive Load Analytics (Mid-Project Review)

CogniStream measures developer workflow activity across **GitHub**, **Jira**, **Slack**, and **VS Code Activity Watch** using Python, Pydantic, Polars, Apache Airflow, ClickHouse, FastAPI, and React + Tremor.js.

## Mid-Review Architecture (`review/m1-10-mid-review`)

- **Mock Telemetry APIs & Extractors (`backend/ingestion/`)**: Local FastAPI `/mock/{github,jira,slack,vscode}/events` endpoints backed by a shared 9-developer, 3-team roster (`dev-001`–`dev-009`) with consistent UTC timestamps.
- **Airflow Orchestration (`airflow/`)**: Daily `@daily` pipeline (`cognistream_daily_pipeline_dag`) enforcing `[extract_*] -> validate_and_merge_raw -> clean_with_polars -> load_to_clickhouse -> verify_clickhouse_counts`.
- **ClickHouse Time-Series Storage (`sql/`)**: `ReplacingMergeTree(ingested_at)` partitioned by `toYYYYMM(event_timestamp)` and ordered by `(team_id, developer_id, event_timestamp, event_id)`.
- **FastAPI + React/Tremor.js (`backend/api/`, `frontend/`)**: Base KPI cards (`Total Commits` from `commit_pushed` only, `Hours in IDE` from VS Code duration), charts, and mock-data preview toggle.

See [docs/MID_REVIEW_DEMO.md](docs/MID_REVIEW_DEMO.md) for step-by-step startup and demo instructions.
