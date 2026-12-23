"""ClickHouse and local Parquet event repository for mid-review backend endpoints."""

from __future__ import annotations

from pathlib import Path

import polars as pl

from backend.ingestion.pipeline import run_ingestion
from backend.processing.clickhouse_client import (
    ClickHouseSettings,
    fetch_dicts,
    get_clickhouse_client,
    ping_clickhouse,
)
from backend.processing.polars_cleaner import DEFAULT_PROCESSED_OUTPUT, process_raw_json_file


class MidReviewRepository:
    """Loads cleaned developer events from ClickHouse with local Parquet fallback."""

    def __init__(
        self,
        parquet_path: Path | str = DEFAULT_PROCESSED_OUTPUT,
        settings: ClickHouseSettings | None = None,
    ) -> None:
        self.parquet_path = Path(parquet_path)
        self.settings = settings or ClickHouseSettings()

    def _load_from_clickhouse(self) -> pl.DataFrame:
        client = get_clickhouse_client(self.settings)
        rows = fetch_dicts(
            client,
            """
            SELECT
                event_id,
                source,
                event_type,
                developer_id,
                developer_name,
                team_id,
                team_name,
                event_timestamp,
                project_key,
                repository,
                session_id,
                duration_seconds,
                is_interruption,
                metadata_json
            FROM cognistream.developer_events FINAL
            ORDER BY event_timestamp, event_id
            """,
        )
        if not rows:
            return pl.DataFrame()
        df = pl.DataFrame(rows)
        ts_dtype = df["event_timestamp"].dtype
        if getattr(ts_dtype, "time_zone", None) is None:
            df = df.with_columns(pl.col("event_timestamp").dt.replace_time_zone("UTC"))
        else:
            df = df.with_columns(pl.col("event_timestamp").dt.convert_time_zone("UTC"))
        return df.with_columns(pl.col("event_timestamp").dt.cast_time_unit("ms"))

    def load_events(self) -> tuple[pl.DataFrame, str]:
        if ping_clickhouse(settings=self.settings):
            try:
                df = self._load_from_clickhouse()
                if not df.is_empty():
                    return df, "clickhouse"
            except Exception:
                pass

        if not self.parquet_path.exists():
            run_ingestion()
            return process_raw_json_file(output_path=self.parquet_path), "local_parquet"

        return pl.read_parquet(self.parquet_path), "local_parquet"
