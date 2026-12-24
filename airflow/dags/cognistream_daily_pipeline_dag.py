"""Daily Airflow DAG orchestrating mock API extraction, Polars cleaning, and ClickHouse loading."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from airflow import DAG
from airflow.operators.python import PythonOperator

from backend.ingestion.mock_client import fetch_source_events
from backend.ingestion.schema import UnifiedDeveloperEvent
from backend.processing.clickhouse_client import fetch_dicts, get_clickhouse_client
from backend.processing.loader import load_parquet_to_clickhouse
from backend.processing.polars_cleaner import process_raw_json_file

DOCKER_DATA_DIR = Path("/opt/airflow/data")


def _resolve_paths(base_dir: Path | None = None) -> tuple[Path, Path, Path]:
    root = base_dir if base_dir is not None else (DOCKER_DATA_DIR if DOCKER_DATA_DIR.exists() else Path("data"))
    return (
        root / "raw" / "staging",
        root / "raw" / "events_unified.json",
        root / "processed" / "events_cleaned.parquet",
    )


def extract_source_task(
    source: str,
    start_date: date = date(2026, 12, 1),
    num_workdays: int = 10,
    base_dir: Path | None = None,
) -> str:
    """Fetch simulated events from the mock API endpoint and stage JSON."""
    staging_dir, _, _ = _resolve_paths(base_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)
    events = fetch_source_events(source, start_date=start_date, num_workdays=num_workdays)
    target = staging_dir / f"{source}.json"
    target.write_text(json.dumps(events, indent=2), encoding="utf-8")
    return str(target)


def validate_and_merge_raw_task(base_dir: Path | None = None) -> dict[str, Any]:
    """Validate staged source JSON files with Pydantic and emit unified raw JSON."""
    staging_dir, raw_json, _ = _resolve_paths(base_dir)
    raw_json.parent.mkdir(parents=True, exist_ok=True)

    combined: list[UnifiedDeveloperEvent] = []
    for source_name in ("github", "jira", "slack", "vscode"):
        staged_file = staging_dir / f"{source_name}.json"
        if not staged_file.exists():
            raise FileNotFoundError(f"Expected staged file missing: {staged_file}")
        records = json.loads(staged_file.read_text(encoding="utf-8"))
        combined.extend(UnifiedDeveloperEvent.model_validate(item) for item in records)

    combined.sort(key=lambda evt: (evt.timestamp, evt.event_id))
    raw_json.write_text(
        json.dumps([evt.model_dump(mode="json") for evt in combined], indent=2),
        encoding="utf-8",
    )
    return {
        "total_events": len(combined),
        "raw_json": str(raw_json),
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def clean_with_polars_task(base_dir: Path | None = None) -> dict[str, Any]:
    """Clean unified raw JSON using Polars and write normalized Parquet."""
    _, raw_json, parquet_path = _resolve_paths(base_dir)
    df = process_raw_json_file(input_path=raw_json, output_path=parquet_path)
    return {"cleaned_rows": df.height, "parquet_path": str(parquet_path)}


def load_clickhouse_task(
    base_dir: Path | None = None,
    client: Any | None = None,
) -> dict[str, Any]:
    """Deduplicate and load cleaned Parquet records into ClickHouse."""
    _, _, parquet_path = _resolve_paths(base_dir)
    result = load_parquet_to_clickhouse(parquet_path=parquet_path, client=client)
    return {
        "run_id": result.run_id,
        "records_read": result.records_read,
        "records_loaded": result.records_loaded,
        "duplicates_skipped": result.in_batch_duplicates_removed + result.already_in_db_skipped,
        "status": result.status,
    }


def verify_clickhouse_task(client: Any | None = None) -> dict[str, Any]:
    """Query ClickHouse FINAL counts after loading."""
    conn = client or get_clickhouse_client()
    rows = fetch_dicts(
        conn,
        "SELECT count() AS total_events, uniqExact(developer_id) AS developers FROM cognistream.developer_events FINAL",
    )
    return rows[0] if rows else {"total_events": 0, "developers": 0}


default_args = {
    "owner": "cognistream",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="cognistream_daily_pipeline_dag",
    description="Daily ordered pipeline: mock API extraction -> Polars cleaning -> ClickHouse load",
    default_args=default_args,
    start_date=datetime(2026, 12, 1, tzinfo=timezone.utc),
    schedule="@daily",
    catchup=False,
    tags=["cognistream", "mid-review", "clickhouse"],
) as dag:
    t_github = PythonOperator(
        task_id="extract_github_events",
        python_callable=extract_source_task,
        op_kwargs={"source": "github"},
    )
    t_jira = PythonOperator(
        task_id="extract_jira_events",
        python_callable=extract_source_task,
        op_kwargs={"source": "jira"},
    )
    t_slack = PythonOperator(
        task_id="extract_slack_events",
        python_callable=extract_source_task,
        op_kwargs={"source": "slack"},
    )
    t_vscode = PythonOperator(
        task_id="extract_vscode_events",
        python_callable=extract_source_task,
        op_kwargs={"source": "vscode"},
    )
    t_merge = PythonOperator(
        task_id="validate_and_merge_raw",
        python_callable=validate_and_merge_raw_task,
    )
    t_clean = PythonOperator(
        task_id="clean_with_polars",
        python_callable=clean_with_polars_task,
    )
    t_load = PythonOperator(
        task_id="load_to_clickhouse",
        python_callable=load_clickhouse_task,
    )
    t_verify = PythonOperator(
        task_id="verify_clickhouse_counts",
        python_callable=verify_clickhouse_task,
    )

    [t_github, t_jira, t_slack, t_vscode] >> t_merge >> t_clean >> t_load >> t_verify
