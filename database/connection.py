from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

logger = logging.getLogger(__name__)


def get_db_path() -> Path:
    from core.config import get_settings
    return Path(get_settings().database_path)


@contextmanager
def get_connection(row_factory: bool = True) -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection, automatically committing or rolling back."""
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")

    if row_factory:
        conn.row_factory = sqlite3.Row

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def execute_schema(schema_sql: str) -> None:
    """Execute the full DDL schema file against the database."""
    with get_connection(row_factory=False) as conn:
        conn.executescript(schema_sql)
    logger.info("Schema applied successfully.")


def get_table_names() -> list[str]:
    """Return all user-defined table names in the database."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
    return [row["name"] for row in rows]


def get_schema_context() -> dict[str, list[dict]]:
    """
    Return full schema metadata: {table_name: [{name, type, notnull, dflt_value, pk}]}.
    Used by the prompt builder to inject schema context into LLM prompts.
    """
    tables = get_table_names()
    schema: dict[str, list[dict]] = {}
    with get_connection() as conn:
        for table in tables:
            rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
            schema[table] = [dict(row) for row in rows]
    return schema


def get_sample_rows(table: str, n: int = 3) -> list[dict]:
    """Return up to n sample rows from a table as list of dicts."""
    with get_connection() as conn:
        rows = conn.execute(f"SELECT * FROM {table} LIMIT {n}").fetchall()
    return [dict(row) for row in rows]


def get_row_counts() -> dict[str, int]:
    """Return approximate row count per table."""
    tables = get_table_names()
    counts: dict[str, int] = {}
    with get_connection() as conn:
        for table in tables:
            row = conn.execute(f"SELECT COUNT(*) AS cnt FROM {table}").fetchone()
            counts[table] = row["cnt"] if row else 0
    return counts
