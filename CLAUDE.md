# Product Catalog Text-to-SQL — CLAUDE.md

This file defines the project conventions, architecture, coding standards, and
guidelines for this OpenAI-powered Text-to-SQL assistant over a rich Product Catalog database.

---

## Project Overview

A production-grade natural language to SQL system for querying a product catalog database.
Users type plain English questions; the system generates valid SQL, executes it, self-corrects
on failure (agentic loop), and returns structured results — all visualized in a Streamlit UI.

**Core capabilities:**
- Schema-aware SQL generation with Chain-of-Thought reasoning
- Few-shot examples embedded in prompts for domain-specific accuracy
- Agentic self-correction: failed queries are re-fed to the LLM with the error for retry
- Multi-dialect SQL support via swappable skill adapters (SQLite, PostgreSQL, MySQL)
- Streamlit UI showing natural language → SQL → results in a single view

**Database:** SQLite (default) with a 12-table Product Catalog schema covering
products, SKUs, brands, suppliers, inventory, orders, customers, and reviews.

---

## Architecture

```
app.py (Streamlit UI)
    │
    ▼
core/sql_generator.py          ← Orchestrates the full NL→SQL→Execute→Correct loop
    ├── core/prompts.py        ← Schema-aware prompts, CoT instructions, few-shot examples
    ├── core/query_executor.py ← Safe SQL execution, result formatting
    └── skills/db_dialects.py  ← Dialect-specific syntax (SQLite / PostgreSQL / MySQL)
         │
         ▼
database/connection.py         ← Single DB connection context manager
database/schema.sql            ← Canonical DDL (source of truth)
database/seed_data.py          ← 100+ SKUs + full catalog data generation
```

### SQL Generation Flow

1. **Schema Context** — DDL + column descriptions + sample rows loaded once at startup
2. **Prompt Build** — System prompt + schema context + few-shot pairs + CoT instruction + user question
3. **LLM Call** — OpenAI `gpt-4o` generates SQL (temperature=0 for determinism)
4. **Execution** — Query runs against SQLite; only `SELECT` statements allowed
5. **Self-Correction** — If execution fails, error + original question + failed SQL → LLM for retry (max 3 attempts)
6. **Explanation** — `gpt-4o-mini` generates a plain-English explanation of what the query does

---

## Project Structure

```
Text-to-SQL/
├── CLAUDE.md
├── .env                       # Never committed — contains secrets
├── .env.example               # Template committed to version control
├── requirements.txt
├── app.py                     # Streamlit entry point
├── database/
│   ├── __init__.py
│   ├── connection.py          # get_connection() context manager
│   ├── schema.sql             # DDL: all 12 tables
│   └── seed_data.py           # generate_and_seed() — idempotent
├── core/
│   ├── __init__.py
│   ├── config.py              # Pydantic Settings — reads from .env
│   ├── prompts.py             # All prompt templates and few-shot examples
│   ├── sql_generator.py       # SQLGenerator class — main orchestrator
│   └── query_executor.py      # QueryExecutor class — safe execution
├── skills/
│   ├── __init__.py
│   └── db_dialects.py         # DialectAdapter per DB type
└── scripts/
    └── init_db.py             # python scripts/init_db.py — one-time setup
```

---

## Database Schema (12 Tables)

| Table               | Purpose                                      |
|---------------------|----------------------------------------------|
| `categories`        | Product hierarchy (parent/child)             |
| `brands`            | Brand metadata (country, tier, founded year) |
| `suppliers`         | Supplier details, lead time, reliability     |
| `warehouses`        | Fulfillment locations                        |
| `products`          | Core product/SKU table (120 rows seeded)     |
| `product_attributes`| Flexible key-value attributes per product    |
| `inventory`         | Stock levels per product per warehouse       |
| `customers`         | 30 seeded customers across multiple regions  |
| `orders`            | 300 seeded orders (2022–2024)                |
| `order_items`       | Line items per order                         |
| `product_reviews`   | Ratings + text reviews (400 seeded)          |
| `pricing_history`   | Price change log per product                 |

---

## Coding Standards

### Python
- Python 3.11+
- Type hints on all functions and class attributes
- Pydantic v2 for all settings (`core/config.py`)
- All DB access through `database/connection.py` — never raw `sqlite3` calls elsewhere
- Environment variables only through `core/config.py` Settings — never `os.environ` directly
- No `print()` in production code — use `logging` module
- `SELECT`-only guardrail enforced in `core/query_executor.py` before any execution

### SQL Safety
- Only `SELECT` statements are permitted at the query execution layer
- Queries are validated before execution — any DML/DDL raises `PermissionError`
- Parameters are not user-injectable (LLM generates the full query, not parameterized)

### Prompting Standards
- All prompts live in `core/prompts.py` — never inline in generator code
- System prompt must always include: dialect, DDL, column descriptions, sample rows, few-shot examples
- Self-correction prompt must always include: original question + failed SQL + error message
- Temperature = 0 for SQL generation (determinism), 0.3 for explanations

---

## Skills: SQL Dialect Adapters (`skills/db_dialects.py`)

Each dialect adapter provides:
- `dialect_name` — identifier string (`"sqlite"`, `"postgresql"`, `"mysql"`)
- `date_functions` — dict of common date operations in that dialect
- `prompt_notes` — string injected into the system prompt with dialect-specific gotchas
- `few_shot_overrides` — dict of question keys → dialect-specific SQL alternatives
- `adapt_sql(sql: str) -> str` — post-process generated SQL for dialect compatibility

**When to add a new dialect:**
1. Add a new class in `skills/db_dialects.py` extending `BaseDialectAdapter`
2. Register it in `DIALECT_REGISTRY` at the bottom of the file
3. Add dialect-specific few-shot examples if date/string syntax differs significantly
4. Update `.env.example` with the new dialect identifier

---

## Environment Variables

| Variable               | Required | Default        | Description                                  |
|------------------------|----------|----------------|----------------------------------------------|
| `OPENAI_API_KEY`       | Yes      | —              | OpenAI API key                               |
| `OPENAI_MODEL`         | No       | `gpt-4o`       | Model for SQL generation                     |
| `OPENAI_MODEL_SIMPLE`  | No       | `gpt-4o-mini`  | Model for explanations                       |
| `DATABASE_PATH`        | No       | `./data/product_catalog.db` | SQLite DB file path            |
| `DB_DIALECT`           | No       | `sqlite`       | Active dialect: `sqlite`, `postgresql`, `mysql` |
| `MAX_RETRIES`          | No       | `3`            | Self-correction retry limit                  |
| `MAX_RESULT_ROWS`      | No       | `500`          | Max rows returned to UI                      |
| `LOG_LEVEL`            | No       | `INFO`         | Python logging level                         |

---

## Running the Project

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 3. Initialize the database (creates schema + seeds 100+ products)
python scripts/init_db.py

# 4. Launch the Streamlit app
streamlit run app.py
```

---

## Adding a New SQL Dialect

1. In `skills/db_dialects.py`, create `class MySQLDialectAdapter(BaseDialectAdapter)`
2. Override `dialect_name`, `date_functions`, `prompt_notes`, `few_shot_overrides`, `adapt_sql()`
3. Register: `DIALECT_REGISTRY["mysql"] = MySQLDialectAdapter()`
4. Test with a few representative queries from the UI

## Re-seeding the Database

```bash
# Drop and recreate the database with fresh seed data
python scripts/init_db.py --reset
```

## Example Questions the System Can Answer

- "What are the top 10 best-selling products by revenue this year?"
- "Which brands have the highest average review rating?"
- "Show me all out-of-stock products by category"
- "What is the average order value by customer segment?"
- "Which suppliers have the longest lead times?"
- "List products launched in the last 6 months with fewer than 5 reviews"
- "What percentage of orders were delivered on time?"
- "Show revenue trend by month for the Electronics category"
