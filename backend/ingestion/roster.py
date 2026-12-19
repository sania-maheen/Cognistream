"""Shared developer, team, repository, and Jira project roster for simulated ingestion."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone


@dataclass(frozen=True)
class TeamProfile:
    """Metadata describing an engineering team."""

    team_id: str
    team_name: str
    project_key: str
    repositories: tuple[str, ...]
    slack_channels: tuple[str, ...]
    interruption_propensity: float


@dataclass(frozen=True)
class DeveloperProfile:
    """Consistent developer identity shared across GitHub, Jira, Slack, and VSCode."""

    developer_id: str
    developer_name: str
    github_handle: str
    slack_handle: str
    team_id: str
    team_name: str
    project_key: str
    primary_repo: str
    workday_start_hour_utc: int
    focus_style: str  # "deep" | "balanced" | "interrupt_heavy"


TEAMS: tuple[TeamProfile, ...] = (
    TeamProfile(
        team_id="team-platform",
        team_name="Platform Core",
        project_key="CORE",
        repositories=("cognistream/core-engine", "cognistream/auth-gateway"),
        slack_channels=("#platform-core", "#inc-triage", "#eng-releases"),
        interruption_propensity=0.35,
    ),
    TeamProfile(
        team_id="team-dx",
        team_name="Developer Experience",
        project_key="DX",
        repositories=("cognistream/cli-tooling", "cognistream/dev-portal"),
        slack_channels=("#dx-support", "#dev-tooling", "#eng-general"),
        interruption_propensity=0.65,
    ),
    TeamProfile(
        team_id="team-data",
        team_name="Data Infrastructure",
        project_key="DATA",
        repositories=("cognistream/stream-pipeline", "cognistream/warehouse-sync"),
        slack_channels=("#data-ops", "#pipeline-alerts", "#analytics-guild"),
        interruption_propensity=0.48,
    ),
)

TEAM_BY_ID: dict[str, TeamProfile] = {t.team_id: t for t in TEAMS}

DEVELOPERS: tuple[DeveloperProfile, ...] = (
    DeveloperProfile(
        developer_id="dev-001",
        developer_name="Aarav Nair",
        github_handle="anair-eng",
        slack_handle="aarav.nair",
        team_id="team-platform",
        team_name="Platform Core",
        project_key="CORE",
        primary_repo="cognistream/core-engine",
        workday_start_hour_utc=8,
        focus_style="deep",
    ),
    DeveloperProfile(
        developer_id="dev-002",
        developer_name="Maya Lin",
        github_handle="mlin-dev",
        slack_handle="maya.lin",
        team_id="team-platform",
        team_name="Platform Core",
        project_key="CORE",
        primary_repo="cognistream/auth-gateway",
        workday_start_hour_utc=9,
        focus_style="balanced",
    ),
    DeveloperProfile(
        developer_id="dev-003",
        developer_name="Liam O'Connor",
        github_handle="loconnor",
        slack_handle="liam.oconnor",
        team_id="team-platform",
        team_name="Platform Core",
        project_key="CORE",
        primary_repo="cognistream/core-engine",
        workday_start_hour_utc=13,
        focus_style="deep",
    ),
    DeveloperProfile(
        developer_id="dev-004",
        developer_name="Priya Sharma",
        github_handle="psharma-dx",
        slack_handle="priya.sharma",
        team_id="team-dx",
        team_name="Developer Experience",
        project_key="DX",
        primary_repo="cognistream/cli-tooling",
        workday_start_hour_utc=8,
        focus_style="interrupt_heavy",
    ),
    DeveloperProfile(
        developer_id="dev-005",
        developer_name="Noah Martinez",
        github_handle="nmartinez",
        slack_handle="noah.martinez",
        team_id="team-dx",
        team_name="Developer Experience",
        project_key="DX",
        primary_repo="cognistream/dev-portal",
        workday_start_hour_utc=14,
        focus_style="interrupt_heavy",
    ),
    DeveloperProfile(
        developer_id="dev-006",
        developer_name="Elena Rossi",
        github_handle="erossi",
        slack_handle="elena.rossi",
        team_id="team-dx",
        team_name="Developer Experience",
        project_key="DX",
        primary_repo="cognistream/dev-portal",
        workday_start_hour_utc=9,
        focus_style="balanced",
    ),
    DeveloperProfile(
        developer_id="dev-007",
        developer_name="Kenji Sato",
        github_handle="ksato-data",
        slack_handle="kenji.sato",
        team_id="team-data",
        team_name="Data Infrastructure",
        project_key="DATA",
        primary_repo="cognistream/stream-pipeline",
        workday_start_hour_utc=7,
        focus_style="deep",
    ),
    DeveloperProfile(
        developer_id="dev-008",
        developer_name="Zara Al-Mansoor",
        github_handle="zalmansoor",
        slack_handle="zara.almansoor",
        team_id="team-data",
        team_name="Data Infrastructure",
        project_key="DATA",
        primary_repo="cognistream/warehouse-sync",
        workday_start_hour_utc=8,
        focus_style="balanced",
    ),
    DeveloperProfile(
        developer_id="dev-009",
        developer_name="Lucas Weber",
        github_handle="lweber",
        slack_handle="lucas.weber",
        team_id="team-data",
        team_name="Data Infrastructure",
        project_key="DATA",
        primary_repo="cognistream/stream-pipeline",
        workday_start_hour_utc=9,
        focus_style="interrupt_heavy",
    ),
)

DEVELOPER_BY_ID: dict[str, DeveloperProfile] = {d.developer_id: d for d in DEVELOPERS}


def iter_workdays(start_date: date, num_days: int) -> list[date]:
    """Return `num_days` calendar days starting from `start_date`, skipping weekends."""
    days: list[date] = []
    current = start_date
    while len(days) < num_days:
        if current.weekday() < 5:
            days.append(current)
        current += timedelta(days=1)
    return days


def utc_timestamp(day: date, hour: int, minute: int, second: int = 0) -> datetime:
    """Construct a timezone-aware UTC datetime from date and clock offset."""
    base = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    return base + timedelta(hours=hour, minutes=minute, seconds=second)
