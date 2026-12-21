"""Unified Pydantic event schema validating multi-source developer activity records."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DEVELOPER_ID_PATTERN = re.compile(r"^dev-\d{3}$")


class EventSource(str, Enum):
    """Supported telemetry sources."""

    GITHUB = "github"
    JIRA = "jira"
    SLACK = "slack"
    VSCODE = "vscode"


ALLOWED_EVENT_TYPES: dict[EventSource, frozenset[str]] = {
    EventSource.GITHUB: frozenset(
        {"commit_pushed", "pr_opened", "pr_reviewed", "pr_merged", "issue_commented"}
    ),
    EventSource.JIRA: frozenset(
        {"issue_created", "issue_transitioned", "issue_commented", "sprint_updated"}
    ),
    EventSource.SLACK: frozenset(
        {"slack_message_received", "slack_mention", "slack_thread_reply", "slack_huddle_joined"}
    ),
    EventSource.VSCODE: frozenset(
        {
            "vscode_focus_start",
            "vscode_file_edit",
            "vscode_debug_session",
            "vscode_terminal_run",
            "vscode_idle",
            "vscode_focus_end",
        }
    ),
}


class UnifiedDeveloperEvent(BaseModel):
    """Standardized developer activity event across GitHub, Jira, Slack, and VSCode."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    event_id: str = Field(min_length=6, max_length=64)
    source: EventSource
    event_type: str = Field(min_length=3, max_length=64)
    developer_id: str = Field(min_length=4, max_length=32)
    developer_name: str = Field(min_length=2, max_length=100)
    team_id: str = Field(min_length=3, max_length=64)
    team_name: str = Field(min_length=2, max_length=100)
    timestamp: datetime
    project_key: str = Field(min_length=2, max_length=16)
    repository: str | None = Field(default=None, max_length=128)
    session_id: str | None = Field(default=None, max_length=64)
    duration_seconds: int | None = Field(default=None, ge=0, le=86400)
    is_interruption: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("developer_id")
    @classmethod
    def validate_developer_id(cls, value: str) -> str:
        if not DEVELOPER_ID_PATTERN.match(value):
            raise ValueError("developer_id must follow format 'dev-XXX' (e.g., dev-001)")
        return value

    @field_validator("timestamp", mode="before")
    @classmethod
    def parse_and_normalize_timestamp(cls, value: Any) -> datetime:
        if isinstance(value, str):
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        elif isinstance(value, datetime):
            dt = value
        else:
            raise ValueError("timestamp must be an ISO-8601 string or datetime")

        if dt.tzinfo is None:
            raise ValueError("timestamp must include timezone information (UTC offset required)")
        return dt.astimezone(timezone.utc)

    @model_validator(mode="after")
    def validate_source_event_type(self) -> "UnifiedDeveloperEvent":
        allowed = ALLOWED_EVENT_TYPES[self.source]
        if self.event_type not in allowed:
            raise ValueError(
                f"event_type '{self.event_type}' is invalid for source '{self.source.value}'"
            )
        return self


class IngestionBatchSummary(BaseModel):
    """Summary metadata produced after validating and persisting an ingestion batch."""

    total_events: int
    counts_by_source: dict[str, int]
    output_path: str
    generated_at_utc: datetime
