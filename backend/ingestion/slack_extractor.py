"""Simulated Slack notification and interruption extractor."""

from __future__ import annotations

import hashlib
import random
from datetime import date, timedelta
from typing import Any

from backend.ingestion.roster import DEVELOPERS, TEAM_BY_ID, iter_workdays, utc_timestamp

SLACK_EVENT_TYPES = (
    "slack_message_received",
    "slack_mention",
    "slack_thread_reply",
    "slack_huddle_joined",
)

FOCUS_STYLE_MULTIPLIER = {
    "deep": 0.65,
    "balanced": 1.0,
    "interrupt_heavy": 1.45,
}


def _deterministic_id(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16]


def extract_slack_events(
    start_date: date = date(2026, 12, 1),
    num_workdays: int = 10,
    seed: int = 2042,
) -> list[dict[str, Any]]:
    """Generate realistic Slack interruptions, mentions, and huddles across teams."""
    rng = random.Random(seed)
    workdays = iter_workdays(start_date, num_workdays)
    events: list[dict[str, Any]] = []

    for day in workdays:
        for dev in DEVELOPERS:
            team = TEAM_BY_ID[dev.team_id]
            style_factor = FOCUS_STYLE_MULTIPLIER[dev.focus_style]
            base_count = int(round(6 * team.interruption_propensity * style_factor)) + rng.randint(2, 5)

            for idx in range(base_count):
                offset_minutes = rng.randint(20, 465)
                ts = utc_timestamp(day, dev.workday_start_hour_utc, 0) + timedelta(
                    minutes=offset_minutes, seconds=rng.randint(0, 59)
                )
                event_type = rng.choices(
                    SLACK_EVENT_TYPES, weights=(0.35, 0.32, 0.23, 0.10), k=1
                )[0]
                is_dm = rng.random() < 0.34
                channel = "direct-message" if is_dm else rng.choice(team.slack_channels)
                urgency = "high" if (event_type in {"slack_mention", "slack_huddle_joined"} and rng.random() < 0.45) else "normal"
                raw_key = f"slack:{dev.developer_id}:{day.isoformat()}:{idx}:{event_type}:{ts.isoformat()}"

                events.append(
                    {
                        "event_id": f"sl-{_deterministic_id(raw_key)}",
                        "source": "slack",
                        "event_type": event_type,
                        "developer_id": dev.developer_id,
                        "developer_name": dev.developer_name,
                        "team_id": dev.team_id,
                        "team_name": dev.team_name,
                        "timestamp": ts.isoformat(),
                        "project_key": dev.project_key,
                        "repository": None,
                        "session_id": None,
                        "duration_seconds": rng.randint(180, 900)
                        if event_type == "slack_huddle_joined"
                        else None,
                        "is_interruption": event_type != "slack_thread_reply" or urgency == "high",
                        "metadata": {
                            "handle": dev.slack_handle,
                            "channel": channel,
                            "is_dm": is_dm,
                            "urgency": urgency,
                            "thread_ts": f"{int(ts.timestamp())}.{rng.randint(1000, 9999)}",
                        },
                    }
                )

    events.sort(key=lambda item: (item["timestamp"], item["event_id"]))
    return events
