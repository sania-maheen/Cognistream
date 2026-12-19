"""Simulated GitHub activity extractor generating timestamped developer events."""

from __future__ import annotations

import hashlib
import random
from datetime import date, timedelta
from typing import Any

from backend.ingestion.roster import DEVELOPERS, TEAM_BY_ID, iter_workdays, utc_timestamp

GITHUB_EVENT_TYPES = (
    "commit_pushed",
    "pr_opened",
    "pr_reviewed",
    "pr_merged",
    "issue_commented",
)

BRANCH_PREFIXES = ("feat", "fix", "chore", "refactor", "perf")


def _deterministic_id(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16]


def extract_github_events(
    start_date: date = date(2026, 12, 1),
    num_workdays: int = 10,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Generate realistic simulated GitHub activity events across developers and teams."""
    rng = random.Random(seed)
    workdays = iter_workdays(start_date, num_workdays)
    events: list[dict[str, Any]] = []

    for day in workdays:
        for dev in DEVELOPERS:
            team = TEAM_BY_ID[dev.team_id]
            event_count = rng.randint(3, 6)
            for idx in range(event_count):
                offset_minutes = rng.randint(25, 470)
                ts = utc_timestamp(dev_day := day, dev.workday_start_hour_utc, 0) + timedelta(
                    minutes=offset_minutes, seconds=rng.randint(0, 59)
                )
                repo = dev.primary_repo if rng.random() < 0.72 else rng.choice(team.repositories)
                event_type = rng.choices(
                    GITHUB_EVENT_TYPES, weights=(0.38, 0.16, 0.24, 0.12, 0.10), k=1
                )[0]
                pr_number = rng.randint(120, 480)
                ticket_ref = f"{dev.project_key}-{rng.randint(101, 189)}"
                branch = f"{rng.choice(BRANCH_PREFIXES)}/{ticket_ref.lower()}"
                raw_key = f"github:{dev.developer_id}:{dev_day.isoformat()}:{idx}:{event_type}:{ts.isoformat()}"
                events.append(
                    {
                        "event_id": f"gh-{_deterministic_id(raw_key)}",
                        "source": "github",
                        "event_type": event_type,
                        "developer_id": dev.developer_id,
                        "developer_name": dev.developer_name,
                        "team_id": dev.team_id,
                        "team_name": dev.team_name,
                        "timestamp": ts.isoformat(),
                        "project_key": dev.project_key,
                        "repository": repo,
                        "session_id": None,
                        "duration_seconds": None,
                        "is_interruption": event_type in {"pr_reviewed", "issue_commented"},
                        "metadata": {
                            "actor": dev.github_handle,
                            "branch": branch,
                            "pr_number": pr_number if "pr_" in event_type else None,
                            "ticket_ref": ticket_ref,
                            "files_changed": rng.randint(1, 14) if event_type == "commit_pushed" else None,
                            "commit_sha": _deterministic_id(raw_key)[:10]
                            if event_type == "commit_pushed"
                            else None,
                        },
                    }
                )

    events.sort(key=lambda item: (item["timestamp"], item["event_id"]))
    return events
