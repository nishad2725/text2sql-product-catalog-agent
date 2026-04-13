"""
SQL Dialect Adapters.

Each adapter encapsulates the syntax differences for a specific SQL database engine.
The SQLGenerator injects dialect-specific prompt notes and few-shot overrides at
query-generation time, so the LLM produces dialect-correct SQL without post-processing.

Supported dialects:
- sqlite      (default — what we ship with)
- postgresql  (for PostgreSQL / Supabase / Aurora)
- mysql       (for MySQL / MariaDB / PlanetScale)

To add a new dialect:
1. Create a class extending BaseDialectAdapter
2. Override all abstract properties
3. Register in DIALECT_REGISTRY at the bottom
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class BaseDialectAdapter(ABC):
    @property
    @abstractmethod
    def dialect_name(self) -> str:
        """Short identifier: 'sqlite', 'postgresql', 'mysql'."""

    @property
    @abstractmethod
    def date_functions(self) -> dict[str, str]:
        """
        Common date operations mapped to dialect syntax.
        Keys: current_date, year, month, day, date_trunc_month,
              date_trunc_year, days_ago, format_date
        """

    @property
    @abstractmethod
    def string_functions(self) -> dict[str, str]:
        """
        Common string operations.
        Keys: ilike, concat, length, upper, lower
        """

    @property
    @abstractmethod
    def limit_syntax(self) -> str:
        """How to limit result rows: 'LIMIT n' or 'TOP n'."""

    @property
    @abstractmethod
    def prompt_notes(self) -> str:
        """
        Dialect-specific notes injected into the system prompt.
        Should cover gotchas, non-standard syntax, and preferred idioms.
        """

    @property
    @abstractmethod
    def few_shot_overrides(self) -> dict[str, str]:
        """
        Mapping of question key → dialect-specific SQL.
        Keys must match the 'key' field in core/prompts.py FEW_SHOT_EXAMPLES.
        Only override examples where dialect syntax meaningfully differs.
        """

    def adapt_sql(self, sql: str) -> str:
        """
        Optional post-processing of LLM-generated SQL to fix dialect issues.
        Default implementation returns sql unchanged.
        Override for dialects that need structural transformation.
        """
        return sql

    def build_date_examples(self) -> str:
        """Return a formatted string of date function examples for the prompt."""
        df = self.date_functions
        lines = [
            f"  Current date:           {df.get('current_date', 'DATE()')}",
            f"  Extract year:           {df.get('year', 'strftime(\"%Y\", col)')}",
            f"  Extract month:          {df.get('month', 'strftime(\"%m\", col)')}",
            f"  Truncate to month:      {df.get('date_trunc_month', 'strftime(\"%Y-%m\", col)')}",
            f"  30 days ago:            {df.get('days_ago', 'DATE(\"now\", \"-30 days\")')}",
        ]
        return "\n".join(lines)


# ── SQLite Adapter ──────────────────────────────────────────────────────────

class SQLiteDialectAdapter(BaseDialectAdapter):
    @property
    def dialect_name(self) -> str:
        return "sqlite"

    @property
    def date_functions(self) -> dict[str, str]:
        return {
            "current_date":       "DATE('now')",
            "current_timestamp":  "DATETIME('now')",
            "year":               "CAST(strftime('%Y', col) AS INTEGER)",
            "month":              "CAST(strftime('%m', col) AS INTEGER)",
            "day":                "CAST(strftime('%d', col) AS INTEGER)",
            "date_trunc_month":   "strftime('%Y-%m', col)",
            "date_trunc_year":    "strftime('%Y', col)",
            "days_ago":           "DATE('now', '-N days')",
            "months_ago":         "DATE('now', '-N months')",
            "format_date":        "strftime('%Y-%m-%d', col)",
        }

    @property
    def string_functions(self) -> dict[str, str]:
        return {
            "ilike":   "LIKE",             # SQLite LIKE is case-insensitive for ASCII
            "concat":  "col1 || col2",
            "length":  "LENGTH(col)",
            "upper":   "UPPER(col)",
            "lower":   "LOWER(col)",
            "regexp":  "col REGEXP pattern",
        }

    @property
    def limit_syntax(self) -> str:
        return "LIMIT n"

    @property
    def prompt_notes(self) -> str:
        return """
SQLite-Specific Syntax Rules:
- Use strftime('%Y', col) to extract year; strftime('%m', col) for month
- Date arithmetic: DATE('now', '-30 days'), DATE('now', '-1 month')
- Current date: DATE('now'), current timestamp: DATETIME('now')
- LIKE is case-insensitive for ASCII characters by default
- Concatenation uses || operator (not CONCAT())
- Boolean columns store 1/0 (not TRUE/FALSE)
- Use CAST(x AS REAL) for float division: CAST(numerator AS REAL) / denominator
- No native MEDIAN or STDDEV — approximate with subqueries if needed
- AUTOINCREMENT columns are INTEGER PRIMARY KEY
- Use LIMIT n (not TOP n)
- Subquery aliases in FROM are required
"""

    @property
    def few_shot_overrides(self) -> dict[str, str]:
        return {
            "revenue_by_month": (
                "SELECT strftime('%Y-%m', o.created_at) AS month, "
                "ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent/100.0)), 2) AS revenue "
                "FROM orders o JOIN order_items oi ON o.id = oi.order_id "
                "WHERE o.status = 'delivered' "
                "GROUP BY strftime('%Y-%m', o.created_at) "
                "ORDER BY month;"
            ),
            "products_launched_last_6_months": (
                "SELECT p.sku, p.name, p.launch_date, p.base_price "
                "FROM products p "
                "WHERE p.launch_date >= DATE('now', '-6 months') AND p.is_active = 1 "
                "ORDER BY p.launch_date DESC;"
            ),
        }


# ── PostgreSQL Adapter ───────────────────────────────────────────────────────

class PostgreSQLDialectAdapter(BaseDialectAdapter):
    @property
    def dialect_name(self) -> str:
        return "postgresql"

    @property
    def date_functions(self) -> dict[str, str]:
        return {
            "current_date":       "CURRENT_DATE",
            "current_timestamp":  "NOW()",
            "year":               "EXTRACT(YEAR FROM col)",
            "month":              "EXTRACT(MONTH FROM col)",
            "day":                "EXTRACT(DAY FROM col)",
            "date_trunc_month":   "DATE_TRUNC('month', col)",
            "date_trunc_year":    "DATE_TRUNC('year', col)",
            "days_ago":           "NOW() - INTERVAL 'N days'",
            "months_ago":         "NOW() - INTERVAL 'N months'",
            "format_date":        "TO_CHAR(col, 'YYYY-MM-DD')",
        }

    @property
    def string_functions(self) -> dict[str, str]:
        return {
            "ilike":   "ILIKE",             # PostgreSQL has native ILIKE
            "concat":  "CONCAT(col1, col2) or col1 || col2",
            "length":  "LENGTH(col)",
            "upper":   "UPPER(col)",
            "lower":   "LOWER(col)",
            "regexp":  "col ~ 'pattern'",
        }

    @property
    def limit_syntax(self) -> str:
        return "LIMIT n"

    @property
    def prompt_notes(self) -> str:
        return """
PostgreSQL-Specific Syntax Rules:
- Use EXTRACT(YEAR FROM col) to get year, EXTRACT(MONTH FROM col) for month
- Date arithmetic: NOW() - INTERVAL '30 days', NOW() - INTERVAL '1 month'
- Current date: CURRENT_DATE, current timestamp: NOW()
- Case-insensitive LIKE: use ILIKE instead of LIKE
- Concatenation: use || or CONCAT()
- Boolean values: TRUE / FALSE (not 1/0)
- Type casting: CAST(x AS FLOAT) or x::FLOAT
- Use DATE_TRUNC('month', col) to truncate to month
- LIMIT n for row limiting (not TOP)
- Window functions (ROW_NUMBER, RANK, LAG, LEAD) are fully supported
- Use TO_CHAR(date, 'YYYY-MM') for date formatting
"""

    @property
    def few_shot_overrides(self) -> dict[str, str]:
        return {
            "revenue_by_month": (
                "SELECT TO_CHAR(o.created_at, 'YYYY-MM') AS month, "
                "ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent/100.0))::NUMERIC, 2) AS revenue "
                "FROM orders o JOIN order_items oi ON o.id = oi.order_id "
                "WHERE o.status = 'delivered' "
                "GROUP BY TO_CHAR(o.created_at, 'YYYY-MM') "
                "ORDER BY month;"
            ),
            "products_launched_last_6_months": (
                "SELECT p.sku, p.name, p.launch_date, p.base_price "
                "FROM products p "
                "WHERE p.launch_date >= CURRENT_DATE - INTERVAL '6 months' AND p.is_active = TRUE "
                "ORDER BY p.launch_date DESC;"
            ),
        }

    def adapt_sql(self, sql: str) -> str:
        # Convert common SQLite-isms to PostgreSQL
        sql = sql.replace("strftime('%Y', ", "EXTRACT(YEAR FROM ")
        sql = sql.replace("strftime('%m', ", "EXTRACT(MONTH FROM ")
        sql = sql.replace("DATE('now')", "CURRENT_DATE")
        sql = sql.replace("DATETIME('now')", "NOW()")
        return sql


# ── MySQL Adapter ────────────────────────────────────────────────────────────

class MySQLDialectAdapter(BaseDialectAdapter):
    @property
    def dialect_name(self) -> str:
        return "mysql"

    @property
    def date_functions(self) -> dict[str, str]:
        return {
            "current_date":       "CURDATE()",
            "current_timestamp":  "NOW()",
            "year":               "YEAR(col)",
            "month":              "MONTH(col)",
            "day":                "DAY(col)",
            "date_trunc_month":   "DATE_FORMAT(col, '%Y-%m')",
            "date_trunc_year":    "YEAR(col)",
            "days_ago":           "DATE_SUB(CURDATE(), INTERVAL N DAY)",
            "months_ago":         "DATE_SUB(CURDATE(), INTERVAL N MONTH)",
            "format_date":        "DATE_FORMAT(col, '%Y-%m-%d')",
        }

    @property
    def string_functions(self) -> dict[str, str]:
        return {
            "ilike":   "LIKE",             # MySQL LIKE is case-insensitive by default
            "concat":  "CONCAT(col1, col2)",
            "length":  "LENGTH(col)",
            "upper":   "UPPER(col)",
            "lower":   "LOWER(col)",
            "regexp":  "col REGEXP 'pattern'",
        }

    @property
    def limit_syntax(self) -> str:
        return "LIMIT n"

    @property
    def prompt_notes(self) -> str:
        return """
MySQL-Specific Syntax Rules:
- Use YEAR(col), MONTH(col), DAY(col) to extract date parts
- Date arithmetic: DATE_SUB(CURDATE(), INTERVAL 30 DAY), DATE_ADD()
- Current date: CURDATE(), current timestamp: NOW()
- LIKE is case-insensitive by default for most collations
- Concatenation: use CONCAT(a, b) — NOT the || operator
- Boolean columns store 1/0 (TINYINT), use TRUE/FALSE in comparisons
- Use DATE_FORMAT(col, '%Y-%m') for date grouping by month
- LIMIT n for row limiting (not TOP)
- Backtick-quote reserved words: `status`, `order`, `name`
- Use GROUP_CONCAT() instead of STRING_AGG()
- Avoid reserved words as aliases without quoting
"""

    @property
    def few_shot_overrides(self) -> dict[str, str]:
        return {
            "revenue_by_month": (
                "SELECT DATE_FORMAT(o.created_at, '%Y-%m') AS month, "
                "ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent/100.0)), 2) AS revenue "
                "FROM orders o JOIN order_items oi ON o.id = oi.order_id "
                "WHERE o.`status` = 'delivered' "
                "GROUP BY DATE_FORMAT(o.created_at, '%Y-%m') "
                "ORDER BY month;"
            ),
            "products_launched_last_6_months": (
                "SELECT p.sku, p.`name`, p.launch_date, p.base_price "
                "FROM products p "
                "WHERE p.launch_date >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH) AND p.is_active = 1 "
                "ORDER BY p.launch_date DESC;"
            ),
        }

    def adapt_sql(self, sql: str) -> str:
        # Convert common SQLite-isms to MySQL
        sql = sql.replace("strftime('%Y', ", "YEAR(")
        sql = sql.replace("strftime('%m', ", "MONTH(")
        sql = sql.replace("strftime('%Y-%m', ", "DATE_FORMAT(")
        sql = sql.replace("DATE('now')", "CURDATE()")
        sql = sql.replace("DATETIME('now')", "NOW()")
        sql = sql.replace(" || ", ", ")  # crude concat fix
        return sql


# ── Registry ─────────────────────────────────────────────────────────────────

DIALECT_REGISTRY: dict[str, BaseDialectAdapter] = {
    "sqlite":     SQLiteDialectAdapter(),
    "postgresql": PostgreSQLDialectAdapter(),
    "mysql":      MySQLDialectAdapter(),
}


def get_dialect(name: str) -> BaseDialectAdapter:
    adapter = DIALECT_REGISTRY.get(name.lower())
    if adapter is None:
        supported = list(DIALECT_REGISTRY.keys())
        raise ValueError(f"Unknown dialect '{name}'. Supported: {supported}")
    return adapter
