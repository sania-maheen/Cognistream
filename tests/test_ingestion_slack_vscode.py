"""Tests for Milestone 5: simulated Slack and VSCode Activity Watch extractors."""

from datetime import date, datetime

from backend.ingestion.roster import DEVELOPER_BY_ID
from backend.ingestion.slack_extractor import extract_slack_events
from backend.ingestion.vscode_extractor import extract_vscode_events


def test_slack_extractor_generates_interruptions():
    events = extract_slack_events(start_date=date(2026, 12, 1), num_workdays=5, seed=2042)
    assert len(events) >= 120
    interruptions = [e for e in events if e["is_interruption"]]
    assert len(interruptions) > len(events) * 0.6

    for event in events:
        assert event["source"] == "slack"
        assert event["developer_id"] in DEVELOPER_BY_ID
        datetime.fromisoformat(event["timestamp"])
        assert "channel" in event["metadata"]


def test_vscode_extractor_builds_consistent_sessions():
    events = extract_vscode_events(start_date=date(2026, 12, 1), num_workdays=5, seed=3042)
    assert len(events) >= 350

    sessions: dict[str, list[dict]] = {}
    for event in events:
        assert event["source"] == "vscode"
        assert event["session_id"] is not None
        assert event["duration_seconds"] > 0
        sessions.setdefault(event["session_id"], []).append(event)

    assert len(sessions) >= 100
    for session_events in sessions.values():
        types = [e["event_type"] for e in session_events]
        assert types[0] == "vscode_focus_start"
