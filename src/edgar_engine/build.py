"""Gate 1 pipeline: tickers -> CIK -> companyfacts (cached) -> SQLite -> validation report.

Usage: python -m edgar_engine.build [--refresh] [--tolerance 0.005]
"""
from __future__ import annotations

import argparse
import logging
import sys

import pandas as pd

from . import config
from .db import write_tables
from .normalize import normalize_company
from .report import build_report, write_report
from .sec_client import SECClient
from .ttm import build_ttm
from .tickers import lookup, parse_company_tickers
from .universe import CIK_OVERRIDES, UNIVERSE
from .validate import DEFAULT_TOLERANCE, validate_balance_sheets

log = logging.getLogger("edgar_engine")


def run(refresh: bool = False, tolerance: float = DEFAULT_TOLERANCE) -> pd.DataFrame:
    client = SECClient(config.get_user_agent())
    tickers = parse_company_tickers(client.company_tickers(refresh=refresh))

    companies, parts = [], {}
    for ticker, sector in UNIVERSE.items():
        if ticker in CIK_OVERRIDES:
            cik = CIK_OVERRIDES[ticker]
            facts = client.company_facts(cik, refresh=refresh)
            name = facts.get("entityName", ticker)
        else:
            cik, name = lookup(tickers, ticker)
            facts = client.company_facts(cik, refresh=refresh)
        tables = normalize_company(facts, cik)
        tables.update(build_ttm(facts, cik, tables))
        log.info("%-5s CIK %010d  %2d fiscal years, %2d TTM rows", ticker, cik,
                 len(tables["fiscal_periods"]), int((tables["ttm"]["basis"] == "TTM").sum()))
        companies.append({"cik": cik, "ticker": ticker, "name": name, "sector": sector})
        for key, df in tables.items():
            parts.setdefault(key, []).append(df)

    companies_df = pd.DataFrame(companies)
    tables = {k: pd.concat(v, ignore_index=True) for k, v in parts.items()}
    validation = validate_balance_sheets(tables["balance_sheet"], tolerance)
    tables["companies"] = companies_df
    tables["bs_validation"] = validation
    write_tables(config.DB_PATH, tables)

    text = build_report(validation, companies_df, tables["financials_long"], tolerance,
                        tables["fiscal_periods"])
    md, csv = write_report(text, validation, companies_df, config.REPORTS_DIR)
    log.info("database: %s", config.DB_PATH.relative_to(config.PROJECT_ROOT))
    log.info("report:   %s, %s", md.relative_to(config.PROJECT_ROOT),
             csv.relative_to(config.PROJECT_ROOT))
    return validation


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="ignore cached raw JSON")
    parser.add_argument("--tolerance", type=float, default=DEFAULT_TOLERANCE)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        run(refresh=args.refresh, tolerance=args.tolerance)
    except config.ConfigError as exc:
        log.error(str(exc))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
