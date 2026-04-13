"""
Safe SQL query execution with result formatting.

Only SELECT statements are permitted. Any other statement type raises PermissionError.
Results are returned as a QueryResult dataclass with typed fields ready for the UI.
"""
from __future__ import annotations

import logging
import re
import sqlite3
import time
from dataclasses import dataclass, field

import pandas as pd

logger = logging.getLogger(__name__)

# Patterns that indicate non-SELECT statements — blocked for safety
_BLOCKED_PATTERNS = re.compile(
    r"^\s*(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|REPLACE|MERGE|EXEC|EXECUTE|GRANT|REVOKE|ATTACH|DETACH|PRAGMA)\b",
    re.IGNORECASE | re.MULTILINE,
)

# Strip SQL code fences if LLM wraps the query in markdown
_CODE_FENCE = re.compile(r"```(?:sql)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


@dataclass
class QueryResult:
    sql: str                          # The executed SQL
    dataframe: pd.DataFrame           # Results as a DataFrame
    columns: list[str]                # Column names
    row_count: int                    # Number of result rows
    execution_time_ms: float          # How long the query took
    success: bool                     # True if executed without error
    error: str | None = None          # Error message if failed
    truncated: bool = False           # True if results were capped at MAX_RESULT_ROWS


def extract_sql(text: str) -> str:
    """
    Extract a SQL query from LLM output.
    Handles both raw SQL and SQL wrapped in ```sql ... ``` fences.
    """
    fence_match = _CODE_FENCE.search(text)
    if fence_match:
        return fence_match.group(1).strip()
    return text.strip()


def validate_sql(sql: str) -> None:
    """
    Raise PermissionError if the SQL contains any non-SELECT operations.
    This is the security boundary — called before every execution.
    """
    if _BLOCKED_PATTERNS.search(sql):
        raise PermissionError(
            "Only SELECT queries are permitted. "
            "Data modification statements (INSERT, UPDATE, DELETE, etc.) are blocked."
        )
    if not re.match(r"^\s*(SELECT|WITH)\b", sql, re.IGNORECASE):
        raise PermissionError(
            f"Query must begin with SELECT or WITH (CTE). Got: {sql[:50]!r}"
        )


class QueryExecutor:
    """Executes SQL queries against the configured SQLite database."""

    def __init__(self, db_path: str, max_rows: int = 500) -> None:
        self.db_path = db_path
        self.max_rows = max_rows

    def execute(self, sql: str) -> QueryResult:
        """
        Execute a SQL query and return a QueryResult.
        Never raises — errors are captured in QueryResult.error.
        """
        clean_sql = extract_sql(sql)

        try:
            validate_sql(clean_sql)
        except PermissionError as exc:
            logger.warning("Blocked SQL: %s", str(exc))
            return QueryResult(
                sql=clean_sql,
                dataframe=pd.DataFrame(),
                columns=[],
                row_count=0,
                execution_time_ms=0.0,
                success=False,
                error=str(exc),
            )

        start = time.perf_counter()
        try:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("PRAGMA foreign_keys = ON")

            cursor = conn.execute(clean_sql)
            rows = cursor.fetchmany(self.max_rows + 1)  # fetch one extra to detect truncation
            truncated = len(rows) > self.max_rows
            rows = rows[: self.max_rows]

            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            df = pd.DataFrame([dict(row) for row in rows], columns=columns)

            elapsed_ms = (time.perf_counter() - start) * 1000

            logger.info(
                "Query succeeded: %d rows, %.1fms | %s",
                len(df), elapsed_ms, clean_sql[:80],
            )
            return QueryResult(
                sql=clean_sql,
                dataframe=df,
                columns=columns,
                row_count=len(df),
                execution_time_ms=round(elapsed_ms, 2),
                success=True,
                truncated=truncated,
            )

        except sqlite3.Error as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            error_msg = str(exc)
            logger.warning("Query failed (%.1fms): %s | SQL: %s", elapsed_ms, error_msg, clean_sql[:120])
            return QueryResult(
                sql=clean_sql,
                dataframe=pd.DataFrame(),
                columns=[],
                row_count=0,
                execution_time_ms=round(elapsed_ms, 2),
                success=False,
                error=error_msg,
            )
        finally:
            try:
                conn.close()
            except Exception:
                pass
