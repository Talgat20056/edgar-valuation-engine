"""SQLite storage. Gate 1 rebuilds every table from the cached raw JSON."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

UNIQUE_KEYS = {
    "companies": ["cik"],
    "fiscal_periods": ["cik", "period_end"],
    "financials_long": ["cik", "period_end", "item"],
    "income_statement": ["cik", "period_end"],
    "balance_sheet": ["cik", "period_end"],
    "cash_flow": ["cik", "period_end"],
    "bs_validation": ["cik", "period_end"],
    "metrics": ["cik", "period_end"],
    "metrics_ttm": ["cik", "period_end"],
    "ttm": ["cik", "period_end"],
    "ttm_long": ["cik", "period_end", "item"],
    "prices": ["ticker", "date"],
    "comps": ["cik"],
}
INDEXES = {"annual_facts": ["cik", "item", "period_end"]}


def write_tables(db_path: Path, tables: dict[str, pd.DataFrame]) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        for name, df in tables.items():
            df.to_sql(name, conn, if_exists="replace", index=False)
            if name in UNIQUE_KEYS:
                cols = ", ".join(UNIQUE_KEYS[name])
                conn.execute(f"CREATE UNIQUE INDEX ux_{name} ON {name} ({cols})")
            if name in INDEXES:
                cols = ", ".join(INDEXES[name])
                conn.execute(f"CREATE INDEX ix_{name} ON {name} ({cols})")
