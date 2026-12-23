"""Tests for Milestone 8: Polars payload cleaning and ClickHouse client utilities."""

from datetime import timezone
from unittest.mock import MagicMock

import polars as pl

from backend.processing.clickhouse_client import ClickHouseSettings, ensure_schema, fetch_dicts, ping_clickhouse
from backend.processing.polars_cleaner import clean_events_dataframe


def test_clean_events_dataframe_handles_missing_and_timezones():
    dirty_records = [
        {
            "event_id": "  gh-001 ",
            "source": " GitHub ",
            "event_type": "COMMIT_PUSHED",
            "developer_id": " dev-001 ",
            "developer_name": None,
            "team_id": " team-platform ",
            "team_name": " Platform Core ",
            "timestamp": "2026-12-01T14:30:00+05:30",
            "project_key": "core",
            "repository": "  ",
            "session_id": "",
            "duration_seconds": None,
            "is_interruption": None,
            "metadata": {"files": 2},
        },
        {
            "event_id": "",
            "source": "github",
            "developer_id": "dev-002",
            "timestamp": "2026-12-01T10:00:00Z",
        },
    ]

    cleaned = clean_events_dataframe(dirty_records)
    assert cleaned.height == 1
    row = cleaned.row(0, named=True)
    assert row["event_id"] == "gh-001"
    assert row["source"] == "github"
    assert row["event_type"] == "commit_pushed"
    assert row["developer_name"] == "Unknown Developer"
    assert row["project_key"] == "CORE"
    assert row["repository"] is None
    assert row["session_id"] is None
    assert row["duration_seconds"] == 0
    assert row["is_interruption"] == 0
    assert str(row["event_timestamp"].tzinfo) == "UTC"
    assert row["event_timestamp"].utcoffset().total_seconds() == 0
    assert row["event_timestamp"].hour == 9


def test_clickhouse_client_helpers_with_mock():
    mock_client = MagicMock()
    mock_client.query.return_value.result_rows = [(1,)]
    assert ping_clickhouse(client=mock_client) is True

    mock_client.query.return_value.column_names = ["developer_id", "cnt"]
    mock_client.query.return_value.result_rows = [("dev-001", 12)]
    rows = fetch_dicts(mock_client, "SELECT developer_id, count() AS cnt FROM developer_events")
    assert rows == [{"developer_id": "dev-001", "cnt": 12}]

    ensure_schema(mock_client, "sql/01_init_clickhouse.sql")
    assert mock_client.command.call_count == 3

    cfg = ClickHouseSettings()
    assert cfg.database == "cognistream"
