"""Polars transformation pipeline for cleaning, normalizing, and persisting event payloads."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import polars as pl

DEFAULT_RAW_INPUT = Path("data/raw/events_unified.json")
DEFAULT_PROCESSED_OUTPUT = Path("data/processed/events_cleaned.parquet")


def clean_events_dataframe(records: list[dict[str, Any]]) -> pl.DataFrame:
    """Clean raw event records with Polars, normalize UTC timestamps, and fill missing values."""
    if not records:
        return pl.DataFrame(
            schema={
                "event_id": pl.String,
                "source": pl.String,
                "event_type": pl.String,
                "developer_id": pl.String,
                "developer_name": pl.String,
                "team_id": pl.String,
                "team_name": pl.String,
                "event_timestamp": pl.Datetime("ms", "UTC"),
                "project_key": pl.String,
                "repository": pl.String,
                "session_id": pl.String,
                "duration_seconds": pl.UInt32,
                "is_interruption": pl.UInt8,
                "metadata_json": pl.String,
            }
        )

    normalized_rows: list[dict[str, Any]] = []
    for row in records:
        metadata = row.get("metadata")
        if isinstance(metadata, dict):
            metadata_json = json.dumps(metadata, sort_keys=True)
        elif isinstance(metadata, str) and metadata.strip():
            metadata_json = metadata.strip()
        else:
            metadata_json = "{}"

        normalized_rows.append(
            {
                "event_id": row.get("event_id"),
                "source": row.get("source"),
                "event_type": row.get("event_type"),
                "developer_id": row.get("developer_id"),
                "developer_name": row.get("developer_name"),
                "team_id": row.get("team_id"),
                "team_name": row.get("team_name"),
                "timestamp_raw": row.get("timestamp"),
                "project_key": row.get("project_key"),
                "repository": row.get("repository"),
                "session_id": row.get("session_id"),
                "duration_seconds": row.get("duration_seconds"),
                "is_interruption": row.get("is_interruption"),
                "metadata_json": metadata_json,
            }
        )

    df = pl.DataFrame(normalized_rows)

    df = (
        df.with_columns(
            pl.col("event_id").cast(pl.String).str.strip_chars(),
            pl.col("source").cast(pl.String).str.strip_chars().str.to_lowercase(),
            pl.col("event_type").cast(pl.String).str.strip_chars().str.to_lowercase(),
            pl.col("developer_id").cast(pl.String).str.strip_chars(),
            pl.col("developer_name").cast(pl.String).str.strip_chars().fill_null("Unknown Developer"),
            pl.col("team_id").cast(pl.String).str.strip_chars().fill_null("team-unassigned"),
            pl.col("team_name").cast(pl.String).str.strip_chars().fill_null("Unassigned"),
            pl.col("project_key").cast(pl.String).str.strip_chars().str.to_uppercase().fill_null("GEN"),
            pl.when(pl.col("repository").cast(pl.String).str.strip_chars() == "")
            .then(None)
            .otherwise(pl.col("repository").cast(pl.String).str.strip_chars())
            .alias("repository"),
            pl.when(pl.col("session_id").cast(pl.String).str.strip_chars() == "")
            .then(None)
            .otherwise(pl.col("session_id").cast(pl.String).str.strip_chars())
            .alias("session_id"),
            pl.col("duration_seconds").cast(pl.Int64, strict=False).fill_null(0).clip(lower_bound=0).cast(pl.UInt32),
            pl.col("is_interruption").cast(pl.Boolean, strict=False).fill_null(False).cast(pl.UInt8),
            pl.col("timestamp_raw")
            .cast(pl.String)
            .str.strip_chars()
            .str.to_datetime(format=None, time_unit="ms", time_zone="UTC", strict=False)
            .alias("event_timestamp"),
        )
        .filter(
            pl.col("event_id").is_not_null()
            & (pl.col("event_id") != "")
            & pl.col("developer_id").is_not_null()
            & (pl.col("developer_id") != "")
            & pl.col("source").is_not_null()
            & pl.col("event_timestamp").is_not_null()
        )
        .select(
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
        .sort(["event_timestamp", "event_id"])
    )
    return df


def process_raw_json_file(
    input_path: Path | str = DEFAULT_RAW_INPUT,
    output_path: Path | str = DEFAULT_PROCESSED_OUTPUT,
) -> pl.DataFrame:
    """Read raw unified JSON events, clean with Polars, and write Parquet output."""
    src = Path(input_path)
    dst = Path(output_path)
    dst.parent.mkdir(parents=True, exist_ok=True)

    raw_records = json.loads(src.read_text(encoding="utf-8"))
    cleaned = clean_events_dataframe(raw_records)
    cleaned.write_parquet(dst)
    return cleaned


if __name__ == "__main__":
    result = process_raw_json_file()
    print(f"Cleaned {result.height} events -> {DEFAULT_PROCESSED_OUTPUT}")
