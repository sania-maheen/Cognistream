"""Simulated VSCode Activity Watch extractor with developer coding sessions."""

from __future__ import annotations

import hashlib
import random
from datetime import date, timedelta
from typing import Any

from backend.ingestion.roster import DEVELOPERS, TEAM_BY_ID, iter_workdays, utc_timestamp

FILES_BY_PROJECT = {
    "CORE": (
        ("src/engine/scheduler.py", "python"),
        ("src/auth/token_verifier.py", "python"),
        ("src/api/middleware.py", "python"),
        ("tests/test_scheduler.py", "python"),
    ),
    "DX": (
        ("src/commands/init.ts", "typescript"),
        ("src/components/PortalNav.jsx", "javascript"),
        ("src/utils/telemetry.ts", "typescript"),
        ("tests/cli.spec.ts", "typescript"),
    ),
    "DATA": (
        ("pipelines/ingest_events.py", "python"),
        ("pipelines/polars_transform.py", "python"),
        ("sql/flow_sessions.sql", "sql"),
        ("tests/test_pipeline.py", "python"),
    ),
}

STYLE_SESSION_BLOCKS = {
    "deep": ((15, 115), (155, 250), (310, 445)),
    "balanced": ((20, 95), (135, 215), (275, 355), (385, 450)),
    "interrupt_heavy": ((20, 62), (90, 130), (165, 205), (245, 290), (330, 375), (405, 445)),
}


def _deterministic_id(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16]


def extract_vscode_events(
    start_date: date = date(2026, 12, 1),
    num_workdays: int = 10,
    seed: int = 3042,
) -> list[dict[str, Any]]:
    """Generate realistic VSCode Activity Watch events grouped by coding session_id."""
    rng = random.Random(seed)
    workdays = iter_workdays(start_date, num_workdays)
    events: list[dict[str, Any]] = []

    for day in workdays:
        for dev in DEVELOPERS:
            team = TEAM_BY_ID[dev.team_id]
            blocks = STYLE_SESSION_BLOCKS[dev.focus_style]
            project_files = FILES_BY_PROJECT[dev.project_key]

            for block_idx, (start_min, end_min) in enumerate(blocks, start=1):
                jitter_start = start_min + rng.randint(-5, 8)
                jitter_end = end_min + rng.randint(-8, 6)
                if jitter_end <= jitter_start + 15:
                    jitter_end = jitter_start + 20

                session_id = f"vs-{dev.developer_id}-{day.strftime('%Y%m%d')}-b{block_idx}"
                repo = dev.primary_repo if block_idx % 2 == 1 else rng.choice(team.repositories)
                file_path, language = rng.choice(project_files)
                workday_origin = utc_timestamp(day, dev.workday_start_hour_utc, 0)

                cursor_min = jitter_start
                step_idx = 0
                while cursor_min < jitter_end:
                    if step_idx == 0:
                        event_type = "vscode_focus_start"
                        step_duration = rng.randint(120, 300)
                    else:
                        remaining = jitter_end - cursor_min
                        if remaining <= 8:
                            event_type = "vscode_focus_end"
                            step_duration = remaining * 60
                        else:
                            event_type = rng.choices(
                                ("vscode_file_edit", "vscode_debug_session", "vscode_terminal_run", "vscode_idle"),
                                weights=(0.62, 0.16, 0.16, 0.06),
                                k=1,
                            )[0]
                            step_duration = rng.randint(240, min(600, remaining * 60))

                    ts = workday_origin + timedelta(minutes=cursor_min)
                    raw_key = f"vscode:{session_id}:{step_idx}:{event_type}:{ts.isoformat()}"
                    if rng.random() < 0.25 and step_idx > 0:
                        file_path, language = rng.choice(project_files)

                    events.append(
                        {
                            "event_id": f"vs-{_deterministic_id(raw_key)}",
                            "source": "vscode",
                            "event_type": event_type,
                            "developer_id": dev.developer_id,
                            "developer_name": dev.developer_name,
                            "team_id": dev.team_id,
                            "team_name": dev.team_name,
                            "timestamp": ts.isoformat(),
                            "project_key": dev.project_key,
                            "repository": repo,
                            "session_id": session_id,
                            "duration_seconds": step_duration,
                            "is_interruption": False,
                            "metadata": {
                                "file_path": file_path,
                                "language": language,
                                "workspace_repo": repo,
                                "branch": f"feat/{dev.project_key.lower()}-{100 + block_idx * 7}",
                                "keystrokes": rng.randint(45, 380) if event_type == "vscode_file_edit" else 0,
                            },
                        }
                    )

                    if event_type == "vscode_focus_end":
                        break
                    cursor_min += max(4, step_duration // 60)
                    step_idx += 1

    events.sort(key=lambda item: (item["timestamp"], item["event_id"]))
    return events
