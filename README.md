# CogniStream – Developer Flow-State & Cognitive Load Analytics

CogniStream is an engineering analytics platform designed to measure **developer workflow friction, uninterrupted coding flow, context switching, and estimated focus loss** rather than relying on traditional vanity productivity metrics such as lines of code or raw commit counts.

By correlating timestamped developer activity across **GitHub**, **Jira**, **Slack**, and **VSCode Activity Watch**, CogniStream helps engineering managers understand where teams lose deep-work capacity and how communication patterns affect engineering flow.

---

## Core Objectives

- **Flow-State Detection**: Identify sustained, uninterrupted coding sessions using configurable inactivity thresholds and cross-tool event classification.
- **Interruption & Context-Switching Analysis**: Quantify Slack interruptions, task switches across Jira/GitHub, and interruption timing relative to active coding windows.
- **Estimated Focus Loss Modeling**: Provide transparent, documented estimates of cognitive recovery overhead and focus loss—explicitly distinguishing heuristic estimates from clinically measured cognitive load.
- **Enterprise Analytics Dashboard**: Deliver an interactive, theme-aware dashboard for engineering managers with team comparisons, timelines, and filterable KPIs.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Data Engineering** | Python 3.12, Polars, Pandas (where required), Apache Airflow, ClickHouse |
| **Backend API** | FastAPI, Pydantic, Python |
| **Frontend** | React, JavaScript, Tremor.js, Tailwind CSS, Recharts |
| **Infrastructure** | Docker, Docker Compose, Git & GitHub |

---

## Planned Project Structure

```text
CogniStream/
├── airflow/        # Apache Airflow Docker configuration and scheduled DAGs
├── backend/        # FastAPI application, Pydantic schemas, ingestion & analytics modules
├── data/           # Simulated raw and processed developer activity datasets
├── frontend/       # React + Tailwind CSS + Tremor.js analytics dashboard
├── sql/            # ClickHouse DDL schemas and analytical SQL queries
├── tests/          # Unit and integration tests for pipelines, analytics, and API
├── .editorconfig   # Consistent formatting rules across editors
├── .gitignore      # Git ignore rules for Python, Node.js, Airflow, ClickHouse, and env files
└── README.md       # Project documentation and setup instructions
```

---

## Development Roadmap (20 Milestones)

### Phase 1: Data Ingestion, Storage & Core Processing (Milestones 1–10)
1. **Project Initialization** – README, `.gitignore`, and initial repository structure.
2. **Modular Directory Structure** – Create `backend/`, `frontend/`, `data/`, `airflow/`, `sql/`, and `tests/`.
3. **Python Environment** – Configure `requirements.txt`, dependencies, and environment setup documentation.
4. **GitHub and Jira Ingestion** – Mock extractors generating realistic timestamped GitHub and Jira events.
5. **Slack and IDE Ingestion** – Mock Slack notification and VSCode Activity Watch session extractors.
6. **Unified Event Schema** – Standardized Pydantic event schema and validated JSON storage.
7. **ClickHouse Setup** – Docker Compose configuration and time-series ClickHouse schema.
8. **Polars Processing** – Payload cleaning, timestamp normalization, missing value handling, and ClickHouse connection utilities.
9. **Database Loading** – Deduplicated, idempotent loading of processed events into ClickHouse.
10. **Initial Analytics and Testing** – Analytical SQL queries and end-to-end ingestion/loading tests.

### Phase 2: Orchestration, Cognitive Analytics & Full-Stack Dashboard (Milestones 11–20)
11. **Airflow Configuration** – Docker Compose setup for Apache Airflow.
12. **Ingestion DAG** – Scheduled Airflow DAGs for extracting developer activity events.
13. **Processing DAG** – Orchestrated cleaning, transformation, and ClickHouse loading tasks.
14. **Flow-State Calculation** – Uninterrupted coding session detection with configurable thresholds.
15. **Interruption Analysis** – Slack interruption detection, context-switching identification, and timing analysis.
16. **Team Analytics** – Team-level metrics, estimated focus loss formulas, and documented methodology assumptions.
17. **FastAPI Backend** – ClickHouse-backed REST API endpoints with validation and error handling.
18. **React and Tremor.js Setup** – Frontend initialization with Tailwind CSS, Tremor.js, and responsive layout.
19. **Dashboard Development** – Interactive views for Overview, Developer Flow State, Context Switching, Interruption Timeline, and Team Performance.
20. **Final Integration** – Full end-to-end verification across ClickHouse, Airflow, FastAPI, and React, plus complete execution docs.

---

## Methodological Note on Cognitive Metrics

CogniStream computes **estimated focus loss** and **flow-state duration** strictly from observable digital activity timestamps and documented heuristic parameters (such as inactivity gap thresholds and post-interruption recovery windows). These metrics are operational workflow-friction indicators and are explicitly distinguished from direct physiological or psychological measurements of cognitive load.

---

## Status

- **Current Milestone**: Commit 1 – Project Initialization
