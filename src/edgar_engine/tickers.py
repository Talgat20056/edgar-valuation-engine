"""Ticker -> CIK mapping from the SEC's company_tickers.json."""
from __future__ import annotations

import pandas as pd


def parse_company_tickers(payload: dict) -> pd.DataFrame:
    """The SEC file is {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}, ...}."""
    df = pd.DataFrame.from_dict(payload, orient="index")
    df = df.rename(columns={"cik_str": "cik", "title": "name"})
    df["cik"] = df["cik"].astype(int)
    df["ticker"] = df["ticker"].str.upper()
    return df[["ticker", "cik", "name"]].reset_index(drop=True)


def format_cik(cik: int) -> str:
    """EDGAR API paths use the CIK zero-padded to 10 digits."""
    return f"{int(cik):010d}"


def lookup(tickers: pd.DataFrame, ticker: str) -> tuple[int, str]:
    match = tickers[tickers["ticker"] == ticker.upper()]
    if match.empty:
        raise KeyError(f"Ticker {ticker!r} not found in company_tickers.json")
    row = match.iloc[0]
    return int(row["cik"]), str(row["name"])
