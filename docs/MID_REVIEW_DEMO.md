# CogniStream – Mid-Project Review Demo Guide

## 1. Launch the Review Branch

If reviewing from the `review/m1-10-mid-review` branch (or its isolated worktree):

```powershell
git checkout review/m1-10-mid-review
Copy-Item .env.example .env -ErrorAction SilentlyContinue
```

## 2. Start ClickHouse, PostgreSQL & Apache Airflow

```powershell
docker-compose up -d --build
```

## 3. Show Apache Airflow Daily Pipeline (`http://localhost:8080`)

- Sign in with **`admin`** / **`admin`**.
- Open **`cognistream_daily_pipeline_dag`** (`schedule="@daily"`).
- Show enforced task order:
  `[extract_github_events, extract_jira_events, extract_slack_events, extract_vscode_events]` -> `validate_and_merge_raw` -> `clean_with_polars` -> `load_to_clickhouse` -> `verify_clickhouse_counts`.
- Trigger a manual run and confirm green **`success`** state (and verify re-triggering logs `duplicates_skipped` with 0 duplicate rows).

## 4. Query ClickHouse (`cognistream-clickhouse`)

```powershell
docker exec cognistream-clickhouse clickhouse-client --user cognistream_user --password cognistream_pass --query "SELECT source, count() FROM cognistream.developer_events FINAL GROUP BY source ORDER BY source;"
docker exec cognistream-clickhouse clickhouse-client --user cognistream_user --password cognistream_pass --query "SELECT count() AS total_events, countIf(source='github' AND event_type='commit_pushed') AS total_commits, round(sumIf(duration_seconds, source='vscode')/3600.0, 2) AS total_ide_hours FROM cognistream.developer_events FINAL;"
```

## 5. Start FastAPI & React + Tremor.js Dashboard

```powershell
# Terminal 1: FastAPI backend (ClickHouse + mock telemetry APIs)
.\.venv\Scripts\python.exe -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000

# Terminal 2: React + Tremor.js frontend
cd frontend
npm install
npm run dev
```

Open **`http://localhost:5173`** to verify:
- **Total Commits (`commit_pushed`)** and **Hours in IDE (`VS Code`)** Tremor KPI cards backed by live ClickHouse data (`LIVE SOURCE: CLICKHOUSE`).
- Toggle **Preview Mock Data** to verify Tremor.js component rendering with clearly labeled mock sample data (`MOCK SAMPLE DATA`).
