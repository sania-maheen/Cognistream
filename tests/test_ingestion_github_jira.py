"""Tests for Milestone 4: simulated GitHub and Jira activity extractors."""

from datetime import date, datetime

from backend.ingestion.github_extractor import extract_github_events
from backend.ingestion.jira_extractor import extract_jira_events
from backend.ingestion.roster import DEVELOPER_BY_ID


def test_github_extractor_deterministic_and_valid():
    first = extract_github_events(start_date=date(2026, 12, 1), num_workdays=5, seed=42)
    second = extract_github_events(start_date=date(2026, 12, 1), num_workdays=5, seed=42)
    assert first == second
    assert len(first) >= 135  # 9 devs * 5 days * min 3 events

    for event in first:
        assert event["source"] == "github"
        assert event["developer_id"] in DEVELOPER_BY_ID
        assert event["team_id"] == DEVELOPER_BY_ID[event["developer_id"]].team_id
        ts = datetime.fromisoformat(event["timestamp"])
        assert ts.tzinfo is not None
        assert event["metadata"]["ticket_ref"].startswith(event["project_key"])


def test_jira_extractor_deterministic_and_consistent_ids():
    events = extract_jira_events(start_date=date(2026, 12, 1), num_workdays=5, seed=1042)
    assert len(events) >= 90  # 9 devs * 5 days * min 2 events

    seen_ids = set()
    for event in events:
        assert event["source"] == "jira"
        assert event["event_id"] not in seen_ids
        seen_ids.add(event["event_id"])
        dev = DEVELOPER_BY_ID[event["developer_id"]]
        assert event["project_key"] == dev.project_key
        assert event["metadata"]["issue_key"].startswith(dev.project_key)
