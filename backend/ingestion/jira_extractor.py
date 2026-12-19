"""Simulated Jira activity extractor generating timestamped issue workflow events."""

from __future__ import annotations

import hashlib
import random
from datetime import date, timedelta
from typing import Any

from backend.ingestion.roster import DEVELOPERS, iter_workdays, utc_timestamp

JIRA_TRANSITIONS = (
    ("To Do", "In Progress"),
    ("In Progress", "In Review"),
    ("In Review", "Done"),
    ("In Review", "In Progress"),
)


def _deterministic_id(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16]


def extract_jira_events(
    start_date: date = date(2026, 12, 1),
    num_workdays: int = 10,
    seed: int = 1042,
) -> list[dict[str, Any]]:
    """Generate realistic simulated Jira ticket transitions, comments, and sprint updates."""
    rng = random.Random(seed)
    workdays = iter_workdays(start_date, num_workdays)
    events: list[dict[str, Any]] = []

    for day in workdays:
        for dev in DEVELOPERS:
            event_count = rng.randint(2, 4)
            for idx in range(event_count):
                offset_minutes = rng.randint(10, 455)
                ts = utc_timestamp(day, dev.workday_start_hour_utc, 0) + timedelta(
                    minutes=offset_minutes, seconds=rng.randint(0, 59)
                )
                event_type = rng.choices(
                    ("issue_transitioned", "issue_commented", "issue_created", "sprint_updated"),
                    weights=(0.48, 0.30, 0.14, 0.08),
                    k=1,
                )[0]
                issue_key = f"{dev.project_key}-{rng.randint(101, 189)}"
                from_status, to_status = rng.choice(JIRA_TRANSITIONS)
                raw_key = f"jira:{dev.developer_id}:{day.isoformat()}:{idx}:{event_type}:{ts.isoformat()}"

                events.append(
                    {
                        "event_id": f"jr-{_deterministic_id(raw_key)}",
                        "source": "jira",
                        "event_type": event_type,
                        "developer_id": dev.developer_id,
                        "developer_name": dev.developer_name,
                        "team_id": dev.team_id,
                        "team_name": dev.team_name,
                        "timestamp": ts.isoformat(),
                        "project_key": dev.project_key,
                        "repository": dev.primary_repo,
                        "session_id": None,
                        "duration_seconds": None,
                        "is_interruption": event_type == "issue_commented",
                        "metadata": {
                            "issue_key": issue_key,
                            "priority": rng.choice(("High", "Medium", "Low")),
                            "from_status": from_status if event_type == "issue_transitioned" else None,
                            "to_status": to_status if event_type == "issue_transitioned" else None,
                            "story_points": rng.choice((1, 2, 3, 5, 8)),
                            "sprint_name": f"{dev.project_key}-Sprint-24",
                        },
                    }
                )

    events.sort(key=lambda item: (item["timestamp"], item["event_id"]))
    return events
