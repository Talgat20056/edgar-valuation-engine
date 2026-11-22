"""Daily share prices and split events from Yahoo Finance via the unofficial yfinance library.

Yahoo's terms limit redistribution of its data, so prices are cached under
data/cache/ (git-ignored) and stored only in the local SQLite file.

Price basis (verified on NVDA around its 2024-06-10 10:1 split):
- `close` is split-adjusted to today's share basis (NOT the price traded at the time)
  and not adjusted for dividends.
- `adj_close` is adjusted for splits and dividends; it is used for returns.
- Yahoo's split list also contains spin-off price adjustments (e.g. PFE 1.054 in
  2020, MRK 1.048 in 2021). Those scale historical prices but do not change the share
  count, so they are kept apart from true share splits (see `is_share_split`).

Market value at a historical date therefore needs two corrections (see
`market_value`): undo every Yahoo adjustment to recover the price traded that day,
and convert the as-reported share count across true splits only.
"""
from __future__ import annotations

import logging
import math
import time
from pathlib import Path

import pandas as pd

from . import config

log = logging.getLogger(__name__)
CACHE_DIR = config.DATA_DIR / "cache" / "prices"
SPLIT_CACHE_DIR = config.DATA_DIR / "cache" / "splits"
PAUSE_SECONDS = 0.5  # be gentle with an unofficial endpoint

# A ratio (or its inverse, for reverse splits) close to one of these is a share split;
# anything else (1.054, 0.9535, ...) is a price adjustment for a spin-off or special
# distribution.
SPLIT_RATIOS = (1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 10, 15, 20, 25, 30, 40, 50)


def fetch_prices(tickers: list[str], start: str, refresh: bool = False,
                 cache_dir: Path = CACHE_DIR) -> pd.DataFrame:
    import yfinance as yf  # imported lazily so the rest of the package works without it

    cache_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for ticker in tickers:
        path = cache_dir / f"{ticker}.csv"
        if path.exists() and not refresh:
            df = pd.read_csv(path)
        else:
            hist = yf.Ticker(ticker).history(start=start, auto_adjust=False, actions=False)
            if hist.empty:
                log.warning("no price history returned for %s", ticker)
                continue
            df = pd.DataFrame({
                "date": hist.index.strftime("%Y-%m-%d"),
                "close": hist["Close"].to_numpy(),
                "adj_close": hist["Adj Close"].to_numpy(),
            })
            df.to_csv(path, index=False)
            log.info("prices %-5s %s to %s", ticker, df["date"].iloc[0], df["date"].iloc[-1])
            time.sleep(PAUSE_SECONDS)
        df["ticker"] = ticker
        frames.append(df)
    return pd.concat(frames, ignore_index=True)[["ticker", "date", "close", "adj_close"]]


def is_share_split(ratio: float) -> bool:
    if not ratio or ratio <= 0:
        return False
    r = ratio if ratio >= 1 else 1 / ratio
    return any(abs(r / x - 1) <= 0.01 for x in SPLIT_RATIOS)


def fetch_splits(tickers: list[str], refresh: bool = False,
                 cache_dir: Path = SPLIT_CACHE_DIR) -> pd.DataFrame:
    """All Yahoo split events (ex-dates), classified as 'split' or 'price_adjustment'."""
    import yfinance as yf

    cache_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for ticker in tickers:
        path = cache_dir / f"{ticker}.csv"
        if path.exists() and not refresh:
            df = pd.read_csv(path)
        else:
            s = yf.Ticker(ticker).splits
            df = pd.DataFrame({"date": s.index.strftime("%Y-%m-%d"), "ratio": s.to_numpy(dtype=float)})
            df.to_csv(path, index=False)
            time.sleep(PAUSE_SECONDS)
        df["ticker"] = ticker
        frames.append(df)
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["date", "ratio", "ticker"])
    out["kind"] = out["ratio"].map(lambda r: "split" if is_share_split(r) else "price_adjustment")
    return out[["ticker", "date", "ratio", "kind"]]


def close_on(prices: pd.DataFrame, ticker: str, as_of: str) -> tuple[float, str]:
    """Last split-adjusted close on or before `as_of` (handles weekends and holidays)."""
    p = prices[(prices["ticker"] == ticker) & (prices["date"] <= as_of)]
    if p.empty:
        return float("nan"), ""
    last = p.sort_values("date").iloc[-1]
    return float(last["close"]), str(last["date"])


def traded_price(close_adj: float, ticker: str, date: str, splits: pd.DataFrame) -> float:
    """Undo Yahoo's adjustments: multiply by every event ratio with ex-date after `date`."""
    ev = splits[(splits["ticker"] == ticker) & (splits["date"] > date)]
    return close_adj * float(ev["ratio"].prod()) if len(ev) else close_adj


def shares_at(shares: float, shares_date: str, price_date: str, ticker: str,
              splits: pd.DataFrame) -> float:
    """Convert an as-reported share count to the share basis on `price_date`,
    across true splits only (spin-off adjustments do not change the share count).
    `shares_date` is the date whose basis the count is on: the FILING date of the
    filing that reports it, because filers restate counts for splits that occur
    before the filing is issued."""
    s = splits[(splits["ticker"] == ticker) & (splits["kind"] == "split")]
    if shares_date <= price_date:
        between = s[(s["date"] > shares_date) & (s["date"] <= price_date)]
        return shares * float(between["ratio"].prod()) if len(between) else shares
    between = s[(s["date"] > price_date) & (s["date"] <= shares_date)]
    return shares / float(between["ratio"].prod()) if len(between) else shares


def market_value(close_adj: float, price_date: str, shares: float, shares_date: str,
                 ticker: str, splits: pd.DataFrame) -> float:
    """Price traded on `price_date` x shares on that date's basis."""
    if not (math.isfinite(close_adj) and math.isfinite(shares)) or not price_date:
        return math.nan
    return (traded_price(close_adj, ticker, price_date, splits)
            * shares_at(shares, shares_date, price_date, ticker, splits))
