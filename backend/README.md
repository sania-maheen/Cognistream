# Backend

Modular Python services powering CogniStream:

- `ingestion/` – Simulated event extractors (GitHub, Jira, Slack, VSCode Activity Watch) and unified Pydantic event schemas.
- `processing/` – Polars data cleaning, timestamp normalization, deduplication, and ClickHouse loading utilities.
- `analytics/` – Flow-state session detection, interruption/context-switching analysis, and team-level friction metrics.
- `api/` – FastAPI REST endpoints serving analytics to the frontend dashboard.
