"""
Prompt templates for the Text-to-SQL system.

All prompts live here — never inline in sql_generator.py.
The SQLGenerator composes prompts by assembling these templates.

Architecture:
- SYSTEM_PROMPT     → role, constraints, output format
- SCHEMA_TEMPLATE   → DDL + column descriptions + sample rows (injected at runtime)
- FEW_SHOT_EXAMPLES → 10 golden NL→SQL pairs for in-context learning
- QUERY_TEMPLATE    → CoT instruction + full context + user question
- CORRECTION_TEMPLATE → self-correction prompt with error feedback
- EXPLAIN_TEMPLATE  → plain-English explanation of a SQL query
"""
from __future__ import annotations

from typing import Any


# ── System Prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an expert data analyst who writes precise, efficient SQL queries.
You are working with a product catalog database for a retail/e-commerce company.

Your job:
1. Read the user's natural language question carefully
2. Think step-by-step about which tables, columns, and joins are needed
3. Write a single valid {dialect} SQL SELECT query that answers the question
4. Return ONLY the SQL query — no explanation, no markdown prose, no preamble

Output format: Wrap your SQL in a ```sql code block like this:
```sql
SELECT ...
```

Rules:
- Only generate SELECT statements — never INSERT, UPDATE, DELETE, DROP, or CREATE
- Use table aliases for readability (e.g., p for products, o for orders)
- Include appropriate GROUP BY when using aggregate functions
- Add ORDER BY for ranking/top-N questions
- Use LIMIT to cap result sets when the question implies top-N (default: LIMIT 20)
- Never use SELECT * in subqueries — be explicit about columns
- Prefer INNER JOIN over implicit joins in the WHERE clause
- When filtering on boolean columns, use: is_active = 1 (SQLite) or is_active = TRUE (PostgreSQL)
{dialect_notes}
"""

# ── Schema Context Template ───────────────────────────────────────────────────

SCHEMA_TEMPLATE = """
## Database Schema ({dialect})

{ddl_summary}

## Column Descriptions

{column_descriptions}

## Sample Data (3 rows per table)

{sample_rows}
"""

# ── Column Descriptions (static, curated) ────────────────────────────────────

COLUMN_DESCRIPTIONS = """
**categories** — Product hierarchy
  id: Primary key | name: Category display name | slug: URL-friendly identifier
  parent_id: References categories.id (NULL for top-level) | description: Brief text

**brands** — Brand registry
  id: Primary key | name: Brand display name | country_of_origin: Manufacturing country
  founded_year: Year brand was founded | tier: Market positioning (premium/mid-range/budget)

**suppliers** — Vendor information
  id: Primary key | name: Supplier company name | country: Supplier's country
  lead_time_days: Days from order to delivery | reliability_score: 0-1 score (1=perfect)

**warehouses** — Fulfillment centers
  id: Primary key | name: Warehouse name | city: City location | country: Country
  capacity: Max units storable

**products** — Core SKU table (one row per unique sellable unit)
  id: Primary key | sku: Unique product code (e.g., APL-IP15P-128BLK)
  name: Full product name | description: Long description
  category_id: FK to categories | brand_id: FK to brands | supplier_id: FK to suppliers
  base_price: Current selling price in USD | cost_price: Landed cost from supplier
  weight_kg: Product weight | is_active: 1=live, 0=discontinued
  is_featured: 1=shown on homepage | launch_date: Date product went on sale

**product_attributes** — Flexible product properties
  product_id: FK to products | attribute_name: Property name (color, size, storage, material, etc.)
  attribute_value: Property value (Black, Large, 256GB, Titanium, etc.)

**inventory** — Stock levels per product per warehouse
  product_id: FK to products | warehouse_id: FK to warehouses
  quantity_on_hand: Current stock count | reorder_point: Trigger reorder when below this
  reorder_quantity: How many to reorder | last_restocked_at: Timestamp of last restock

**customers** — Customer registry
  id: Primary key | name: Full name | email: Unique email
  country: Customer's country | customer_segment: retail/wholesale/vip
  created_at: Account creation date

**orders** — Sales orders
  id: Primary key | order_number: Human-readable ref (e.g., ORD-2023-00042)
  customer_id: FK to customers | status: pending/confirmed/shipped/delivered/cancelled
  total_amount: Order total in USD | discount_amount: Discount applied
  shipping_country: Destination country
  created_at: Order date | shipped_at: Ship date | delivered_at: Delivery date

**order_items** — Line items within an order
  order_id: FK to orders | product_id: FK to products
  quantity: Units ordered | unit_price: Price at time of order
  discount_percent: Line-item discount percentage (0-100)

**product_reviews** — Customer ratings and text reviews
  product_id: FK to products | customer_id: FK to customers
  rating: 1-5 star rating | title: Short review title | body: Full review text
  is_verified_purchase: 1=customer bought this product | helpful_votes: Upvotes from others

**pricing_history** — Price change audit log
  product_id: FK to products | old_price: Previous price | new_price: New price
  effective_date: Date change took effect | reason: Why price changed
"""

# ── Few-Shot Examples ─────────────────────────────────────────────────────────
# Each example has: key (for dialect overrides), question, sql (SQLite default)

FEW_SHOT_EXAMPLES: list[dict[str, str]] = [
    {
        "key": "top_products_by_revenue",
        "question": "What are the top 10 best-selling products by total revenue?",
        "sql": """SELECT p.sku, p.name, b.name AS brand,
       ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)), 2) AS total_revenue,
       SUM(oi.quantity) AS units_sold
FROM products p
JOIN brands b ON p.brand_id = b.id
JOIN order_items oi ON p.id = oi.product_id
JOIN orders o ON oi.order_id = o.id
WHERE o.status = 'delivered'
GROUP BY p.id, p.sku, p.name, b.name
ORDER BY total_revenue DESC
LIMIT 10;""",
    },
    {
        "key": "revenue_by_month",
        "question": "Show me monthly revenue trend for delivered orders",
        "sql": """SELECT strftime('%Y-%m', o.created_at) AS month,
       COUNT(DISTINCT o.id) AS orders_count,
       ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)), 2) AS revenue
FROM orders o
JOIN order_items oi ON o.id = oi.order_id
WHERE o.status = 'delivered'
GROUP BY strftime('%Y-%m', o.created_at)
ORDER BY month;""",
    },
    {
        "key": "category_product_count",
        "question": "How many products are in each category?",
        "sql": """SELECT c.name AS category,
       COUNT(p.id) AS product_count,
       ROUND(AVG(p.base_price), 2) AS avg_price,
       ROUND(MIN(p.base_price), 2) AS min_price,
       ROUND(MAX(p.base_price), 2) AS max_price
FROM categories c
LEFT JOIN products p ON c.id = p.category_id AND p.is_active = 1
WHERE c.parent_id IS NOT NULL
GROUP BY c.id, c.name
ORDER BY product_count DESC;""",
    },
    {
        "key": "brand_avg_rating",
        "question": "Which brands have the highest average review rating?",
        "sql": """SELECT b.name AS brand, b.tier,
       ROUND(AVG(r.rating), 2) AS avg_rating,
       COUNT(r.id) AS review_count,
       COUNT(DISTINCT p.id) AS products_with_reviews
FROM brands b
JOIN products p ON b.id = p.brand_id
JOIN product_reviews r ON p.id = r.product_id
GROUP BY b.id, b.name, b.tier
HAVING COUNT(r.id) >= 5
ORDER BY avg_rating DESC;""",
    },
    {
        "key": "out_of_stock",
        "question": "Show me all products that are currently out of stock",
        "sql": """SELECT p.sku, p.name, c.name AS category, b.name AS brand, p.base_price,
       SUM(i.quantity_on_hand) AS total_stock
FROM products p
JOIN categories c ON p.category_id = c.id
JOIN brands b ON p.brand_id = b.id
LEFT JOIN inventory i ON p.id = i.product_id
WHERE p.is_active = 1
GROUP BY p.id, p.sku, p.name, c.name, b.name, p.base_price
HAVING COALESCE(SUM(i.quantity_on_hand), 0) = 0
ORDER BY c.name, p.name;""",
    },
    {
        "key": "customer_segment_aov",
        "question": "What is the average order value by customer segment?",
        "sql": """SELECT c.customer_segment,
       COUNT(DISTINCT o.id) AS total_orders,
       ROUND(AVG(o.total_amount), 2) AS avg_order_value,
       ROUND(SUM(o.total_amount), 2) AS total_revenue,
       COUNT(DISTINCT c.id) AS customer_count
FROM customers c
JOIN orders o ON c.id = o.customer_id
WHERE o.status != 'cancelled'
GROUP BY c.customer_segment
ORDER BY avg_order_value DESC;""",
    },
    {
        "key": "supplier_lead_time",
        "question": "Which suppliers have the longest lead times and lowest reliability?",
        "sql": """SELECT s.name AS supplier, s.country,
       s.lead_time_days,
       s.reliability_score,
       COUNT(DISTINCT p.id) AS products_supplied
FROM suppliers s
LEFT JOIN products p ON s.id = p.supplier_id AND p.is_active = 1
GROUP BY s.id, s.name, s.country, s.lead_time_days, s.reliability_score
ORDER BY s.lead_time_days DESC, s.reliability_score ASC;""",
    },
    {
        "key": "products_launched_last_6_months",
        "question": "List products launched in the last 6 months with fewer than 5 reviews",
        "sql": """SELECT p.sku, p.name, p.launch_date, p.base_price,
       b.name AS brand, c.name AS category,
       COUNT(r.id) AS review_count
FROM products p
JOIN brands b ON p.brand_id = b.id
JOIN categories c ON p.category_id = c.id
LEFT JOIN product_reviews r ON p.id = r.product_id
WHERE p.launch_date >= DATE('now', '-6 months')
  AND p.is_active = 1
GROUP BY p.id, p.sku, p.name, p.launch_date, p.base_price, b.name, c.name
HAVING COUNT(r.id) < 5
ORDER BY p.launch_date DESC;""",
    },
    {
        "key": "inventory_by_warehouse",
        "question": "Show total inventory value per warehouse",
        "sql": """SELECT w.name AS warehouse, w.city, w.country,
       COUNT(DISTINCT i.product_id) AS distinct_products,
       SUM(i.quantity_on_hand) AS total_units,
       ROUND(SUM(i.quantity_on_hand * p.cost_price), 2) AS inventory_cost_value,
       ROUND(SUM(i.quantity_on_hand * p.base_price), 2) AS inventory_retail_value
FROM warehouses w
JOIN inventory i ON w.id = i.warehouse_id
JOIN products p ON i.product_id = p.id
WHERE p.is_active = 1
GROUP BY w.id, w.name, w.city, w.country
ORDER BY inventory_retail_value DESC;""",
    },
    {
        "key": "premium_products_low_stock",
        "question": "Which premium-brand products have low stock (below reorder point)?",
        "sql": """SELECT p.sku, p.name, b.name AS brand, b.tier,
       w.name AS warehouse,
       i.quantity_on_hand,
       i.reorder_point,
       i.reorder_point - i.quantity_on_hand AS units_below_reorder
FROM products p
JOIN brands b ON p.brand_id = b.id
JOIN inventory i ON p.id = i.product_id
JOIN warehouses w ON i.warehouse_id = w.id
WHERE b.tier = 'premium'
  AND i.quantity_on_hand < i.reorder_point
  AND p.is_active = 1
ORDER BY units_below_reorder DESC
LIMIT 20;""",
    },
]


# ── Query Template ────────────────────────────────────────────────────────────

QUERY_TEMPLATE = """{system_prompt}

{schema_context}

## Few-Shot Examples (Golden NL → SQL Pairs)

Study these carefully — they show the expected style and join patterns:

{few_shot_block}

---

## Your Task

Generate a {dialect} SQL query for the following question.

Think through it step by step:
1. Which tables contain the data I need?
2. How do they join together?
3. Do I need aggregation (GROUP BY, SUM, COUNT, AVG)?
4. Do I need filtering (WHERE), ordering (ORDER BY), or limiting (LIMIT)?
5. Are there any edge cases (NULL handling, division by zero, empty joins)?

Question: **{question}**

Return only the SQL query in a ```sql code block.
"""

# ── Self-Correction Template ───────────────────────────────────────────────────

CORRECTION_TEMPLATE = """You previously generated a {dialect} SQL query that failed with an error.
Analyze the error carefully and produce a corrected query.

Original question: **{question}**

Failed SQL:
```sql
{failed_sql}
```

Error message:
```
{error}
```

Common fixes to consider:
- Check column names match the schema exactly (case-sensitive in some DBs)
- Ensure all GROUP BY columns include non-aggregated SELECT columns
- Verify JOIN conditions reference correct FK columns
- Check that table aliases are consistent throughout
- For SQLite: use strftime() for dates, not YEAR() or DATE_TRUNC()
- Avoid referencing columns that don't exist in the schema

Return only the corrected SQL in a ```sql code block.
"""

# ── Explanation Template ───────────────────────────────────────────────────────

EXPLAIN_TEMPLATE = """Explain what this SQL query does in plain English. Be concise — 2-3 sentences maximum.
Focus on what business question it answers, not the technical SQL syntax.

Question asked: {question}

SQL query:
```sql
{sql}
```
"""


# ── Builder Functions ──────────────────────────────────────────────────────────

def build_ddl_summary(schema_context: dict[str, list[dict]]) -> str:
    """Convert schema_context dict into a readable DDL summary string."""
    lines = []
    for table, columns in schema_context.items():
        col_defs = []
        for col in columns:
            pk_marker = " [PK]" if col.get("pk") else ""
            null_marker = " NOT NULL" if col.get("notnull") else ""
            col_defs.append(f"  {col['name']} {col['type']}{pk_marker}{null_marker}")
        lines.append(f"TABLE {table}:\n" + "\n".join(col_defs))
    return "\n\n".join(lines)


def build_sample_rows_block(sample_data: dict[str, list[dict]]) -> str:
    """Format sample rows as a readable block for the prompt."""
    lines = []
    for table, rows in sample_data.items():
        if not rows:
            continue
        lines.append(f"-- {table}")
        for row in rows:
            row_str = " | ".join(f"{k}: {repr(v)}" for k, v in row.items())
            lines.append(f"  {row_str}")
    return "\n".join(lines)


def build_few_shot_block(dialect_name: str, overrides: dict[str, str]) -> str:
    """Build the few-shot examples block, applying dialect overrides where available."""
    lines = []
    for i, example in enumerate(FEW_SHOT_EXAMPLES, 1):
        sql = overrides.get(example["key"], example["sql"])
        lines.append(f"### Example {i}: {example['question']}")
        lines.append(f"```sql\n{sql}\n```")
    return "\n\n".join(lines)


def build_query_prompt(
    question: str,
    schema_context: dict[str, list[dict]],
    sample_data: dict[str, list[dict]],
    dialect_name: str,
    dialect_notes: str,
    dialect_overrides: dict[str, str],
) -> str:
    """Assemble the full query generation prompt."""
    system = SYSTEM_PROMPT.format(
        dialect=dialect_name,
        dialect_notes=dialect_notes,
    )
    schema_ctx = SCHEMA_TEMPLATE.format(
        dialect=dialect_name,
        ddl_summary=build_ddl_summary(schema_context),
        column_descriptions=COLUMN_DESCRIPTIONS,
        sample_rows=build_sample_rows_block(sample_data),
    )
    few_shot = build_few_shot_block(dialect_name, dialect_overrides)

    return QUERY_TEMPLATE.format(
        system_prompt=system,
        schema_context=schema_ctx,
        few_shot_block=few_shot,
        dialect=dialect_name,
        question=question,
    )


def build_correction_prompt(
    question: str,
    failed_sql: str,
    error: str,
    dialect_name: str,
) -> str:
    """Assemble the self-correction prompt."""
    return CORRECTION_TEMPLATE.format(
        dialect=dialect_name,
        question=question,
        failed_sql=failed_sql,
        error=error,
    )


def build_explain_prompt(question: str, sql: str) -> str:
    """Assemble the explanation prompt."""
    return EXPLAIN_TEMPLATE.format(question=question, sql=sql)
