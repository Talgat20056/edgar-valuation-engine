"""Turn a companyfacts JSON payload into annual, point-in-time financial statements.

Key facts about the companyfacts data this module relies on:
- `fy`/`fp` describe the *filing*, not the fact. A FY2023 10-K also carries FY2022 and
  FY2021 comparatives tagged fy=2023, so periods are identified by start/end dates.
- The same period is reported again in later 10-Ks, sometimes restated. Every version
  is kept in `annual_facts`; the statement tables use the value *as first reported*,
  together with its `filed` date, so a backtest only sees what was public at the time.
"""
from __future__ import annotations

from datetime import date

import pandas as pd

from .line_items import ITEMS_BY_NAME, LINE_ITEMS, LineItem, items_for

ANNUAL_FORMS = ("10-K", "10-K/A")
# 52/53-week fiscal years run 364 or 371 days; anything outside this band is a
# quarter, a stub period or a multi-year figure.
MIN_ANNUAL_DAYS, MAX_ANNUAL_DAYS = 350, 380

OBS_COLUMNS = [
    "cik", "item", "tag", "tag_rank", "unit", "period_start", "period_end",
    "value", "form", "accn", "fy", "fp", "filed",
]


def extract_observations(facts: dict, cik: int,
                         items: tuple[LineItem, ...] = LINE_ITEMS) -> pd.DataFrame:
    """All annual 10-K / 10-K/A observations for the tags in `items`."""
    gaap = facts.get("facts", {}).get("us-gaap", {})
    rows = []
    for item in items:
        for rank, tag in enumerate(item.tags):
            for e in gaap.get(tag, {}).get("units", {}).get(item.unit, []):
                if e.get("form") not in ANNUAL_FORMS:
                    continue
                start = e.get("start")
                if item.period == "instant":
                    if start is not None:
                        continue
                else:
                    if start is None:
                        continue
                    days = (date.fromisoformat(e["end"]) - date.fromisoformat(start)).days
                    if not MIN_ANNUAL_DAYS <= days <= MAX_ANNUAL_DAYS:
                        continue
                rows.append({
                    "cik": cik, "item": item.name, "tag": tag, "tag_rank": rank,
                    "unit": item.unit, "period_start": start, "period_end": e["end"],
                    "value": float(e["val"]), "form": e["form"], "accn": e["accn"],
                    "fy": e.get("fy"), "fp": e.get("fp"), "filed": e["filed"],
                })
    df = pd.DataFrame(rows, columns=OBS_COLUMNS)
    return df.drop_duplicates(
        subset=["item", "tag", "period_start", "period_end", "accn", "value"]
    ).reset_index(drop=True)


def fiscal_year_from_end(period_end: str) -> int:
    """Fiscal-year label from the year-end date.

    The SEC `fy` field is unreliable (e.g. a FY2021 10-K tagged fy=2020), so the label
    is derived: the calendar year in which the fiscal year ends, except 52/53-week years
    that end in the first week of January, which belong to the prior year
    (2023-01-01 -> FY2022). Late-January year ends keep their own year
    (2024-01-28 -> FY2024), matching how those companies label them.
    """
    d = date.fromisoformat(period_end)
    return d.year - 1 if d.month == 1 and d.day <= 7 else d.year


def identify_fiscal_periods(obs: pd.DataFrame) -> pd.DataFrame:
    """One row per fiscal year whose original 10-K is in XBRL.

    The fiscal year end of a 10-K is the latest annual-duration end date it reports
    (falling back to the latest balance-sheet date). Comparative-only years from
    before the XBRL era are therefore excluded.
    """
    cols = ["cik", "period_end", "fiscal_year", "fy_sec", "accn", "filed"]
    orig = obs[obs["form"] == "10-K"]
    if orig.empty:
        return pd.DataFrame(columns=cols)

    dur_end = orig[orig["period_start"].notna()].groupby("accn")["period_end"].max()
    inst_end = orig[orig["period_start"].isna()].groupby("accn")["period_end"].max()
    meta = orig.groupby("accn").agg(cik=("cik", "first"), filed=("filed", "min"),
                                    fy=("fy", lambda s: s.mode().iloc[0]))
    meta["period_end"] = dur_end.reindex(meta.index).fillna(inst_end.reindex(meta.index))
    meta = meta.reset_index()

    # If two original 10-Ks claim the same year end, the earlier one is the original.
    meta = meta.sort_values(["period_end", "filed"]).drop_duplicates("period_end", keep="first")
    meta["fiscal_year"] = meta["period_end"].map(fiscal_year_from_end)
    meta["fy_sec"] = meta["fy"].astype(int)  # kept only to flag disagreements
    return meta[cols].sort_values("period_end").reset_index(drop=True)


def select_first_reported(obs: pd.DataFrame, periods: pd.DataFrame) -> pd.DataFrame:
    """One value per (company, fiscal year end, line item).

    Chosen value = earliest filing that reported the item; within that filing the
    highest-priority tag. Also records the latest (possibly restated) value.
    """
    keyed = obs.merge(periods[["cik", "period_end", "fiscal_year"]], on=["cik", "period_end"])
    key = ["cik", "period_end", "item"]

    # Within one filing: highest-priority tag, or the largest value for items marked
    # prefer_largest.
    largest = keyed["item"].map(lambda n: ITEMS_BY_NAME[n].prefer_largest)
    keyed = keyed.assign(pick=keyed["tag_rank"].astype(float).where(~largest, -keyed["value"]))
    first = (keyed.sort_values(key + ["filed", "pick", "accn"])
             .drop_duplicates(key, keep="first"))
    latest = (keyed.sort_values(key + ["filed", "pick"], ascending=[True] * 3 + [False, True])
              .drop_duplicates(key, keep="first")
              [key + ["value", "filed", "tag"]]
              .rename(columns={"value": "latest_value", "filed": "latest_filed",
                               "tag": "latest_tag"}))
    versions = keyed.groupby(key)["accn"].nunique().rename("n_filings").reset_index()

    out = first.merge(latest, on=key).merge(versions, on=key)
    out["restated"] = (out["latest_value"] - out["value"]).abs() > 1e-9 * out["value"].abs().clip(lower=1)
    return out[[
        "cik", "fiscal_year", "period_start", "period_end", "item", "value", "tag",
        "accn", "form", "filed", "latest_value", "latest_tag", "latest_filed",
        "n_filings", "restated",
    ]].reset_index(drop=True)


def derive_parent_equity(selected: pd.DataFrame) -> pd.DataFrame:
    """Fill missing parent equity as total equity (incl. NCI) minus NCI.

    Some filers tag only StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest.
    If they also tag no MinorityInterest, NCI is assumed to be zero, and the tag
    column says so. The derived value is available once both inputs were filed.
    """
    key = ["cik", "period_end"]
    by_item = {k: g.set_index(key) for k, g in selected.groupby("item")}
    te = by_item.get("total_equity")
    if te is None:
        return selected
    have = by_item.get("stockholders_equity")
    need = te.index if have is None else te.index.difference(have.index)
    if need.empty:
        return selected

    te = te.loc[need]
    nci = by_item.get("noncontrolling_interest", pd.DataFrame(columns=te.columns))
    nci = nci.reindex(need)
    has_nci = nci["value"].notna()
    zero = lambda s: s.astype(float).fillna(0.0)

    derived = te.copy()
    derived["item"] = "stockholders_equity"
    derived["value"] = te["value"] - zero(nci["value"])
    derived["latest_value"] = te["latest_value"] - zero(nci["latest_value"])
    derived["tag"] = has_nci.map({True: "derived: total_equity - noncontrolling_interest",
                                  False: "derived: total_equity (no NCI tagged, assumed 0)"})
    derived["latest_tag"] = derived["tag"]
    derived["filed"] = pd.concat([te["filed"], nci["filed"]], axis=1).max(axis=1)
    derived["latest_filed"] = pd.concat([te["latest_filed"], nci["latest_filed"]], axis=1).max(axis=1)
    derived["restated"] = (derived["latest_value"] - derived["value"]).abs() > 1e-9 * derived["value"].abs().clip(lower=1)
    derived = derived.reset_index()[selected.columns]
    return pd.concat([selected, derived], ignore_index=True)


def _combine(selected: pd.DataFrame, item: str, when_tag: str, other_item: str,
             sign: float, new_tag: str) -> pd.DataFrame:
    """Where `item` came from `when_tag`, add sign x `other_item` (same company-year),
    if that other item is tagged. The result is available once both were filed."""
    key = ["cik", "period_end"]
    mask = (selected["item"] == item) & (selected["tag"] == when_tag)
    other = selected[selected["item"] == other_item].set_index(key)
    if not mask.any() or other.empty:
        return selected
    out = selected.copy()
    idx = out.index[mask]
    o = other.reindex(pd.MultiIndex.from_frame(out.loc[idx, key]))
    ok = o["value"].notna().to_numpy()
    rows, o = idx[ok], o[ok]
    for col in ("value", "latest_value"):
        out.loc[rows, col] = out.loc[rows, col].to_numpy() + sign * o[col].to_numpy()
    for col in ("filed", "latest_filed"):
        out.loc[rows, col] = [max(a, b) for a, b in zip(out.loc[rows, col], o[col])]
    out.loc[rows, "tag"] = new_tag
    out.loc[rows, "latest_tag"] = new_tag
    return out


def adjust_profit_loss_for_nci(selected: pd.DataFrame) -> pd.DataFrame:
    """Where net income fell back to ProfitLoss (includes NCI), subtract the NCI share
    when it is tagged, so net income is attributable to the parent as intended."""
    return _combine(selected, "net_income", "ProfitLoss", "net_income_nci", -1.0,
                    "derived: ProfitLoss - NetIncomeLossAttributableToNoncontrollingInterest")


def adjust_depreciation_for_amortization(selected: pd.DataFrame) -> pd.DataFrame:
    """Where D&A fell back to bare `Depreciation`, add intangible amortization if tagged
    separately, so EBITDA adds back both."""
    return _combine(selected, "depreciation_amortization", "Depreciation",
                    "amortization_intangibles", 1.0,
                    "derived: Depreciation + AmortizationOfIntangibleAssets")


def to_wide(selected: pd.DataFrame, periods: pd.DataFrame, statement: str) -> pd.DataFrame:
    """Pivot one statement to one row per fiscal year.

    `available_date` is the latest `filed` among the row's values: the first date on
    which every number in the row was public.
    """
    names = items_for(statement)
    sub = selected[selected["item"].isin(names)]
    wide = (sub.pivot_table(index=["cik", "period_end"], columns="item", values="value",
                            aggfunc="first")
            .reindex(columns=names))
    wide.columns.name = None
    available = sub.groupby(["cik", "period_end"])["filed"].max().rename("available_date")
    base = periods.rename(columns={"filed": "filed_10k", "accn": "accn_10k"}).set_index(
        ["cik", "period_end"])
    out = base.join(available).join(wide)
    return out.reset_index()


def normalize_company(facts: dict, cik: int) -> dict[str, pd.DataFrame]:
    obs = extract_observations(facts, cik)
    periods = identify_fiscal_periods(obs)
    selected = select_first_reported(obs, periods)
    selected = adjust_profit_loss_for_nci(derive_parent_equity(selected))
    selected = adjust_depreciation_for_amortization(selected)
    return {
        "annual_facts": obs,
        "fiscal_periods": periods,
        "financials_long": selected,
        "income_statement": to_wide(selected, periods, "income"),
        "balance_sheet": to_wide(selected, periods, "balance"),
        "cash_flow": to_wide(selected, periods, "cashflow"),
    }
