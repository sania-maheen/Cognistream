"""FastAPI backend serving mid-review KPIs and mock source telemetry endpoints."""

from __future__ import annotations

import os
from typing import Any

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.analytics.basic_metrics import compute_mid_review_summary
from backend.api.repository import MidReviewRepository
from backend.ingestion.mock_api import mock_router

app = FastAPI(
    title="CogniStream Mid-Review API",
    description="ClickHouse-backed developer metrics and mock telemetry APIs.",
    version="0.9.0",
)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(mock_router)


def get_repository() -> MidReviewRepository:
    return MidReviewRepository()


@app.get("/api/health")
def health_check(repo: MidReviewRepository = Depends(get_repository)) -> dict[str, Any]:
    df, source = repo.load_events()
    return {
        "status": "ok",
        "clickhouse_connected": source == "clickhouse",
        "active_data_source": source,
        "total_events": df.height,
    }


@app.get("/api/mid-review/summary")
def mid_review_summary(repo: MidReviewRepository = Depends(get_repository)) -> dict[str, Any]:
    df, source = repo.load_events()
    summary = compute_mid_review_summary(df)
    return {
        "data_source": source,
        "is_mock": False,
        **summary,
    }
