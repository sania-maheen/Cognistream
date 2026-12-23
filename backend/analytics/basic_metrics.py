"""Basic developer activity metrics and mid-review KPIs computed via Polars."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import polars as pl

from backend.processing.polars_cleaner import DEFAULT_PROCESSED_OUTPUT


def compute_developer_activity_summary(df: pl.DataFrame) -> list[dict[str, Any]]:
    """Aggregate baseline commits_pushed, IDE time, session counts, and tool activity per developer."""
    if df.is_empty():
        return []

    summary = (
        df.group_by(["developer_id", "developer_name", "team_id", "team_name"])
        .agg(
            pl.len().alias("total_events"),
            ((pl.col("source") == "github") & (pl.col("event_type") == "commit_pushed"))
            .sum()
            .alias("commits_pushed"),
            (pl.col("source") == "vscode").sum().alias("ide_events"),
            pl.col("session_id").drop_nulls().n_unique().alias("ide_sessions"),
            (
                pl.when(pl.col("source") == "vscode")
                .then(pl.col("duration_seconds"))
                .otherwise(0)
                .sum()
                / 60.0
            )
            .round(1)
            .alias("total_ide_minutes"),
            (
                pl.when(pl.col("source") == "vscode")
                .then(pl.col("duration_seconds"))
                .otherwise(0)
                .sum()
                / 3600.0
            )
            .round(2)
            .alias("total_ide_hours"),
            ((pl.col("source") == "slack") & (pl.col("is_interruption") == 1))
            .sum()
            .alias("slack_interruptions"),
            (pl.col("source") == "github").sum().alias("github_events"),
            (pl.col("source") == "jira").sum().alias("jira_events"),
        )
        .sort("total_ide_minutes", descending=True)
    )
    return summary.to_dicts()


def compute_daily_source_breakdown(df: pl.DataFrame) -> list[dict[str, Any]]:
    """Aggregate daily event counts and interruption counts by team and source."""
    if df.is_empty():
        return []

    daily = (
        df.with_columns(pl.col("event_timestamp").dt.date().alias("activity_date"))
        .group_by(["activity_date", "team_id", "team_name", "source"])
        .agg(
            pl.len().alias("total_events"),
            pl.col("is_interruption").sum().alias("interruption_events"),
        )
        .sort(["activity_date", "team_id", "source"])
    )
    rows = daily.to_dicts()
    for row in rows:
        row["activity_date"] = row["activity_date"].isoformat()
    return rows


def compute_mid_review_summary(df: pl.DataFrame) -> dict[str, Any]:
    """Compute mid-review KPI cards (commit_pushed only + IDE hours) and chart series."""
    if df.is_empty():
        return {
            "kpis": {
                "total_events": 0,
                "active_developers": 0,
                "total_commits": 0,
                "total_ide_minutes": 0.0,
                "total_ide_hours": 0.0,
                "slack_interruptions": 0,
            },
            "source_counts": {},
            "daily_activity": [],
            "developer_summary": [],
        }

    dev_summary = compute_developer_activity_summary(df)
    totals = df.select(
        pl.len().alias("total_events"),
        pl.col("developer_id").n_unique().alias("active_developers"),
        ((pl.col("source") == "github") & (pl.col("event_type") == "commit_pushed"))
        .sum()
        .alias("total_commits"),
        (
            pl.when(pl.col("source") == "vscode")
            .then(pl.col("duration_seconds"))
            .otherwise(0)
            .sum()
            / 60.0
        )
        .round(1)
        .alias("total_ide_minutes"),
        (
            pl.when(pl.col("source") == "vscode")
            .then(pl.col("duration_seconds"))
            .otherwise(0)
            .sum()
            / 3600.0
        )
        .round(2)
        .alias("total_ide_hours"),
        ((pl.col("source") == "slack") & (pl.col("is_interruption") == 1))
        .sum()
        .alias("slack_interruptions"),
    ).to_dicts()[0]

    source_rows = df.group_by("source").agg(pl.len().alias("count")).sort("source").to_dicts()
    source_counts = {row["source"]: int(row["count"]) for row in source_rows}

    daily_pivot = (
        df.with_columns(pl.col("event_timestamp").dt.date().alias("activity_date"))
        .group_by("activity_date")
        .agg(
            (pl.col("source") == "github").sum().alias("github"),
            ((pl.col("source") == "github") & (pl.col("event_type") == "commit_pushed"))
            .sum()
            .alias("commits_pushed"),
            (pl.col("source") == "jira").sum().alias("jira"),
            (pl.col("source") == "slack").sum().alias("slack"),
            (pl.col("source") == "vscode").sum().alias("vscode"),
            (
                pl.when(pl.col("source") == "vscode")
                .then(pl.col("duration_seconds"))
                .otherwise(0)
                .sum()
                / 3600.0
            )
            .round(2)
            .alias("ide_hours"),
        )
        .sort("activity_date")
        .to_dicts()
    )
    for row in daily_pivot:
        row["date"] = row.pop("activity_date").isoformat()

    return {
        "kpis": totals,
        "source_counts": source_counts,
        "daily_activity": daily_pivot,
        "developer_summary": dev_summary,
    }


if __name__ == "__main__":
    events_df = pl.read_parquet(Path(DEFAULT_PROCESSED_OUTPUT))
    print("Mid-review summary:", compute_mid_review_summary(events_df)["kpis"])
