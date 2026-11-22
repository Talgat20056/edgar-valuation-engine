"""Gate 2 pipeline: metrics from SQLite statements, prices, sector comps.

Usage: python -m edgar_engine.build_gate2 [--refresh-prices] [--as-of YYYY-MM-DD]
Requires the Gate 1 database (python -m edgar_engine.build).
"""
from __future__ import annotations

import argparse
import logging
import sqlite3
import sys

import pandas as pd

from . import config
from .comps import build_comps
from .db import write_tables
from .metrics import compute_metrics, load_fundamentals
from .prices import fetch_prices, fetch_splits

log = logging.getLogger("edgar_engine")
PRICE_START = "2009-01-01"


def run(refresh_prices: bool = False, as_of: str | None = None) -> pd.DataFrame:
    metrics = compute_metrics(load_fundamentals(config.DB_PATH))
    with sqlite3.connect(config.DB_PATH) as conn:
        companies = pd.read_sql("SELECT * FROM companies", conn)
        ttm = pd.read_sql("SELECT * FROM ttm", conn)
        cover_shares = pd.read_sql("SELECT * FROM cover_shares", conn)
    metrics_ttm = compute_metrics(ttm)
    prices = fetch_prices(companies["ticker"].tolist(), PRICE_START, refresh=refresh_prices)
    splits = fetch_splits(companies["ticker"].tolist(), refresh=refresh_prices)
    as_of = as_of or prices["date"].max()
    comps = build_comps(metrics_ttm, companies, prices, cover_shares, splits, as_of)
    write_tables(config.DB_PATH, {"metrics": metrics, "metrics_ttm": metrics_ttm,
                                  "prices": prices, "splits": splits, "comps": comps})
    log.info("metrics: %d company-years, %d TTM rows; prices to %s; comps as of %s",
             len(metrics), len(metrics_ttm), prices["date"].max(), as_of)
    return comps


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--refresh-prices", action="store_true")
    p.add_argument("--as-of", help="valuation date (default: latest price date)")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    run(a.refresh_prices, a.as_of)
    return 0


if __name__ == "__main__":
    sys.exit(main())
