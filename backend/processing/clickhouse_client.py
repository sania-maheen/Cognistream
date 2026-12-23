"""Reusable ClickHouse connection settings and query utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import clickhouse_connect
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ClickHouseSettings(BaseSettings):
    """ClickHouse connection parameters loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    host: str = Field(default="localhost", alias="CLICKHOUSE_HOST")
    port: int = Field(default=8123, alias="CLICKHOUSE_PORT")
    database: str = Field(default="cognistream", alias="CLICKHOUSE_DB")
    username: str = Field(default="cognistream_user", alias="CLICKHOUSE_USER")
    password: str = Field(default="cognistream_pass", alias="CLICKHOUSE_PASSWORD")
    connect_timeout: int = 5
    send_receive_timeout: int = 30


def get_clickhouse_client(settings: ClickHouseSettings | None = None) -> Any:
    """Create a ClickHouse HTTP client using configured credentials."""
    cfg = settings or ClickHouseSettings()
    return clickhouse_connect.get_client(
        host=cfg.host,
        port=cfg.port,
        username=cfg.username,
        password=cfg.password,
        database=cfg.database,
        connect_timeout=cfg.connect_timeout,
        send_receive_timeout=cfg.send_receive_timeout,
    )


def ping_clickhouse(client: Any | None = None, settings: ClickHouseSettings | None = None) -> bool:
    """Return True if ClickHouse responds to SELECT 1, False otherwise."""
    try:
        conn = client or get_clickhouse_client(settings)
        res = conn.query("SELECT 1")
        return bool(res.result_rows and res.result_rows[0][0] == 1)
    except Exception:
        return False


def ensure_schema(
    client: Any,
    ddl_path: Path | str = Path("sql/01_init_clickhouse.sql"),
) -> None:
    """Execute ClickHouse DDL statements sequentially if tables do not yet exist."""
    sql_text = Path(ddl_path).read_text(encoding="utf-8")
    statements = [stmt.strip() for stmt in sql_text.split(";") if stmt.strip()]
    for stmt in statements:
        client.command(stmt)


def fetch_dicts(client: Any, query: str, parameters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Execute a ClickHouse SELECT query and return rows as dictionaries."""
    result = client.query(query, parameters=parameters or {})
    columns = list(result.column_names)
    return [dict(zip(columns, row)) for row in result.result_rows]
