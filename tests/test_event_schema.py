"""Tests for Milestone 6: Unified Pydantic event schema and JSON ingestion pipeline."""

import json
from datetime import date, timezone

import pytest
from pydantic import ValidationError

from backend.ingestion.pipeline import run_ingestion
from backend.ingestion.schema import EventSource, UnifiedDeveloperEvent


def _sample_valid_event() -> dict:
    return {
        "event_id": "gh-1234567890abcdef",
        "source": "github",
        "event_type": "commit_pushed",
        "developer_id": "dev-001",
        "developer_name": "Aarav Nair",
        "team_id": "team-platform",
        "team_name": "Platform Core",
        "timestamp": "2026-12-01T14:30:00+05:30",
        "project_key": "CORE",
        "repository": "cognistream/core-engine",
        "session_id": None,
        "duration_seconds": None,
        "is_interruption": False,
        "metadata": {"files_changed": 3},
    }


def test_schema_normalizes_timestamp_to_utc():
    event = UnifiedDeveloperEvent.model_validate(_sample_valid_event())
    assert event.source == EventSource.GITHUB
    assert event.timestamp.tzinfo == timezone.utc
    assert event.timestamp.hour == 9
    assert event.timestamp.minute == 0


def test_schema_rejects_naive_timestamp_and_invalid_event_type():
    naive = _sample_valid_event()
    naive["timestamp"] = "2026-12-01T09:00:00"
    with pytest.raises(ValidationError):
        UnifiedDeveloperEvent.model_validate(naive)

    bad_type = _sample_valid_event()
    bad_type["event_type"] = "slack_mention"
    with pytest.raises(ValidationError):
        UnifiedDeveloperEvent.model_validate(bad_type)

    bad_dev = _sample_valid_event()
    bad_dev["developer_id"] = "user-99"
    with pytest.raises(ValidationError):
        UnifiedDeveloperEvent.model_validate(bad_dev)


def test_run_ingestion_persists_validated_json(tmp_path):
    output = tmp_path / "events_unified.json"
    summary = run_ingestion(output_path=output, start_date=date(2026, 12, 1), num_workdays=3)
    assert summary.total_events > 300
    assert set(summary.counts_by_source.keys()) == {"github", "jira", "slack", "vscode"}

    loaded = json.loads(output.read_text(encoding="utf-8"))
    assert len(loaded) == summary.total_events
    revalidated = UnifiedDeveloperEvent.model_validate(loaded[0])
    assert revalidated.event_id == loaded[0]["event_id"]
