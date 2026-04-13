"""
Product Catalog SQL Assistant — Streamlit UI

Three-panel layout:
  Left sidebar  → DB info, schema explorer, example queries
  Main center   → Natural language input → SQL → Results
  Right column  → Query history (last 10 queries in session)
"""
from __future__ import annotations

import logging
from datetime import datetime

import pandas as pd
import streamlit as st

# ── Page config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="Product Catalog SQL Assistant",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

logger = logging.getLogger(__name__)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
.attempt-badge {
    background: #fff3cd;
    border-radius: 4px;
    padding: 0.2rem 0.5rem;
    font-size: 0.8rem;
    color: #856404;
}
</style>
""",
    unsafe_allow_html=True,
)


# ── Session State Initialization ──────────────────────────────────────────────

def _init_session() -> None:
    if "history" not in st.session_state:
        st.session_state.history = []
    if "last_result" not in st.session_state:
        st.session_state.last_result = None


# ── Generator Loader ──────────────────────────────────────────────────────────

@st.cache_resource(show_spinner="Loading schema context...")
def load_generator():
    """Load the SQLGenerator once per session (cached by Streamlit)."""
    from core.sql_generator import SQLGenerator
    gen = SQLGenerator()
    gen._load_schema_context()
    return gen


# ── Sidebar ───────────────────────────────────────────────────────────────────

def render_sidebar(generator) -> None:
    with st.sidebar:
        st.title("🛒 Product Catalog")
        st.caption("AI-powered SQL assistant")

        st.divider()
        st.subheader("Database")

        from database.connection import get_row_counts
        from core.config import get_settings
        settings = get_settings()

        counts = get_row_counts()
        total_rows = sum(counts.values())
        col1, col2 = st.columns(2)
        col1.metric("Tables", len(counts))
        col2.metric("Total Rows", f"{total_rows:,}")

        st.caption(f"Dialect: **{settings.db_dialect.upper()}**")
        st.caption(f"Model: **{settings.openai_model}**")

        # ── Schema Explorer ────────────────────────────────────────────────
        st.divider()
        st.subheader("Schema Explorer")

        schema = generator.get_schema_for_ui()
        for table_name, columns in sorted(schema.items()):
            row_count = counts.get(table_name, 0)
            with st.expander(f"**{table_name}** ({row_count:,} rows)"):
                col_data = []
                for col in columns:
                    pk = " [PK]" if col.get("pk") else ""
                    nn = " NOT NULL" if col.get("notnull") else ""
                    col_data.append({
                        "Column": col["name"],
                        "Type": col["type"] + pk + nn,
                    })
                st.dataframe(
                    pd.DataFrame(col_data),
                    use_container_width=True,
                    hide_index=True,
                )

        # ── Example Questions ──────────────────────────────────────────────
        st.divider()
        st.subheader("Example Questions")
        st.caption("Click to load into the query box")

        examples = [
            "What are the top 10 best-selling products by revenue?",
            "Which brands have the highest average review rating?",
            "Show all out-of-stock products by category",
            "What is the average order value by customer segment?",
            "Monthly revenue trend for delivered orders",
            "Which suppliers have the longest lead times?",
            "List products launched in the last 6 months with fewer than 5 reviews",
            "Show total inventory value per warehouse",
            "Which premium-brand products are below their reorder point?",
            "What percentage of orders were cancelled by country?",
            "Top 5 customers by total spend",
            "Products with the biggest price drops in pricing history",
            "Show revenue breakdown by brand and category",
            "Which categories have the highest average product rating?",
        ]

        for example in examples:
            if st.button(example, use_container_width=True, key=f"ex_{example[:25]}"):
                st.session_state["prefill_question"] = example
                st.rerun()


# ── Results Panel ─────────────────────────────────────────────────────────────

def render_result(result) -> None:
    qr = result.query_result

    # Status row
    col1, col2, col3, col4 = st.columns([1, 1, 1, 2])
    col1.metric("Status", "Success" if result.success else "Failed")
    col2.metric("Rows", f"{qr.row_count:,}" + (" +" if qr.truncated else ""))
    col3.metric("Time", f"{qr.execution_time_ms:.1f} ms")
    if result.attempts > 1:
        col4.markdown(
            f"<span class='attempt-badge'>Auto-corrected after "
            f"{result.attempts - 1} {'retry' if result.attempts == 2 else 'retries'}</span>",
            unsafe_allow_html=True,
        )

    # Generated SQL
    st.subheader("Generated SQL")
    st.code(result.sql, language="sql")

    if result.explanation:
        st.info(f"**What this query does:** {result.explanation}")

    if not result.success:
        st.error(f"**Final error:** {qr.error}")
        if result.errors:
            with st.expander("All errors (retry trace)"):
                for i, err in enumerate(result.errors, 1):
                    st.markdown(f"**Attempt {i}:** `{err}`")
        return

    if qr.truncated:
        st.warning(
            f"Results truncated to the first {qr.row_count:,} rows. "
            "Refine your question to get fewer results."
        )

    # Results table
    if not qr.dataframe.empty:
        st.subheader(f"Results — {qr.row_count:,} rows")
        st.dataframe(qr.dataframe, use_container_width=True, hide_index=True)

        csv = qr.dataframe.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"query_result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
        )
    else:
        st.info("Query executed successfully but returned no rows.")


# ── Query History ─────────────────────────────────────────────────────────────

def render_history() -> None:
    history = st.session_state.get("history", [])
    if not history:
        st.caption("No queries yet in this session.")
        return

    for i, item in enumerate(reversed(history[-10:]), 1):
        result = item["result"]
        icon = "✅" if result.success else "❌"
        with st.expander(f"{icon} {item['question'][:55]}"):
            st.caption(
                f"*{item['timestamp']}* — {result.query_result.row_count} rows "
                f"in {result.query_result.execution_time_ms:.0f}ms"
            )
            st.code(result.sql, language="sql")
            if st.button("Re-run", key=f"rerun_{i}_{item['timestamp']}"):
                st.session_state["prefill_question"] = item["question"]
                st.rerun()


# ── Main App ──────────────────────────────────────────────────────────────────

def main() -> None:
    _init_session()

    st.title("Product Catalog SQL Assistant")
    st.markdown(
        "Ask questions in plain English — the assistant generates SQL, runs it, "
        "and shows you the results. Powered by **OpenAI GPT-4o** with agentic self-correction."
    )

    # Load generator (cached across sessions)
    try:
        generator = load_generator()
    except Exception as exc:
        st.error(
            f"**Failed to initialize the SQL generator:** {exc}\n\n"
            "Checklist:\n"
            "1. Ensure `.env` exists with a valid `OPENAI_API_KEY`\n"
            "2. Run `python scripts/init_db.py` to set up the database\n"
            "3. Run `pip install -r requirements.txt`"
        )
        st.stop()

    render_sidebar(generator)

    # Main layout: query + results | history
    main_col, history_col = st.columns([3, 1])

    with main_col:
        prefill = st.session_state.pop("prefill_question", "")

        question = st.text_area(
            "Ask a question about the product catalog",
            value=prefill,
            height=110,
            placeholder=(
                "e.g. What are the top 10 products by revenue?\n"
                "      Which brands have the highest average rating?\n"
                "      Show out-of-stock products by category"
            ),
            key="question_input",
        )

        col_btn1, col_btn2, _ = st.columns([1, 1, 4])
        run_clicked = col_btn1.button("Run Query", type="primary", use_container_width=True)
        clear_clicked = col_btn2.button("Clear", use_container_width=True)

        if clear_clicked:
            st.session_state.last_result = None
            st.rerun()

        if run_clicked and question.strip():
            with st.spinner("Generating SQL and querying the database..."):
                try:
                    result = generator.generate(question.strip())
                    st.session_state.last_result = result
                    st.session_state.history.append({
                        "question": question.strip(),
                        "result": result,
                        "timestamp": datetime.now().strftime("%H:%M:%S"),
                    })
                except Exception as exc:
                    st.error(f"Unexpected error: {exc}")
                    logger.exception("Unhandled error in generator.generate()")

        elif run_clicked and not question.strip():
            st.warning("Please enter a question before running.")

        if st.session_state.last_result:
            st.divider()
            render_result(st.session_state.last_result)

        # Empty state — getting started guide
        if not st.session_state.last_result and not run_clicked:
            st.divider()
            st.markdown("### Getting Started")
            st.markdown(
                """
This assistant can answer questions like:

| Category            | Example Question                                              |
|---------------------|---------------------------------------------------------------|
| **Sales Analytics** | *What are the top 10 products by revenue this year?*         |
| **Inventory**       | *Which products are below their reorder point?*              |
| **Customers**       | *What is the average order value by customer segment?*       |
| **Brands**          | *Which brands have the highest average review rating?*       |
| **Suppliers**       | *Which suppliers have the longest lead times?*               |
| **Trends**          | *Show monthly revenue trend for the last 12 months*          |

**How it works:**
1. Type your question in the box above (or click an example in the sidebar)
2. The system generates SQL using OpenAI GPT-4o with your full schema context
3. The SQL is executed against the Product Catalog database
4. If the SQL fails, the system automatically retries with error feedback (up to 3 times)
5. Results appear as an interactive table you can download as CSV
"""
            )

            st.markdown("**Quick start:**")
            quick_examples = [
                "Top 10 products by total revenue",
                "Show all categories with product count and average price",
                "Which customers have placed the most orders?",
            ]
            for q in quick_examples:
                if st.button(f"▶  {q}", key=f"quick_{q[:25]}"):
                    st.session_state["prefill_question"] = q
                    st.rerun()

    with history_col:
        st.subheader("Query History")
        st.caption("Last 10 queries this session")
        render_history()


if __name__ == "__main__":
    main()
