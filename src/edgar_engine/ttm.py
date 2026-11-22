"""Trailing-twelve-month (TTM) statements from 10-Q filings.

At a fiscal quarter end E (Q1-Q3):
    TTM = last fiscal year + current year-to-date - prior-year year-to-date
Both year-to-date figures come from the same 10-Q (the prior-year one is its
comparative column), so they share one tag and definition. The fiscal-year figure is
the as-first-reported 10-K value under that same tag, falling back to the selected
annual value if the 10-K used a different tag. At a fiscal year end, TTM is the fiscal
year itself (from the 10-K).

Balance-sheet items are the values at E as reported in that 10-Q.
A TTM row becomes available on the later of the 10-Q and 10-K filing dates.
EPS uses the same formula, which ignores share-count changes between the periods (the
usual approximation; data vendors sum four quarterly EPS figures).

Cover-page shares outstanding (dei:EntityCommonStockSharesOutstanding) are extracted
separately for market values.
"""
from __future__ import annotations

from datetime import date, timedelta

import pandas as pd

from .line_items import LINE_ITEMS, LineItem
from .normalize import (
    adjust_depreciation_for_amortization, adjust_profit_loss_for_nci, derive_parent_equity,
    fiscal_year_from_end,
)

QUARTER_FORM = "10-Q"
MIN_YTD_DAYS, MAX_YTD_DAYS = 80, 290  # 3, 6 or 9 months
DATE_TOL = timedelta(days=10)         # 52/53-week calendars shift dates by up to a week

Q_COLUMNS = ["cik", "item", "tag", "tag_rank", "period_start", "period_end", "value",
             "accn", "filed"]


def _d(s: str) -> date:
    return date.fromisoformat(s)


def extract_quarterly(facts: dict, cik: int,
                      items: tuple[LineItem, ...] = LINE_ITEMS) -> pd.DataFrame:
    """Year-to-date duration facts and balance-sheet facts from original 10-Qs."""
    gaap = facts.get("facts", {}).get("us-gaap", {})
    rows = []
    for item in items:
        for rank, tag in enumerate(item.tags):
            for e in gaap.get(tag, {}).get("units", {}).get(item.unit, []):
                if e.get("form") != QUARTER_FORM:
                    continue
                start = e.get("start")
                if item.period == "instant":
                    if start is not None:
                        continue
                else:
                    if start is None:
                        continue
                    if not MIN_YTD_DAYS <= (_d(e["end"]) - _d(start)).days <= MAX_YTD_DAYS:
                        continue
                rows.append({"cik": cik, "item": item.name, "tag": tag, "tag_rank": rank,
                             "period_start": start, "period_end": e["end"],
                             "value": float(e["val"]), "accn": e["accn"], "filed": e["filed"]})
    return pd.DataFrame(rows, columns=Q_COLUMNS).drop_duplicates(
        subset=["item", "tag", "period_start", "period_end", "accn"])


def _quarters(q: pd.DataFrame) -> pd.DataFrame:
    """One row per 10-Q: its quarter end E and the start of its year to date."""
    dur = q[q["period_start"].notna()]
    if dur.empty:
        return pd.DataFrame(columns=["accn", "period_end", "ytd_start", "filed"])
    ends = dur.groupby("accn")["period_end"].max().rename("period_end").reset_index()
    cur = dur.merge(ends, on=["accn", "period_end"])
    out = (cur.groupby(["accn", "period_end"])
           .agg(ytd_start=("period_start", "min"), filed=("filed", "min")).reset_index())
    # If two 10-Qs claim the same quarter end, keep the earlier (original) one.
    return out.sort_values(["period_end", "filed"]).drop_duplicates("period_end")


def _annual_value(item: str, tag: str, fy_end: str, annual_obs: pd.DataFrame,
                  selected: pd.DataFrame) -> tuple[float, str, str] | None:
    """(value, filed, tag) for the fiscal year: same tag first-reported, else selected."""
    a = annual_obs[(annual_obs["item"] == item) & (annual_obs["tag"] == tag)
                   & (annual_obs["period_end"] == fy_end) & (annual_obs["form"] == "10-K")]
    if not a.empty:
        r = a.sort_values("filed").iloc[0]
        return r["value"], r["filed"], tag
    s = selected[(selected["item"] == item) & (selected["period_end"] == fy_end)]
    if not s.empty:
        r = s.iloc[0]
        return r["value"], r["filed"], r["tag"]
    return None


def build_ttm_long(q: pd.DataFrame, annual_obs: pd.DataFrame, periods: pd.DataFrame,
                   selected: pd.DataFrame, items: tuple[LineItem, ...] = LINE_ITEMS) -> pd.DataFrame:
    """TTM values in the same long format as financials_long (FY rows included)."""
    cols = list(selected.columns) + ["basis"]
    fy_rows = selected.assign(basis="FY")
    if q.empty or periods.empty:
        return fy_rows[cols]

    fy_ends = [_d(p) for p in periods["period_end"]]
    rows = []
    for qt in _quarters(q).itertuples():
        E, start = _d(qt.period_end), _d(qt.ytd_start)
        fy_end = next((f for f in fy_ends if abs((start - timedelta(days=1)) - f) <= DATE_TOL), None)
        if fy_end is None:
            continue  # no 10-K for the preceding fiscal year in XBRL
        ytd_days = (E - start).days
        prior_end = pd.Timestamp(E - timedelta(days=365))
        in_q = q[q["accn"] == qt.accn]
        ends = pd.to_datetime(in_q["period_end"])
        days = (ends - pd.to_datetime(in_q["period_start"])).dt.days
        for item in items:
            sub = in_q[in_q["item"] == item.name]
            if sub.empty:
                continue
            if item.period == "instant":
                at_e = sub[sub["period_end"] == qt.period_end].sort_values("tag_rank")
                if at_e.empty:
                    continue
                r = at_e.iloc[0]
                value, filed, tag = r["value"], qt.filed, r["tag"]
            else:
                found = None
                for tag, g in sub.groupby("tag", sort=False):
                    cur = g[(g["period_end"] == qt.period_end) & (g["period_start"] == qt.ytd_start)]
                    prior = g[((ends[g.index] - prior_end).abs() <= DATE_TOL)
                              & ((days[g.index] - ytd_days).abs() <= DATE_TOL.days)]
                    if cur.empty or prior.empty:
                        continue
                    # Same tag choice rule as the annual data (normalize.select_first_reported)
                    rank = -cur["value"].iloc[0] if item.prefer_largest else g["tag_rank"].iloc[0]
                    if found is None or rank < found[0]:
                        found = (rank, tag, cur["value"].iloc[0], prior["value"].iloc[0])
                if found is None:
                    continue
                _, tag, cur_v, prior_v = found
                annual = _annual_value(item.name, tag, fy_end.isoformat(), annual_obs, selected)
                if annual is None:
                    continue
                a_val, a_filed, a_tag = annual
                value = a_val + cur_v - prior_v
                filed = max(qt.filed, a_filed)
                if a_tag != tag:
                    tag = f"{tag} (FY from {a_tag})"
            rows.append({
                "cik": q["cik"].iloc[0], "fiscal_year": fiscal_year_from_end(qt.period_end),
                "period_start": None, "period_end": qt.period_end, "item": item.name,
                "value": value, "tag": tag, "accn": qt.accn, "form": QUARTER_FORM,
                "filed": filed, "latest_value": value, "latest_tag": tag,
                "latest_filed": filed, "n_filings": 1, "restated": False,
                "basis": f"TTM to Q (YTD {ytd_days}d)",
            })
    quarterly = pd.DataFrame(rows, columns=cols)
    return pd.concat([fy_rows[cols], quarterly], ignore_index=True)


def ttm_wide(ttm_long: pd.DataFrame) -> pd.DataFrame:
    """One row per (company, period end) with every line item as a column."""
    names = [i.name for i in LINE_ITEMS]
    key = ["cik", "period_end"]
    wide = (ttm_long.pivot_table(index=key, columns="item", values="value", aggfunc="first")
            .reindex(columns=names))
    wide.columns.name = None
    meta = ttm_long.groupby(key).agg(fiscal_year=("fiscal_year", "first"),
                                     basis=("basis", "first"),
                                     available_date=("filed", "max"))
    meta["basis"] = meta["basis"].where(meta["basis"] == "FY", "TTM")
    return meta.join(wide).reset_index()


MIN_SHARE_FRACTION = 0.01


def extract_cover_shares(facts: dict, cik: int) -> pd.DataFrame:
    """Shares outstanding from filing cover pages, with the date they are stated as of."""
    es = (facts.get("facts", {}).get("dei", {}).get("EntityCommonStockSharesOutstanding", {})
          .get("units", {}).get("shares", []))
    df = pd.DataFrame([{"cik": cik, "as_of": e["end"], "shares": float(e["val"]),
                        "form": e.get("form"), "accn": e["accn"], "filed": e["filed"]}
                       for e in es], columns=["cik", "as_of", "shares", "form", "accn", "filed"])
    # Several entries for one filing (e.g. share classes) cannot be told apart in this
    # API, so such filings are summed.
    df = (df.groupby(["cik", "accn", "as_of", "form", "filed"], as_index=False)["shares"].sum()
          .sort_values("filed").reset_index(drop=True))
    # Data-entry errors exist on cover pages (CSX reports 1 share in one 10-Q; several
    # filers report 0). A count below 1% of the company's median cannot be a split or a
    # buyback, so it is dropped.
    if not df.empty:
        df = df[df["shares"] >= MIN_SHARE_FRACTION * df["shares"].median()].reset_index(drop=True)
    return df


DEBT_ITEMS = ("debt_current", "short_term_borrowings", "ltd_current", "ltd_due_next_12m",
              "long_term_debt")


def carry_forward_debt(long: pd.DataFrame) -> pd.DataFrame:
    """Some filers tag debt only with company-specific tags in their 10-Qs (CAT tags
    none of the standard debt lines in its 10-Qs). Reading that as "no debt" would
    understate EV badly, so a quarter with no debt line at all takes the debt lines of
    the latest 10-K, which was already public. A company that truly has no debt has
    none in its 10-K either, so it stays at zero."""
    fy = long[long["basis"] == "FY"]
    q = long[long["basis"] != "FY"]
    has_debt = set(q.loc[q["item"].isin(DEBT_ITEMS), "period_end"])
    fy_debt = fy[fy["item"].isin(DEBT_ITEMS)]
    fy_ends = sorted(fy_debt["period_end"].unique())
    extra = []
    for (end, basis, accn), _ in q.groupby(["period_end", "basis", "accn"]):
        if end in has_debt:
            continue
        prior = [e for e in fy_ends if e < end]
        if not prior:
            continue
        rows = fy_debt[fy_debt["period_end"] == prior[-1]].copy()
        rows["tag"] = rows["tag"] + f" (carried from 10-K {prior[-1]})"
        rows["latest_tag"] = rows["tag"]
        rows["period_end"], rows["basis"] = end, basis
        rows["fiscal_year"] = fiscal_year_from_end(end)
        extra.append(rows)
    return pd.concat([long, *extra], ignore_index=True) if extra else long


STABLE_FLOWS = ("interest_expense", "depreciation_amortization")
MAX_FILL_QUARTERS = 3


def fill_stable_flows(wide: pd.DataFrame) -> pd.DataFrame:
    """Some filers omit interest expense or D&A from some 10-Qs (LLY tags no interest
    expense in its 10-Qs; CSCO no D&A in its Q1 10-Qs). These are small, slow-moving
    bridge items, so a missing value takes the company's previous TTM value (up to 3
    quarters forward, already public), recorded in `filled_items`. Without it, EBIT or
    EBITDA for the whole row would be empty."""
    wide = wide.sort_values(["cik", "period_end"]).copy()
    filled = pd.Series("", index=wide.index)
    for col in STABLE_FLOWS:
        before = wide[col].isna()
        wide[col] = wide.groupby("cik")[col].ffill(limit=MAX_FILL_QUARTERS)
        now = before & wide[col].notna()
        filled[now] = filled[now] + col + " "
    wide["filled_items"] = filled.str.strip()
    return wide.reset_index(drop=True)


def build_ttm(facts: dict, cik: int, tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """TTM tables for one company, given its normalize_company() output. The same
    derived adjustments as the annual data (parent equity, NCI, D&A) are applied."""
    long = build_ttm_long(extract_quarterly(facts, cik), tables["annual_facts"],
                          tables["fiscal_periods"], tables["financials_long"])
    long = carry_forward_debt(long)
    long = derive_parent_equity(long)
    long = adjust_depreciation_for_amortization(adjust_profit_loss_for_nci(long))
    return {"ttm_long": long, "ttm": fill_stable_flows(ttm_wide(long)),
            "cover_shares": extract_cover_shares(facts, cik)}
