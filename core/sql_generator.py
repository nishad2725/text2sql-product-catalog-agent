"""
SQL Generator — the main orchestrator for the Text-to-SQL pipeline.

Flow:
  1. Load schema context once at init (DDL + column descriptions + sample rows)
  2. For each user question:
     a. Build prompt (system + schema + few-shot + CoT + question)
     b. Call OpenAI gpt-4o to generate SQL
     c. Execute against the database
     d. If execution fails: self-correct (re-prompt with error feedback), up to MAX_RETRIES
     e. Generate a plain-English explanation with gpt-4o-mini
     f. Return SQLGenerationResult

The self-correction loop is the key reliability mechanism — it turns a fragile
one-shot system into a resilient agentic loop.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from openai import OpenAI

from core.config import get_settings
from core.prompts import (
    build_correction_prompt,
    build_explain_prompt,
    build_query_prompt,
)
from core.query_executor import QueryExecutor, QueryResult, extract_sql
from database.connection import get_schema_context, get_sample_rows, get_table_names
from skills.db_dialects import get_dialect

logger = logging.getLogger(__name__)


@dataclass
class SQLGenerationResult:
    question: str
    sql: str                         # Final SQL (last attempt)
    query_result: QueryResult        # Execution result
    explanation: str                 # Plain-English explanation
    attempts: int                    # How many generation attempts (1 = first try worked)
    success: bool                    # True if a valid result was returned
    errors: list[str] = field(default_factory=list)  # Errors from failed attempts


class SQLGenerator:
    """
    Orchestrates natural-language-to-SQL generation with agentic self-correction.

    Usage:
        generator = SQLGenerator()
        result = generator.generate("top 5 products by revenue")
        print(result.sql)
        print(result.query_result.dataframe)
    """

    def __init__(self) -> None:
        settings = get_settings()
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.model_simple = settings.openai_model_simple
        self.max_retries = settings.max_retries
        self.db_path = settings.database_path
        self.dialect_name = settings.db_dialect

        self.dialect = get_dialect(self.dialect_name)
        self.executor = QueryExecutor(self.db_path, max_rows=settings.max_result_rows)

        # Load schema context once — expensive, cache it
        self._schema_context: dict | None = None
        self._sample_data: dict | None = None

    # ── Schema Context ──────────────────────────────────────────────────────

    def _load_schema_context(self) -> tuple[dict, dict]:
        if self._schema_context is None:
            self._schema_context = get_schema_context()
            self._sample_data = {
                table: get_sample_rows(table, n=3)
                for table in get_table_names()
            }
            logger.info("Schema context loaded: %d tables", len(self._schema_context))
        return self._schema_context, self._sample_data

    def refresh_schema(self) -> None:
        """Force reload of schema context (call after DB migrations)."""
        self._schema_context = None
        self._sample_data = None
        self._load_schema_context()

    # ── Generation ─────────────────────────────────────────────────────────

    def generate(self, question: str) -> SQLGenerationResult:
        """
        Main entry point: translate a natural language question to SQL, execute it,
        and return the result with explanation.
        """
        schema_ctx, sample_data = self._load_schema_context()
        errors: list[str] = []
        sql = ""
        query_result: QueryResult | None = None

        # ── First attempt ─────────────────────────────────────────────────
        try:
            sql = self._call_llm_generate(question, schema_ctx, sample_data)
            query_result = self.executor.execute(sql)
        except Exception as exc:
            logger.error("Initial generation failed: %s", exc)
            errors.append(str(exc))
            if query_result is None:
                import pandas as pd
                from core.query_executor import QueryResult as QR
                query_result = QR(
                    sql=sql, dataframe=pd.DataFrame(), columns=[],
                    row_count=0, execution_time_ms=0, success=False, error=str(exc)
                )

        # ── Self-correction loop ──────────────────────────────────────────
        attempt = 1
        while not query_result.success and attempt <= self.max_retries:
            error_msg = query_result.error or "Unknown error"
            errors.append(error_msg)
            logger.info(
                "Attempt %d/%d failed (%s). Self-correcting...",
                attempt, self.max_retries, error_msg[:80],
            )
            try:
                sql = self._call_llm_correct(question, sql, error_msg)
                query_result = self.executor.execute(sql)
            except Exception as exc:
                logger.error("Self-correction attempt %d failed: %s", attempt, exc)
                errors.append(str(exc))
            attempt += 1

        # ── Explanation ───────────────────────────────────────────────────
        explanation = ""
        if query_result.success and sql:
            try:
                explanation = self._call_llm_explain(question, sql)
            except Exception as exc:
                logger.warning("Explanation generation failed: %s", exc)
                explanation = "Could not generate explanation."

        return SQLGenerationResult(
            question=question,
            sql=sql,
            query_result=query_result,
            explanation=explanation,
            attempts=attempt - 1 if not query_result.success else attempt - 1,
            success=query_result.success,
            errors=errors,
        )

    # ── LLM Calls ──────────────────────────────────────────────────────────

    def _call_llm_generate(
        self,
        question: str,
        schema_ctx: dict,
        sample_data: dict,
    ) -> str:
        """Call gpt-4o to generate SQL from natural language."""
        prompt = build_query_prompt(
            question=question,
            schema_context=schema_ctx,
            sample_data=sample_data,
            dialect_name=self.dialect_name,
            dialect_notes=self.dialect.prompt_notes,
            dialect_overrides=self.dialect.few_shot_overrides,
        )
        logger.debug("Sending generation prompt (%d chars)", len(prompt))

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=2048,
        )
        raw = response.choices[0].message.content or ""
        sql = extract_sql(raw)
        logger.info("Generated SQL (%d chars): %s", len(sql), sql[:100])
        return sql

    def _call_llm_correct(
        self,
        question: str,
        failed_sql: str,
        error: str,
    ) -> str:
        """Call gpt-4o to self-correct a failed SQL query."""
        prompt = build_correction_prompt(
            question=question,
            failed_sql=failed_sql,
            error=error,
            dialect_name=self.dialect_name,
        )
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=2048,
        )
        raw = response.choices[0].message.content or ""
        sql = extract_sql(raw)
        logger.info("Corrected SQL: %s", sql[:100])
        return sql

    def _call_llm_explain(self, question: str, sql: str) -> str:
        """Call gpt-4o-mini to generate a plain-English explanation."""
        prompt = build_explain_prompt(question=question, sql=sql)
        response = self.client.chat.completions.create(
            model=self.model_simple,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=256,
        )
        return (response.choices[0].message.content or "").strip()

    # ── Schema Inspection (for UI sidebar) ──────────────────────────────────

    def get_schema_for_ui(self) -> dict[str, list[dict]]:
        """Return schema context dict for the Streamlit sidebar schema explorer."""
        ctx, _ = self._load_schema_context()
        return ctx
