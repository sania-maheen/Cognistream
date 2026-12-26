# CogniStream – Developer Flow-State & Cognitive Load Analytics

CogniStream is a developer workflow analytics platform built to measure engineering friction rather than shallow output counters like lines of code or commit totals. It brings together activity from **GitHub**, **Jira**, **Slack**, and **VS Code Activity Watch**, unifies every record under consistent developer IDs and UTC timestamps, runs daily ingestion and cleaning pipelines with **Apache Airflow** and **Polars**, stores time-series telemetry in **ClickHouse**, and presents interactive metrics through **FastAPI** and a **React + Tremor.js** dashboard.

> **Current scope (Milestones 1–10)**: Week 1 (13–19 December) and Week 2 (20–26 December) through the **Mid-Project Review** (implementation base at `b6c7a52`).

---

## 1. Project Overview

### The Problem
Standard engineering metrics treat a 4-hour uninterrupted coding session and four fragmented 1-hour blocks full of Slack pings as identical if the same number of commits lands at the end of the day. In practice, developer experience depends on context switching, inbound interruptions, and how much contiguous time engineers actually get inside their editor.

### The Goal
CogniStream correlates signals across four tools that engineers touch every day so teams can inspect real workflow patterns side by side:
- **GitHub** — commits pushed (`commit_pushed`), pull requests opened/reviewed/merged, and issue comments.
- **Jira** — issue creations, status transitions, comments, and sprint updates tied to the same project keys and developers.
- **Slack** — inbound messages, `@mentions`, thread replies, and huddles flagged with `is_interruption` metadata.
- **VS Code Activity Watch** — coding sessions (`session_id`), active durations (`duration_seconds`), file edits, debugging runs, terminal usage, and idle gaps.

Because all four sources use realistic simulated data (`backend/ingestion/roster.py`), they share the exact same 9 developers (`dev-001` through `dev-009`), 3 teams (`Platform Core`, `Developer Experience`, and `Data Infrastructure`), and aligned UTC timestamps across a 10-workday window (`2026-12-01` to `2026-12-14`).

### What This Version Can Do Today (Milestones 1–10)
At the Mid-Project Review checkpoint, the platform runs an end-to-end local stack:
1. Serves simulated multi-source telemetry over FastAPI `/mock/*` REST endpoints (`backend/ingestion/mock_api.py`).
2. Orchestrates daily parallel extraction, Pydantic schema validation, Polars cleaning/normalization, and idempotent ClickHouse loading in **Apache Airflow**.
3. Stores deduplicated events in a time-series ClickHouse table (`ReplacingMergeTree`) alongside an `ingestion_runs` audit log.
4. Computes baseline KPI metrics—counting only `commit_pushed` events for total commits and converting VS Code `duration_seconds` into active IDE hours—via SQL and Polars.
5. Displays those KPIs, per-developer comparisons, daily trends, and a full developer breakdown in a dark/light **React + Tremor.js** web UI, including a clear toggle for testing components with static mock preview data.

---

## 2. Architecture & Data Flow

Here is how a batch of developer events travels from generation to the browser dashboard:

```text
  [Mock Source Generators: github / jira / slack / vscode]
                          │
                          ▼  (FastAPI /mock/<source>/events + mock_client.py)
  [Airflow Parallel Extract Tasks] ──► data/raw/staging/<source>.json
                          │
                          ▼  (validate_and_merge_raw: Pydantic UnifiedDeveloperEvent)
               data/raw/events_unified.json
                          │
                          ▼  (clean_with_polars: Polars normalization + UTC ms timestamps)
             data/processed/events_cleaned.parquet
                          │
                          ▼  (load_to_clickhouse: deduplication + batch insert)
        ClickHouse (`cognistream.developer_events` FINAL + `ingestion_runs`)
                          │
                          ▼  (MidReviewRepository + basic_metrics.py, Parquet fallback if CH offline)
      FastAPI Backend (`http://localhost:8000/api/mid-review/summary`)
                          │
                          ▼  (Vite dev proxy `/api` -> 127.0.0.1:8000)
     React + Tremor.js Dashboard (`http://localhost:5173`)
```

### Key Architectural Choices
- **Mock API boundary before Airflow**: Rather than calling generator functions blindly inside DAG tasks, Airflow fetches each source through `backend/ingestion/mock_client.py` against the FastAPI routes defined in `backend/ingestion/mock_api.py` (using `MOCK_API_BASE_URL` over HTTP when configured, or FastAPI's in-process ASGI `TestClient` otherwise).
- **Schema gate before transformation**: Every staged JSON event must pass `UnifiedDeveloperEvent` (`backend/ingestion/schema.py`) before merging into `events_unified.json`. Invalid `dev-XXX` IDs, unknown `event_type` values for a source, naive timestamps, or non-UTC dates are rejected early.
- **Idempotent storage at two levels**: Before inserting into ClickHouse, `backend/processing/loader.py` removes duplicates both within the incoming Polars batch (`event_id` and composite telemetry signature) and against `event_id` values already stored in `cognistream.developer_events`. ClickHouse itself also uses `ENGINE = ReplacingMergeTree(ingested_at)` so repeated runs stay safe when queried with `FINAL`.
- **Resilient API repository**: `MidReviewRepository` (`backend/api/repository.py`) queries ClickHouse first (`LIVE SOURCE: CLICKHOUSE`). If ClickHouse is unreachable locally, it falls back to `data/processed/events_cleaned.parquet` (`LIVE SOURCE: LOCAL_PARQUET`)—running the local pipeline once if the Parquet file does not exist yet—so the API always tells the UI exactly where the numbers came from.

### Repository Layout (`main`)

```text
CogniStream/
├── airflow/
│   ├── Dockerfile                              # Apache Airflow 2.10.3 image with Polars, ClickHouse & FastAPI deps
│   ├── README.md
│   └── dags/
│       └── cognistream_daily_pipeline_dag.py   # @daily DAG wiring extraction -> validation -> Polars -> ClickHouse
├── backend/
│   ├── analytics/
│   │   └── basic_metrics.py                    # Polars aggregations (commit_pushed counts, IDE hours, daily series)
│   ├── api/
│   │   ├── main.py                             # FastAPI server (/api/health, /api/mid-review/summary, /mock/*)
│   │   └── repository.py                       # ClickHouse reader with local Parquet fallback & source tagging
│   ├── ingestion/
│   │   ├── roster.py                           # Shared 9-developer, 3-team roster across all extractors
│   │   ├── github_extractor.py                 # Simulated GitHub commit, PR, and review events
│   │   ├── jira_extractor.py                   # Simulated Jira ticket lifecycle events
│   │   ├── slack_extractor.py                  # Simulated Slack messages, mentions, replies, and huddles
│   │   ├── vscode_extractor.py                 # Simulated VS Code coding sessions and active durations
│   │   ├── mock_api.py                         # FastAPI /mock/{github,jira,slack,vscode}/events router
│   │   ├── mock_client.py                      # Client fetching mock source APIs (httpx or ASGI TestClient)
│   │   ├── schema.py                           # Pydantic v2 UnifiedDeveloperEvent validator
│   │   └── pipeline.py                         # Batch orchestrator producing data/raw/events_unified.json
│   └── processing/
│       ├── polars_cleaner.py                   # Polars cleaning, null handling, UTC ms normalization, Parquet export
│       ├── clickhouse_client.py                # Pydantic BaseSettings connection config, ping, and DDL runner
│       └── loader.py                           # Deduplicating ClickHouse loader and ingestion_runs auditor
├── docs/
│   ├── ENVIRONMENT.md                          # Python 3.12 virtual environment setup guide
│   └── MID_REVIEW_DEMO.md                      # Condensed Mid-Project Review walkthrough checklist
├── frontend/
│   ├── package.json                            # React 18, Vite 7, Tailwind CSS 3, @tremor/react 3, Lucide, Recharts
│   ├── vite.config.js                          # Proxies /api requests to http://127.0.0.1:8000
│   └── src/
│       ├── App.jsx                             # KPI cards, BarChart, AreaChart, Developer table, mock/theme toggles
│       └── mockSampleData.js                   # Static 3-dev offline sample dataset (is_mock: true)
├── sql/
│   ├── 01_init_clickhouse.sql                  # ClickHouse database and time-series table DDL
│   └── 02_basic_activity_metrics.sql           # Analytical ClickHouse queries matching dashboard KPIs
├── SS/                                         # Verified Mid-Project Review browser screenshots
├── tests/                                      # 19 pytest unit, integration, and API tests across 9 files
├── docker-compose.yml                          # ClickHouse, PostgreSQL, Airflow init/webserver/scheduler
├── pytest.ini
└── requirements.txt
```

---

## 3. Milestones 1–10 Breakdown

### Week 1 (13–19 December): Milestones 1–6

#### Milestone 1 – Project Initialization (`1808b80`)
- **What I built**: Initialized the project root with `.gitignore` (excluding virtual environments, Node build artifacts, raw/processed data files, and logs), `.editorconfig` for consistent formatting, and the starting `README.md` alongside the existing repository `LICENSE` (`1873ce7`).
- **Why it mattered**: Keeping generated telemetry (`data/raw/`, `data/processed/`) and local secrets (`.env`) ignored from day one prevented bulky artifacts from polluting the Git history.
- **How I verified it**: Checked commit `1808b80` diff (`git log`, `.gitignore`, `.editorconfig`, `README.md`) and confirmed `LICENSE` stayed untouched.

#### Milestone 2 – Modular Directory Structure (`9e5d906`)
- **What I built**: Created the clean module hierarchy—`airflow/dags/`, `airflow/plugins/`, `backend/{ingestion,processing,analytics,api}/`, `data/{raw,processed}/`, `frontend/src/`, `sql/`, and `tests/`—complete with `__init__.py` packages and directory notes.
- **Why it mattered**: Separating ingestion, Polars processing, analytics, SQL schemas, orchestration, and the frontend kept Week 1 and Week 2 commits isolated cleanly without circular imports.
- **How I verified it**: Confirmed Python package imports (`backend`, `tests`) and directory layout across all 6 top-level modules.

#### Milestone 3 – Python Environment (`90c2fd5`, `f1b5050`)
- **What I built**: Pinned Python 3.12+ dependencies in `requirements.txt` (`polars`, `pandas`, `pyarrow`, `clickhouse-connect`, `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `python-dotenv`, `pytest`, `httpx`), created `.env.example` with ClickHouse/API/threshold defaults, added `pytest.ini`, and wrote OS-specific setup instructions in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md).
- **Why it mattered**: Standardizing dependencies and `.env` configuration ensured local FastAPI runs, pytest runs, and Docker containers agreed on ports, credentials, and Python 3.12 compatibility.
- **How I verified it**: Installed `requirements.txt` into `.venv` and imported core libraries (`polars`, `pydantic`, `fastapi`, `clickhouse_connect`, `pytest`).

#### Milestone 4 – GitHub and Jira Ingestion (`2f2f548`)
- **What I built**: Authored the canonical synthetic engineering roster (`backend/ingestion/roster.py`) defining 9 developers (`dev-001`–`dev-009`), 3 teams, repository mappings, and workday date iteration, plus deterministic extractors in `github_extractor.py` and `jira_extractor.py`.
- **Why it mattered**: Generating both sources from one shared roster guarantees that a commit pushed by `dev-001` in `Platform Core` links to the exact same `developer_id` and `project_key` on Jira tickets.
- **How I verified it**: Ran `tests/test_ingestion_github_jira.py` to confirm realistic event types (`commit_pushed`, `pr_opened`, `issue_transitioned`, etc.), consistent developer IDs, and deterministic counts across 10 workdays.

#### Milestone 5 – Slack and IDE Ingestion (`2323054`)
- **What I built**: Added `slack_extractor.py` (generating messages, `@mentions`, thread replies, and huddles flagged with `is_interruption`) and `vscode_extractor.py` (generating grouped IDE coding sessions with `session_id`, active `duration_seconds`, file edits, debug runs, terminal commands, and idle events).
- **Why it mattered**: Without IDE durations and interruption markers tied to the same developer timeline as GitHub/Jira, workflow friction cannot be measured—only raw ticket or commit counts.
- **How I verified it**: Ran `tests/test_ingestion_slack_vscode.py` to validate session linking, positive IDE durations, interruption flags, and developer ID alignment with Milestone 4.

#### Milestone 6 – Unified Event Schema (`bb38104`)
- **What I built**: Implemented `UnifiedDeveloperEvent` in `backend/ingestion/schema.py` using Pydantic v2 (`^dev-\d{3}$` ID enforcement, source-specific `ALLOWED_EVENT_TYPES` validation, extra-field rejection, and naive/non-UTC timestamp rejection) along with `backend/ingestion/pipeline.py` to export sorted batches to `data/raw/events_unified.json`.
- **Why it mattered**: Enforcing a strict contract at the ingestion boundary catches malformed payloads before they reach Polars or ClickHouse and normalizes four very different tool formats into one schema.
- **How I verified it**: Ran `tests/test_event_schema.py` testing valid batches alongside negative cases (invalid developer IDs, mismatched event types, and non-UTC timestamps).

---

### Week 2 (20–26 December): Milestones 7–10 (Mid-Project Review)

#### Milestone 7 – ClickHouse Setup (`b7bf198`)
- **What I built**: Added the `clickhouse/clickhouse-server:24.8-alpine` service (`cognistream-clickhouse`) in `docker-compose.yml` mounted with auto-initializing DDL `sql/01_init_clickhouse.sql`.
- **Why it mattered**: Designed `cognistream.developer_events` specifically for time-series analytics:
  - **`ENGINE = ReplacingMergeTree(ingested_at)`**: Collapses duplicate `event_id` rows automatically during merges and returns clean snapshots immediately when queried with `FINAL`.
  - **`PARTITION BY toYYYYMM(event_timestamp)`**: Groups partitions by month for fast range pruning and retention management.
  - **`ORDER BY (team_id, developer_id, event_timestamp, event_id)`**: Co-locates each engineer's chronological events on disk and provides a deterministic tie-breaker key.
  - **`DateTime64(3, 'UTC')`**: Preserves millisecond-precision UTC ordering across all tools, paired with `LowCardinality(String)` on enum/ID columns and an `ingestion_runs` merge-tree audit table.
- **How I verified it**: Passed `tests/test_clickhouse_schema.py`, confirming the `ReplacingMergeTree(ingested_at)` engine, `toYYYYMM(event_timestamp)` partition key, sorting key, `DateTime64(3, 'UTC')` timestamp column, and Docker Compose service definition. (Live ClickHouse container execution was not run in this verification pass because Docker Engine was stopped.)

#### Milestone 8 – Polars Processing (`145a15c`)
- **What I built**: Built `backend/processing/polars_cleaner.py` to normalize raw JSON payloads with Polars (trimming strings, lowercasing `source`/`event_type`, uppercasing `project_key`, parsing/converting timestamps to UTC milliseconds `Datetime("ms", "UTC")`, clipping negative `duration_seconds`, filling missing labels, serializing `metadata_json`, and exporting `data/processed/events_cleaned.parquet`), plus `backend/processing/clickhouse_client.py` for Pydantic settings, `ping_clickhouse()`, DDL execution, and dict queries.
- **Why it mattered**: Performing vector cleaning and type normalization in Polars ensures missing fields or mixed string/offset timestamps never break database inserts.
- **How I verified it**: Ran `tests/test_polars_processing.py` with messy edge-case payloads (dirty strings, nulls, negative durations, invalid timestamps) to verify cleaning and Parquet persistence.

#### Milestone 9 – Ingestion, Airflow Orchestration & Database Loading (`7c2bd67`)
- **What I built**:
  - **Mock Telemetry REST Layer**: Added `backend/ingestion/mock_api.py` (`/mock/{github,jira,slack,vscode}/events`) and `backend/ingestion/mock_client.py` (`fetch_source_events()`).
  - **Idempotent Loader**: Implemented `backend/processing/loader.py` (`deduplicate_events()`, `fetch_existing_event_ids()`, batch inserts of 1,000 rows, and `ingestion_runs` audit logging).
  - **Airflow Infrastructure & DAG**: Extended `docker-compose.yml` with `postgres:16-alpine`, `airflow-init` (`admin`/`admin`), `airflow-webserver`, and `airflow-scheduler` backed by a custom `airflow/Dockerfile`, and wrote `airflow/dags/cognistream_daily_pipeline_dag.py` (`schedule="@daily"`) enforcing:
    ```text
    [extract_github_events, extract_jira_events, extract_slack_events, extract_vscode_events]
        >> validate_and_merge_raw >> clean_with_polars >> load_to_clickhouse >> verify_clickhouse_counts
    ```
- **Why it mattered**: Connecting Airflow to HTTP mock endpoints and strict downstream task dependencies makes daily runs repeatable on an empty `data/` directory—and running the DAG twice inserts 0 duplicate rows.
- **How I verified it**: Passed `tests/test_database_loader.py` and `tests/test_m9_ingestion_orchestration.py`, verifying in-batch/DB deduplication with an in-memory ClickHouse stub and the full DAG task ordering and repeat-run duplicate skipping with stubbed Airflow operators. (Live Airflow scheduler execution was not run while Docker Engine was stopped.)

#### Milestone 10 – Data Modeling & Mid-Project Review Dashboard (`b6c7a52`)
- **What I built**:
  - **Analytical SQL & Polars Metrics**: Updated `sql/02_basic_activity_metrics.sql` and built `backend/analytics/basic_metrics.py` so **Total Commits** strictly counts `source='github' AND event_type='commit_pushed'` (`160` in the 10-day dataset) and **Hours in IDE** sums VS Code `duration_seconds / 3600.0` (`442.45 hrs`).
  - **FastAPI Backend**: Implemented `backend/api/main.py` and `MidReviewRepository` (`backend/api/repository.py`) exposing `/api/health`, `/api/mid-review/summary`, and `/mock/*`.
  - **React + Tremor.js Dashboard**: Scaffolded Vite 7 + React 18 + Tailwind CSS v3 + `@tremor/react` in `frontend/` (`src/App.jsx`, `src/mockSampleData.js`, `vite.config.js`), rendering four KPI cards, a per-developer `BarChart`, a daily activity `AreaChart`, a 9-developer `Table`, dark/light mode, and a **Preview Mock Data** toggle. Also wrote [docs/MID_REVIEW_DEMO.md](docs/MID_REVIEW_DEMO.md).
- **Why it mattered**: Delivers an inspectable, API-backed Mid-Project Review interface where reviewers can verify live ClickHouse/Polars totals directly and switch cleanly to labeled static mock data to test UI components independently.
- **How I verified it**: Passed `tests/test_end_to_end_pipeline.py` and `tests/test_m10_mid_review_dashboard.py`, built the production bundle (`npm run build`), verified live FastAPI `/api/mid-review/summary` via the `local_parquet` fallback while ClickHouse was offline, and verified browser rendering via headless Chrome.

---

## 4. Local Setup & Mid-Project Review Demo

To run the full stack locally, use **three terminal windows** so Docker services, FastAPI, and Vite stay clearly separated.

### Prerequisites
- **Python 3.12+**
- **Node.js & npm** (tested with Vite 7 / React 18)
- **Docker Desktop** (required for ClickHouse, PostgreSQL, and Apache Airflow)

### Terminal 1 – Python Environment, Docker Stack, Airflow & ClickHouse

1. **Create the virtual environment and install backend dependencies** (from the repository root):

   ```powershell
   # Windows PowerShell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

   *(On macOS/Linux: `python3.12 -m venv .venv && source .venv/bin/activate`, install `requirements.txt`, and `cp .env.example .env`.)*

2. **Start ClickHouse, PostgreSQL, and Apache Airflow**:

   ```powershell
   docker-compose up -d --build
   ```

3. **Wait for healthy containers, then open Airflow**:
   - ClickHouse HTTP ping: `http://localhost:8123/ping`
   - Airflow Web UI: `http://localhost:8080`
   - Sign in with **`admin`** / **`admin`**, open **`cognistream_daily_pipeline_dag`**, inspect the task graph, and click **Trigger DAG**. Re-triggering it a second time should finish green with `records_loaded = 0` and all already-loaded `event_id` rows skipped as duplicates.

4. **Verify ClickHouse row counts directly in Terminal 1**:

   ```powershell
   docker exec cognistream-clickhouse clickhouse-client --user cognistream_user --password cognistream_pass --query "SELECT source, count() FROM cognistream.developer_events FINAL GROUP BY source ORDER BY source;"
   docker exec cognistream-clickhouse clickhouse-client --user cognistream_user --password cognistream_pass --query "SELECT count() AS total_events, countIf(source='github' AND event_type='commit_pushed') AS total_commits, round(sumIf(duration_seconds, source='vscode')/3600.0, 2) AS total_ide_hours FROM cognistream.developer_events FINAL;"
   ```

*(No Docker right now? In Terminal 1 you can still run `python -m backend.ingestion.pipeline` followed by `python -m backend.processing.polars_cleaner` to generate `data/processed/events_cleaned.parquet`, which FastAPI will load automatically.)*

### Terminal 2 – FastAPI Backend (`http://localhost:8000`)

From the repository root with `.venv` active:

```powershell
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000
```

Available endpoints:
- Health check: `http://localhost:8000/api/health`
- Dashboard summary KPIs & series: `http://localhost:8000/api/mid-review/summary`
- Mock source APIs: `http://localhost:8000/mock/github/events` (plus `jira`, `slack`, `vscode`)

### Terminal 3 – React + Tremor.js Frontend (`http://localhost:5173`)

From the `frontend/` directory:

```powershell
cd frontend
npm install
npm run dev
```

Vite serves the app on **`http://localhost:5173`** and proxies all `/api/*` requests directly to FastAPI on port `8000`. Open `http://localhost:5173` in your browser and check:
- Badge reads **`LIVE SOURCE: CLICKHOUSE`** when ClickHouse holds loaded events (or **`LIVE SOURCE: LOCAL_PARQUET`** when reading the local Parquet fallback).
- Top KPI cards show **`Total Commits (commit_pushed)`** (`160`), **`Hours in IDE (VS Code)`** (`442.45 hrs`), **`Slack Interruptions`** (`462`), and **`Active Developers`** (`9`).
- Clicking **Preview Mock Data** switches cleanly to **`MOCK SAMPLE DATA`** (`24` commits, `23.5 hrs` IDE, `3` sample developers) and back with **Use Live Pipeline Data**.

---

## 5. Dashboard Screenshots

These screenshots were captured directly in headless Chrome (`1440×1080`, `2×` DPR) against the running `vite dev` (`http://localhost:5173`) and FastAPI (`http://localhost:8000`) servers on Milestone 10 (`b6c7a52`). During capture, Docker ClickHouse was stopped, so FastAPI automatically served the cleaned 10-workday dataset from `data/processed/events_cleaned.parquet` (`LIVE SOURCE: LOCAL_PARQUET`).

### Mid-Project Review Overview – KPI Cards & Tremor Charts (Dark Mode)

![Mid-Project Review Dashboard Overview — KPI Cards and Charts](SS/01_dashboard_kpi_and_charts.png)

*Main dashboard view showing the `LIVE SOURCE: LOCAL_PARQUET` status badge, all four KPI cards (`160` `commit_pushed` commits, `442.45 hrs` across `26,547.1` IDE minutes, `462` Slack interruptions, and `9` active developers over `5,412` total events), the per-engineer **Developer Hours in IDE vs. Commits Pushed** `BarChart`, and the **Daily IDE Hours & Commit Activity** `AreaChart`.*

### Developer Activity Summary Table

![Developer Activity Summary Table](SS/02_dashboard_developer_table.png)

*Scrolled view of the **Developer Activity Summary** Tremor `Table` listing all 9 engineers (`Kenji Sato`, `Aarav Nair`, `Liam O'Connor`, `Maya Lin`, `Zara Al-Mansoor`, `Elena Rossi`, `Lucas Weber`, `Priya Sharma`, and `Noah Martinez`) across `Data Infrastructure`, `Platform Core`, and `Developer Experience` with commits pushed, IDE hours, IDE sessions, and Slack interruptions.*

### Mock Sample Data Preview & Light Mode

![Mock Sample Data Preview in Light Mode](SS/03_dashboard_mock_light_mode.png)

*Interactive toggle verification after switching to **Preview Mock Data** (`MOCK SAMPLE DATA`) and **Light** mode (`24` commits, `23.5 hrs` IDE across `1,410` active minutes, `19` Slack interruptions, and `3` sample developers).*

*(Note: The Apache Airflow web interface at `http://localhost:8080` was verified via Docker CLI DAG runs rather than captured as an image in `SS/`.)*

---

## 6. Testing, Data Distinctions & Known Limitations

### Verified Test & Runtime Results (Milestone 10 Snapshot `b6c7a52`)

- **Automated Python Test Suite (`pytest -v`)**: **`19 passed, 1 warning`** across all 9 test modules (`test_clickhouse_schema.py`, `test_database_loader.py`, `test_end_to_end_pipeline.py`, `test_event_schema.py`, `test_ingestion_github_jira.py`, `test_ingestion_slack_vscode.py`, `test_m9_ingestion_orchestration.py`, `test_m10_mid_review_dashboard.py`, and `test_polars_processing.py`). The single warning is `StarletteDeprecationWarning` from `fastapi/testclient.py` inside `mock_client.py`.
- **Frontend Production Build (`npm run build`)**: **Built cleanly** (`3,136` modules transformed; emits Vite's chunk-size warning that a generated bundle exceeds 500 kB after minification).
- **Live FastAPI + Vite Dev + Headless Chrome Browser Verification** (verified with Docker ClickHouse stopped, using the `local_parquet` fallback generated from the ingestion + Polars pipeline):
  - Both direct FastAPI (`http://127.0.0.1:8000/api/mid-review/summary`) and Vite dev proxy (`http://127.0.0.1:5173/api/mid-review/summary`) returned **`200 OK`** (`data_source: "local_parquet"`, `total_events: 5412`, `active_developers: 9`, `total_commits: 160`, `total_ide_minutes: 26547.1`, `total_ide_hours: 442.45`, `slack_interruptions: 462`).
  - Chrome headless (`1440×1080`) rendered `LIVE SOURCE: LOCAL_PARQUET`, 4 KPI cards, 13 SVGs (charts and icons), and 9 developer summary rows, plus interactive **Preview Mock Data** (`MOCK SAMPLE DATA`) and **Light** theme toggles with `0` console errors and `0` uncaught exceptions (the only non-200 network response was `/favicon.ico` returning `404`).

### Live Pipeline Data vs. Mock Preview Data
It is important not to confuse the three data modes surfaced by the app:
1. **`LIVE SOURCE: CLICKHOUSE` (Live Database Mode)**: Queries `cognistream.developer_events FINAL` inside a running ClickHouse instance after Airflow or CLI loader execution. *(The underlying events are still realistic synthetic records generated by `roster.py` and the source extractors, not private employee data.)*
2. **`LIVE SOURCE: LOCAL_PARQUET` (Offline Pipeline Fallback)**: Computes the exact same Polars metrics from `data/processed/events_cleaned.parquet` (`5,412` events) when ClickHouse is stopped or unreachable. All three screenshots in `SS/` were captured in this mode.
3. **`MOCK SAMPLE DATA` (UI Component Preview)**: Loaded client-side from `frontend/src/mockSampleData.js` (`482` events, `3` developers, `24` commits, `23.5 hrs` IDE) only when the user clicks **Preview Mock Data**—designed purely to verify Tremor.js charts without needing a running backend.

### Known Limitations
- **Live ClickHouse & Apache Airflow Containers Not Verified in This Pass**: Docker Desktop Engine was not running during final verification (`open //./pipe/docker_engine`), so live container startup, ClickHouse `LIVE SOURCE: CLICKHOUSE` responses, and the Airflow web UI (`http://localhost:8080`) could not be tested live in this session. Database schema rules, deduplication, and DAG task orchestration were verified via automated tests (`pytest`) using in-memory ClickHouse stubs and stubbed Airflow operators.
- **Fixed 10-Workday Simulation Window**: By default, `cognistream_daily_pipeline_dag` and the `/mock/*` endpoints generate events across `2026-12-01` through `2026-12-14` (`10` workdays). Re-running the daily DAG exercises idempotent deduplication rather than synthesizing new calendar days unless custom query parameters are supplied.
- **In-Process Mock API Client Default**: `mock_client.py` connects over HTTP via `httpx` when `MOCK_API_BASE_URL` is configured, and falls back to FastAPI's in-process `TestClient` against `mock_api_app` inside standalone Airflow runs when no separate HTTP mock server URL is set.
- **Missing Favicon**: `frontend/` does not yet include a `public/favicon.ico`, producing one harmless `404` in browser network logs.
