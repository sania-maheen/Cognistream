"""Local FastAPI mock endpoints serving synthetic GitHub, Jira, Slack, and VSCode events."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, FastAPI, Query

from backend.ingestion.github_extractor import extract_github_events
from backend.ingestion.jira_extractor import extract_jira_events
from backend.ingestion.slack_extractor import extract_slack_events
from backend.ingestion.vscode_extractor import extract_vscode_events

mock_router = APIRouter(prefix="/mock", tags=["Mock Telemetry APIs"])


@mock_router.get("/github/events")
def get_mock_github_events(
    start_date: date = Query(default=date(2026, 12, 1)),
    num_workdays: int = Query(default=10, ge=1, le=30),
    seed: int = Query(default=42),
) -> dict[str, Any]:
    events = extract_github_events(start_date=start_date, num_workdays=num_workdays, seed=seed)
    return {"source": "github", "count": len(events), "events": events}


@mock_router.get("/jira/events")
def get_mock_jira_events(
    start_date: date = Query(default=date(2026, 12, 1)),
    num_workdays: int = Query(default=10, ge=1, le=30),
    seed: int = Query(default=1042),
) -> dict[str, Any]:
    events = extract_jira_events(start_date=start_date, num_workdays=num_workdays, seed=seed)
    return {"source": "jira", "count": len(events), "events": events}


@mock_router.get("/slack/events")
def get_mock_slack_events(
    start_date: date = Query(default=date(2026, 12, 1)),
    num_workdays: int = Query(default=10, ge=1, le=30),
    seed: int = Query(default=2042),
) -> dict[str, Any]:
    events = extract_slack_events(start_date=start_date, num_workdays=num_workdays, seed=seed)
    return {"source": "slack", "count": len(events), "events": events}


@mock_router.get("/vscode/events")
def get_mock_vscode_events(
    start_date: date = Query(default=date(2026, 12, 1)),
    num_workdays: int = Query(default=10, ge=1, le=30),
    seed: int = Query(default=3042),
) -> dict[str, Any]:
    events = extract_vscode_events(start_date=start_date, num_workdays=num_workdays, seed=seed)
    return {"source": "vscode", "count": len(events), "events": events}


mock_api_app = FastAPI(
    title="CogniStream Mock Source APIs",
    description="Simulated GitHub, Jira, Slack, and VSCode Activity Watch REST endpoints.",
    version="1.0.0",
)
mock_api_app.include_router(mock_router)
