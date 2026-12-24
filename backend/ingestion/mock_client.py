"""HTTP client fetching simulated events from local FastAPI mock source endpoints."""

from __future__ import annotations

import os
from datetime import date
from typing import Any

import httpx
from fastapi.testclient import TestClient

from backend.ingestion.mock_api import mock_api_app

DEFAULT_SOURCE_SEEDS = {
    "github": 42,
    "jira": 1042,
    "slack": 2042,
    "vscode": 3042,
}


def fetch_source_events(
    source: str,
    start_date: date = date(2026, 12, 1),
    num_workdays: int = 10,
    seed: int | None = None,
    base_url: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch source telemetry via HTTP (MOCK_API_BASE_URL if set, else ASGI TestClient)."""
    if source not in DEFAULT_SOURCE_SEEDS:
        raise ValueError(f"Unsupported mock source '{source}'")

    resolved_seed = DEFAULT_SOURCE_SEEDS[source] if seed is None else seed
    target_base = (base_url or os.getenv("MOCK_API_BASE_URL", "")).strip().rstrip("/")
    params = {
        "start_date": start_date.isoformat(),
        "num_workdays": num_workdays,
        "seed": resolved_seed,
    }
    endpoint = f"/mock/{source}/events"

    if target_base:
        with httpx.Client(base_url=target_base, timeout=30.0, trust_env=False) as client:
            response = client.get(endpoint, params=params)
            response.raise_for_status()
            payload = response.json()
    else:
        with TestClient(mock_api_app) as client:
            response = client.get(endpoint, params=params)
            response.raise_for_status()
            payload = response.json()

    return list(payload.get("events", []))
