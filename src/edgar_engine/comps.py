"""Trading comparables within sector peers: EV/EBITDA, P/E, EV/Sales.

Assumptions:
- Fundamentals are the latest trailing-twelve-month (TTM) row that was public on the
  as-of date (see ttm.py); debt and cash are from that quarter's balance sheet.
- Market value = price traded on the as-of date x shares outstanding from the latest
  filing cover page public on that date (basic shares, as data vendors use), with the
  share count converted across any true split in between (prices.market_value). If no
  cover-page count is available, the period's weighted diluted shares are used instead.
- EV = market value + total debt - cash + non-controlling interest. Marketable
  securities and lease liabilities are not adjusted for.
- All multiples are built from totals: P/E = market value / TTM net income
  (attributable to the parent). Per-share figures are never combined, so share-count
  changes (splits, large buybacks, spin-offs) inside a TTM window cannot distort them.
- A multiple with a zero or negative denominator is not meaningful and left empty.
- Peer median excludes the company itself, so each company is compared with the
  other members of its sector.
"""
from __future__ import annotations

import math

import pandas as pd

from .metrics import _ok
from .prices import close_on, market_value

MULTIPLES = ("ev_ebitda", "pe", "ev_sales")


def market_cap(price, diluted_shares) -> float:
    return price * diluted_shares if _ok(price, diluted_shares) else math.nan


def enterprise_value(mkt_cap, total_debt, cash, nci) -> float:
    if not _ok(mkt_cap, total_debt, cash):
        return math.nan
    return mkt_cap + total_debt - cash + (nci if _ok(nci) else 0.0)


def multiple(numerator, denominator) -> float:
    if not _ok(numerator, denominator) or denominator <= 0:
        return math.nan
    return numerator / denominator


def peer_median(values: pd.Series, groups: pd.Series) -> pd.Series:
    """Median of the other members of each company's group (leave-one-out)."""
    out = pd.Series(math.nan, index=values.index)
    for _, idx in values.groupby(groups).groups.items():
        for i in idx:
            others = values.loc[[j for j in idx if j != i]].dropna()
            out.loc[i] = others.median() if len(others) else math.nan
    return out


def latest_public(metrics: pd.DataFrame, as_of: str) -> pd.DataFrame:
    m = metrics[metrics["available_date"] <= as_of]
    return m.sort_values("period_end").groupby("cik").tail(1)


def shares_on(cover_shares: pd.DataFrame, cik: int, as_of: str) -> tuple[float, str]:
    """Latest cover-page shares outstanding filed on or before `as_of`, with the date
    whose share basis the count is on: its filing date. Filers restate share counts for
    splits that happen before a filing is issued (ASC 260), so a count stated "as of" a
    date before a split but filed after it is already on the post-split basis
    (verified on SHW, TJX, FCX, NKE and NFLX in tests/test_splits.py)."""
    s = cover_shares[(cover_shares["cik"] == cik) & (cover_shares["filed"] <= as_of)]
    if s.empty:
        return math.nan, ""
    last = s.sort_values(["filed", "as_of"]).iloc[-1]
    return float(last["shares"]), str(last["filed"])


def _ev_missing_reason(r: dict, mc: float) -> str:
    if not _ok(mc):
        return "N/A: no price or share count"
    if r.get("debt_note") == "long-term debt not tagged":
        return ("N/A: long-term debt is reported only under a company-specific XBRL tag, "
                "which the SEC companyfacts API does not include")
    if not _ok(r.get("cash")):
        return "N/A: cash not tagged"
    return "N/A: total debt not available"


def build_comps(metrics: pd.DataFrame, companies: pd.DataFrame, prices: pd.DataFrame,
                cover_shares: pd.DataFrame, splits: pd.DataFrame, as_of: str) -> pd.DataFrame:
    df = latest_public(metrics, as_of).merge(companies[["cik", "ticker", "sector"]], on="cik")
    rows = []
    for r in df.to_dict("records"):
        price, price_date = close_on(prices, r["ticker"], as_of)
        shares, shares_as_of = shares_on(cover_shares, r["cik"], as_of)
        source = f"cover page filed {shares_as_of}"
        if not _ok(shares):
            # statement share counts are on the basis of the filing that reports them
            shares, shares_as_of = r["shares_diluted"], r["available_date"]
            source = "weighted diluted (no cover-page count)"
        mc = market_value(price, price_date, shares, shares_as_of, r["ticker"], splits)
        ev = enterprise_value(mc, r["total_debt"], r["cash"], r["noncontrolling_interest"])
        rows.append({
            "cik": r["cik"], "ticker": r["ticker"], "sector": r["sector"], "as_of": as_of,
            "price_date": price_date, "price": price, "fiscal_year": r["fiscal_year"],
            "period_end": r["period_end"], "basis": r.get("basis", "FY"),
            "shares": shares, "shares_source": source, "shares_diluted": r["shares_diluted"],
            "market_cap": mc, "total_debt": r["total_debt"], "cash": r["cash"],
            "enterprise_value": ev, "revenue": r["revenue"], "ebitda": r["ebitda"],
            "net_income": r["net_income"],
            "ev_ebitda": multiple(ev, r["ebitda"]),
            "pe": multiple(mc, r["net_income"]),
            "ev_sales": multiple(ev, r["revenue"]),
            "ev_note": "" if _ok(ev) else _ev_missing_reason(r, mc),
        })
    out = pd.DataFrame(rows)
    for m in MULTIPLES:
        out[f"{m}_peer_median"] = peer_median(out[m], out["sector"])
        out[f"{m}_vs_peers"] = out[m] / out[f"{m}_peer_median"] - 1
    return out.sort_values(["sector", "ticker"]).reset_index(drop=True)
