"""Unified ingestion pipeline validating and storing raw activity events as JSON."""

from __future__ import annotations

import json
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

from backend.ingestion.github_extractor import extract_github_events
from backend.ingestion.jira_extractor import extract_jira_events
from backend.ingestion.schema import IngestionBatchSummary, UnifiedDeveloperEvent
from backend.ingestion.slack_extractor import extract_slack_events
from backend.ingestion.vscode_extractor import extract_vscode_events

DEFAULT_RAW_OUTPUT = Path("data/raw/events_unified.json")


def collect_and_validate_events(
    start_date: date = date(2026, 12, 1),
    num_workdays: int = 10,
    seed: int = 42,
) -> list[UnifiedDeveloperEvent]:
    """Run all 4 source extractors and validate every record via Pydantic."""
    raw_records = (
        extract_github_events(start_date=start_date, num_workdays=num_workdays, seed=seed)
        + extract_jira_events(start_date=start_date, num_workdays=num_workdays, seed=seed + 1000)
        + extract_slack_events(start_date=start_date, num_workdays=num_workdays, seed=seed + 2000)
        + extract_vscode_events(start_date=start_date, num_workdays=num_workdays, seed=seed + 3000)
    )
    validated = [UnifiedDeveloperEvent.model_validate(record) for record in raw_records]
    validated.sort(key=lambda evt: (evt.timestamp, evt.event_id))
    return validated


def run_ingestion(
    output_path: Path | str = DEFAULT_RAW_OUTPUT,
    start_date: date = date(2026, 12, 1),
    num_workdays: int = 10,
    seed: int = 42,
) -> IngestionBatchSummary:
    """Extract, validate, and persist unified developer activity events to JSON."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    events = collect_and_validate_events(
        start_date=start_date, num_workdays=num_workdays, seed=seed
    )
    payload = [event.model_dump(mode="json") for event in events]
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    counts = Counter(event.source.value for event in events)
    return IngestionBatchSummary(
        total_events=len(events),
        counts_by_source=dict(sorted(counts.items())),
        output_path=str(target),
        generated_at_utc=datetime.now(timezone.utc),
    )


if __name__ == "__main__":
    summary = run_ingestion()
    print(summary.model_dump_json(indent=2))
