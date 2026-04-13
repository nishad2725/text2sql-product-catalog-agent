#!/usr/bin/env python3
"""
Database initialization script.

Usage:
    python scripts/init_db.py           # create DB + seed data (idempotent)
    python scripts/init_db.py --reset   # drop DB, recreate, re-seed

Run this once before launching the Streamlit app.
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Ensure project root is on the path so imports work when running as a script
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize the Product Catalog database.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Drop and recreate the database (WARNING: destroys existing data)",
    )
    args = parser.parse_args()

    # Configure logging before importing settings
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%H:%M:%S",
    )
    logger = logging.getLogger(__name__)

    from core.config import get_settings
    settings = get_settings()

    db_path = Path(settings.database_path)
    logger.info("Database path: %s", db_path.resolve())

    if args.reset:
        logger.warning("--reset flag detected. All existing data will be erased.")
        confirm = input("Type 'yes' to confirm database reset: ").strip().lower()
        if confirm != "yes":
            logger.info("Reset cancelled.")
            sys.exit(0)

    # Create data directory if needed
    db_path.parent.mkdir(parents=True, exist_ok=True)

    from database.seed_data import generate_and_seed
    generate_and_seed(reset=args.reset)

    # Verify the seed
    from database.connection import get_row_counts
    counts = get_row_counts()

    logger.info("")
    logger.info("=" * 50)
    logger.info("  Database initialized successfully!")
    logger.info("=" * 50)
    for table, count in sorted(counts.items()):
        logger.info("  %-25s %d rows", table, count)
    logger.info("=" * 50)
    logger.info("")
    logger.info("Next step: streamlit run app.py")


if __name__ == "__main__":
    main()
