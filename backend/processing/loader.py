"""Idempotent ClickHouse loader with in-batch and database-level event deduplication."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import polars as pl

from backend.processing.clickhouse_client import ensure_schema, get_clickhouse_client
from backend.processing.polars_cleaner import DEFAULT_PROCESSED_OUTPUT

TARGET_COLUMNS = (
    "event_id",
    "source",
    "event_type",
    "developer_id",
    "developer_name",
    "team_id",
    "team_name",
    "event_timestamp",
    "project_key",
    "repository",
    "session_id",
    "duration_seconds",
    "is_interruption",
    "metadata_json",
)


@dataclass(frozen=True)
class LoadResult:
    """Audit summary of a deduplicated ClickHouse load operation."""

    run_id: str
    records_read: int
    in_batch_duplicates_removed: int
    already_in_db_skipped: int
    records_loaded: int
    status: str


def deduplicate_events(df: pl.DataFrame) -> tuple[pl.DataFrame, int]:
    """Remove duplicate events by event_id and composite telemetry signature."""
    if df.is_empty():
        return df, 0

    before = df.height
    deduped = (
        df.unique(subset=["event_id"], keep="first", maintain_order=True)
        .unique(
            subset=["developer_id", "source", "event_type", "event_timestamp", "session_id"],
            keep="first",
            maintain_order=True,
        )
        .sort(["event_timestamp", "event_id"])
    )
    removed = before - deduped.height
    return deduped, removed


def fetch_existing_event_ids(client: Any, event_ids: list[str], chunk_size: int = 2000) -> set[str]:
    """Fetch existing event_ids from ClickHouse to ensure repeatable ingestion."""
    existing: set[str] = set()
    if not event_ids:
        return existing

    for start in range(0, len(event_ids), chunk_size):
        chunk = event_ids[start : start + chunk_size]
        res = client.query(
            "SELECT DISTINCT event_id FROM cognistream.developer_events WHERE event_id IN %(ids)s",
            parameters={"ids": tuple(chunk)},
        )
        for row in res.result_rows:
            existing.add(row[0])
    return existing


def load_events_to_clickhouse(
    df: pl.DataFrame,
    client: Any | None = None,
    batch_size: int = 1000,
    ensure_tables: bool = True,
) -> LoadResult:
    """Deduplicate and load cleaned Polars events into ClickHouse without duplicates."""
    run_id = f"run-{uuid.uuid4().hex[:12]}"
    started_at = datetime.now(timezone.utc)
    conn = client or get_clickhouse_client()

    if ensure_tables:
        ensure_schema(conn)

    records_read = df.height
    deduped_df, in_batch_removed = deduplicate_events(df)

    candidate_ids = deduped_df["event_id"].to_list() if not deduped_df.is_empty() else []
    existing_ids = fetch_existing_event_ids(conn, candidate_ids)
    to_insert_df = (
        deduped_df.filter(~pl.col("event_id").is_in(list(existing_ids)))
        if existing_ids
        else deduped_df
    )
    already_in_db = deduped_df.height - to_insert_df.height

    rows = [
        tuple(row[col] for col in TARGET_COLUMNS)
        for row in to_insert_df.select(list(TARGET_COLUMNS)).iter_rows(named=True)
    ]

    for start in range(0, len(rows), batch_size):
        batch = rows[start : start + batch_size]
        conn.insert(
            "cognistream.developer_events",
            batch,
            column_names=list(TARGET_COLUMNS),
        )

    completed_at = datetime.now(timezone.utc)
    status = "success" if len(rows) > 0 else "no_new_records"
    conn.insert(
        "cognistream.ingestion_runs",
        [
            (
                run_id,
                started_at,
                completed_at,
                records_read,
                len(rows),
                in_batch_removed + already_in_db,
                status,
            )
        ],
        column_names=[
            "run_id",
            "started_at",
            "completed_at",
            "records_read",
            "records_loaded",
            "duplicates_skipped",
            "status",
        ],
    )

    return LoadResult(
        run_id=run_id,
        records_read=records_read,
        in_batch_duplicates_removed=in_batch_removed,
        already_in_db_skipped=already_in_db,
        records_loaded=len(rows),
        status=status,
    )


def load_parquet_to_clickhouse(
    parquet_path: Path | str = DEFAULT_PROCESSED_OUTPUT,
    client: Any | None = None,
) -> LoadResult:
    """Load a cleaned Parquet dataset into ClickHouse."""
    df = pl.read_parquet(Path(parquet_path))
    return load_events_to_clickhouse(df, client=client)


if __name__ == "__main__":
    result = load_parquet_to_clickhouse()
    print(result)
