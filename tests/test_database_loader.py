"""Tests for Milestone 9: event deduplication and idempotent ClickHouse loading."""

from datetime import datetime, timezone

import polars as pl

from backend.processing.loader import deduplicate_events, load_events_to_clickhouse
from backend.processing.polars_cleaner import clean_events_dataframe


class InMemoryClickHouseStub:
    """Lightweight ClickHouse double verifying idempotent deduplicated inserts."""

    def __init__(self):
        self.commands: list[str] = []
        self.events: list[dict] = []
        self.runs: list[dict] = []

    def command(self, sql: str) -> None:
        self.commands.append(sql)

    def query(self, sql: str, parameters: dict | None = None):
        class Result:
            def __init__(self, rows):
                self.result_rows = rows
                self.column_names = ["event_id"]

        if "SELECT DISTINCT event_id" in sql:
            ids = set((parameters or {}).get("ids", ()))
            matched = [(e["event_id"],) for e in self.events if e["event_id"] in ids]
            return Result(matched)
        return Result([])

    def insert(self, table: str, rows: list[tuple], column_names: list[str]) -> None:
        for row in rows:
            record = dict(zip(column_names, row))
            if table.endswith("developer_events"):
                self.events.append(record)
            elif table.endswith("ingestion_runs"):
                self.runs.append(record)


def _sample_df() -> pl.DataFrame:
    base = {
        "source": "github",
        "event_type": "commit_pushed",
        "developer_id": "dev-001",
        "developer_name": "Aarav Nair",
        "team_id": "team-platform",
        "team_name": "Platform Core",
        "project_key": "CORE",
        "repository": "cognistream/core-engine",
        "session_id": None,
        "duration_seconds": 0,
        "is_interruption": False,
        "metadata": {},
    }
    records = [
        {**base, "event_id": "gh-aaa111", "timestamp": "2026-12-01T09:00:00Z"},
        {**base, "event_id": "gh-aaa111", "timestamp": "2026-12-01T09:00:00Z"},
        {**base, "event_id": "gh-bbb222", "timestamp": "2026-12-01T10:00:00Z"},
    ]
    return clean_events_dataframe(records)


def test_deduplicate_events_removes_exact_duplicates():
    df = _sample_df()
    deduped, removed = deduplicate_events(df)
    assert removed == 1
    assert deduped.height == 2


def test_load_events_to_clickhouse_is_idempotent():
    df = _sample_df()
    stub = InMemoryClickHouseStub()

    first = load_events_to_clickhouse(df, client=stub, batch_size=1)
    assert first.records_read == 3
    assert first.in_batch_duplicates_removed == 1
    assert first.already_in_db_skipped == 0
    assert first.records_loaded == 2
    assert first.status == "success"
    assert len(stub.events) == 2

    second = load_events_to_clickhouse(df, client=stub, batch_size=1)
    assert second.records_loaded == 0
    assert second.already_in_db_skipped == 2
    assert second.status == "no_new_records"
    assert len(stub.events) == 2
    assert len(stub.runs) == 2
