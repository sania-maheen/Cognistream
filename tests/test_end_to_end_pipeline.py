"""End-to-end integration test for M10: mock APIs -> Polars -> loader -> SQL metrics."""

from datetime import date
from pathlib import Path

from backend.analytics.basic_metrics import (
    compute_daily_source_breakdown,
    compute_developer_activity_summary,
)
from backend.ingestion.pipeline import run_ingestion
from backend.processing.loader import load_events_to_clickhouse
from backend.processing.polars_cleaner import process_raw_json_file
from tests.test_database_loader import InMemoryClickHouseStub


def test_complete_ingestion_to_analytics_pipeline(tmp_path):
    raw_json = tmp_path / "raw_events.json"
    parquet_path = tmp_path / "cleaned.parquet"

    batch_summary = run_ingestion(
        output_path=raw_json,
        start_date=date(2026, 12, 1),
        num_workdays=5,
        seed=42,
    )
    assert batch_summary.total_events > 1000

    cleaned_df = process_raw_json_file(input_path=raw_json, output_path=parquet_path)
    assert cleaned_df.height == batch_summary.total_events

    stub = InMemoryClickHouseStub()
    load_res = load_events_to_clickhouse(cleaned_df, client=stub)
    assert load_res.records_loaded == cleaned_df.height
    assert load_res.in_batch_duplicates_removed == 0
    assert load_res.already_in_db_skipped == 0

    repeat_res = load_events_to_clickhouse(cleaned_df, client=stub)
    assert repeat_res.records_loaded == 0
    assert repeat_res.already_in_db_skipped == cleaned_df.height

    dev_metrics = compute_developer_activity_summary(cleaned_df)
    assert len(dev_metrics) == 9
    assert all(row["ide_sessions"] > 0 and row["total_ide_minutes"] > 0 for row in dev_metrics)

    daily = compute_daily_source_breakdown(cleaned_df)
    assert len(daily) > 20

    sql_text = Path("sql/02_basic_activity_metrics.sql").read_text(encoding="utf-8")
    assert "developer_events FINAL" in sql_text
    assert "commit_pushed" in sql_text
