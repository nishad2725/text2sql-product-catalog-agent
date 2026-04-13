# text2sql-product-catalog-agent

Natural Language → SQL agent for a rich Product Catalog database.  
Ask plain-English questions, get SQL + results instantly. Powered by **OpenAI GPT-4o** with an agentic self-correction loop.

---

## Workflow Architecture

```mermaid
flowchart TD
    A([User — Plain English Question]) --> B

    subgraph UI ["🖥️  Streamlit UI  (app.py)"]
        B[Text Input]
        J[Display:\nSQL · Explanation · Results Table]
    end

    B --> C

    subgraph GEN ["🧠  SQL Generator  (core/sql_generator.py)"]
        C[Prompt Builder] --> D
        C --> |Injects: DDL + Column Descriptions\n+ Sample Rows + 10 Few-Shot Examples| D
        D["OpenAI GPT-4o\n(temperature=0)"] --> E[Extract SQL]
    end

    subgraph EXEC ["⚙️  Query Executor  (core/query_executor.py)"]
        E --> F{Validate\nSELECT only?}
        F -- blocked --> ERR([Permission Error])
        F -- allowed --> G[Run against SQLite]
        G --> H{Success?}
    end

    subgraph LOOP ["🔄  Self-Correction Loop  (max 3 retries)"]
        H -- Error --> I["Re-prompt GPT-4o\nwith: question + failed SQL + error"]
        I --> G
    end

    H -- Success --> K["GPT-4o-mini\nGenerate plain-English explanation"]
    K --> J

    subgraph DB ["🗄️  Product Catalog Database  (SQLite)"]
        L[(categories)]
        M[(brands)]
        N[(suppliers)]
        O[(warehouses)]
        P[(products / SKUs)]
        Q[(inventory)]
        R[(customers)]
        S[(orders)]
        T[(order_items)]
        U[(product_reviews)]
        V[(pricing_history)]
        W[(product_attributes)]
    end

    G <--> DB

    subgraph SKILLS ["🔧  Dialect Skills  (skills/db_dialects.py)"]
        X[SQLite Adapter]
        Y[PostgreSQL Adapter]
        Z[MySQL Adapter]
    end

    C --> |Dialect-specific\nprompt notes + few-shot overrides| SKILLS
```

---

## Key Features

| Feature | Detail |
|---------|--------|
| **Schema-aware prompting** | Full DDL + column descriptions + sample rows injected into every prompt |
| **10 few-shot examples** | Golden NL→SQL pairs covering joins, aggregations, date filters, and ranking |
| **Chain-of-thought reasoning** | LLM instructed to reason step-by-step before writing SQL |
| **Agentic self-correction** | Failed queries re-fed to GPT-4o with the error — auto-retries up to 3× |
| **SELECT-only guardrail** | All DML/DDL blocked before execution — no data can be modified |
| **Multi-dialect skills** | Swap between SQLite / PostgreSQL / MySQL via one env variable |
| **Plain-English explanation** | GPT-4o-mini summarises what each query does in 2–3 sentences |
| **Query history** | Last 10 queries persisted in session with one-click re-run |
| **CSV download** | Any result set exportable with a single click |

---

## Database Schema — 12 Tables, 113 Products

```
┌─────────────────────┐     ┌──────────────┐     ┌──────────────┐     ┌───────────┐
│     categories      │     │    brands    │     │  suppliers   │     │warehouses │
│  (self-join parent) │     │ tier/country │     │ lead_time    │     │ city/cap  │
└──────────┬──────────┘     └──────┬───────┘     └──────┬───────┘     └─────┬─────┘
           │                       │                     │                   │
           └───────────────────────┼─────────────────────┘                   │
                                   ▼                                         │
                        ┌─────────────────────┐                              │
                        │       products       │◄─────────────────────────────┘
                        │  sku · name · price  │
                        └──┬──────┬────────┬───┘
                           │      │        │
              ┌────────────┘      │        └──────────────────┐
              ▼                   ▼                           ▼
     ┌──────────────┐   ┌──────────────────┐       ┌──────────────────┐
     │  inventory   │   │product_attributes│       │ pricing_history  │
     │ qty/reorder  │   │   key / value    │       │  old→new price   │
     └──────────────┘   └──────────────────┘       └──────────────────┘

     ┌───────────┐      ┌─────────────────┐      ┌──────────────────┐
     │ customers │─────►│     orders      │─────►│   order_items    │
     │ segment   │      │ status · dates  │      │ qty · unit_price │
     └─────┬─────┘      └─────────────────┘      └──────────────────┘
           │
           └──────────────────────────────────────►
                               product_reviews
                           rating · title · body
```

**Seeded data:** 17 brands · 14 categories · 8 suppliers · 5 warehouses ·
113 SKUs · 30 customers · 300 orders · 878 order items · 400 reviews · 133 price changes

---

## Project Structure

```
text2sql-product-catalog-agent/
├── CLAUDE.md                  ← Project conventions & architecture
├── .env.example               ← Environment variable template
├── requirements.txt
├── app.py                     ← Streamlit UI entry point
├── database/
│   ├── schema.sql             ← 12-table DDL (source of truth)
│   ├── connection.py          ← DB context manager + schema inspection
│   └── seed_data.py           ← 113 SKUs + full catalog data generator
├── core/
│   ├── config.py              ← Pydantic Settings (reads .env)
│   ├── prompts.py             ← All prompt templates + 10 few-shot examples
│   ├── sql_generator.py       ← GPT-4o orchestrator + self-correction loop
│   └── query_executor.py      ← Safe SELECT-only SQL execution
├── skills/
│   └── db_dialects.py         ← SQLite / PostgreSQL / MySQL adapters
└── scripts/
    └── init_db.py             ← One-time database setup
```

---

## Quick Start

```bash
# 1. Clone
git clone https://github.com/nishad2725/text2sql-product-catalog-agent.git
cd text2sql-product-catalog-agent

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 5. Initialize the database (creates schema + seeds 113 products)
python scripts/init_db.py

# 6. Launch the app
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes | — | Your OpenAI API key |
| `OPENAI_MODEL` | No | `gpt-4o` | Model for SQL generation |
| `OPENAI_MODEL_SIMPLE` | No | `gpt-4o-mini` | Model for explanations |
| `DATABASE_PATH` | No | `./data/product_catalog.db` | SQLite file path |
| `DB_DIALECT` | No | `sqlite` | `sqlite` \| `postgresql` \| `mysql` |
| `MAX_RETRIES` | No | `3` | Self-correction retry limit |
| `MAX_RESULT_ROWS` | No | `500` | Max rows returned to UI |

---

## Example Questions

```
# Sales Analytics
"What are the top 10 best-selling products by revenue this year?"
"Show monthly revenue trend for delivered orders"
"Which brands had the highest sales in 2024 vs 2025?"

# Inventory
"Show all out-of-stock products by category"
"Which premium-brand products are below their reorder point?"
"Show total inventory cost value vs retail value per warehouse"

# Customer Insights
"What is the average order value by customer segment?"
"Top 5 customers by total lifetime spend"
"What percentage of orders were cancelled by country?"

# Product Discovery
"Which brands have the highest average review rating?"
"List products launched in the last 6 months with fewer than 5 reviews"
"Products with the biggest price drops in pricing history"
```

---

## Adding a New SQL Dialect

1. Open [skills/db_dialects.py](skills/db_dialects.py) and create a class extending `BaseDialectAdapter`
2. Override `dialect_name`, `date_functions`, `prompt_notes`, `few_shot_overrides`, `adapt_sql()`
3. Register it in `DIALECT_REGISTRY` at the bottom of the file
4. Set `DB_DIALECT=your_dialect` in `.env`

---

## Re-seeding the Database

```bash
python scripts/init_db.py --reset
```

---

Built with Python · OpenAI GPT-4o · Streamlit · SQLite · Pydantic v2
