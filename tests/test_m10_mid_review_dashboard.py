"""Tests for M10 (Mid-Review): commit_pushed-only count, IDE hours, FastAPI, and ClickHouse query path."""

from datetime import datetime, timezone
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from backend.analytics.basic_metrics import compute_mid_review_summary
from backend.api.main import app, get_repository
from backend.api.repository import MidReviewRepository
from backend.processing.polars_cleaner import clean_events_dataframe


def _sample_events_df():
    return clean_events_dataframe(
        [
            {
                "event_id": "gh-1",
                "source": "github",
                "event_type": "commit_pushed",
                "developer_id": "dev-001",
                "developer_name": "Aarav Nair",
                "team_id": "team-platform",
                "team_name": "Platform Core",
                "timestamp": "2026-12-01T09:00:00Z",
                "project_key": "CORE",
                "repository": "cognistream/core-engine",
                "duration_seconds": None,
                "is_interruption": False,
            },
            {
                "event_id": "gh-2",
                "source": "github",
                "event_type": "pr_opened",
                "developer_id": "dev-001",
                "developer_name": "Aarav Nair",
                "team_id": "team-platform",
                "team_name": "Platform Core",
                "timestamp": "2026-12-01T09:10:00Z",
                "project_key": "CORE",
                "repository": "cognistream/core-engine",
                "duration_seconds": None,
                "is_interruption": False,
            },
            {
                "event_id": "vs-1",
                "source": "vscode",
                "event_type": "vscode_file_edit",
                "developer_id": "dev-001",
                "developer_name": "Aarav Nair",
                "team_id": "team-platform",
                "team_name": "Platform Core",
                "timestamp": "2026-12-01T09:15:00Z",
                "project_key": "CORE",
                "repository": "cognistream/core-engine",
                "session_id": "s1",
                "duration_seconds": 5400,
                "is_interruption": False,
            },
        ]
    )


def test_mid_review_kpis_count_only_commit_pushed_and_convert_ide_hours():
    df = _sample_events_df()
    summary = compute_mid_review_summary(df)
    assert summary["kpis"]["total_commits"] == 1  # pr_opened excluded
    assert summary["kpis"]["total_ide_minutes"] == 90.0
    assert summary["kpis"]["total_ide_hours"] == 1.5
    assert summary["developer_summary"][0]["commits_pushed"] == 1
    assert summary["developer_summary"][0]["total_ide_hours"] == 1.5


def test_mid_review_fastapi_endpoints(tmp_path):
    parquet_file = tmp_path / "events.parquet"
    _sample_events_df().write_parquet(parquet_file)

    repo = MidReviewRepository(parquet_path=parquet_file)
    app.dependency_overrides[get_repository] = lambda: repo
    try:
        client = TestClient(app)
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["total_events"] == 3

        summary = client.get("/api/mid-review/summary")
        assert summary.status_code == 200
        body = summary.json()
        assert body["is_mock"] is False
        assert body["kpis"]["total_commits"] == 1
        assert body["kpis"]["total_ide_hours"] == 1.5

        mock_resp = client.get("/mock/github/events?num_workdays=1")
        assert mock_resp.status_code == 200
        assert mock_resp.json()["source"] == "github"
    finally:
        app.dependency_overrides.clear()


def test_repository_clickhouse_path_normalizes_utc(monkeypatch):
    fake_client = MagicMock()
    fake_res = MagicMock()
    fake_res.column_names = [
        "event_id",
        "source",
        "event_type",
        "developer_id",
        "developer_name",
        "team_id",
        "team_name",
        "event_timestamp",
        "project_key",
        "repository",
        "session_id",
        "duration_seconds",
        "is_interruption",
        "metadata_json",
    ]
    fake_res.result_rows = [
        (
            "gh-1",
            "github",
            "commit_pushed",
            "dev-001",
            "Aarav Nair",
            "team-platform",
            "Platform Core",
            datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc),
            "CORE",
            "cognistream/core-engine",
            None,
            0,
            0,
            "{}",
        )
    ]
    fake_client.query.return_value = fake_res
    monkeypatch.setattr("backend.api.repository.ping_clickhouse", lambda **_kw: True)
    monkeypatch.setattr("backend.api.repository.get_clickhouse_client", lambda *_a, **_kw: fake_client)

    repo = MidReviewRepository()
    df, source = repo.load_events()
    assert source == "clickhouse"
    assert df.height == 1
