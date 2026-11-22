"""Markdown + CSV report for the Gate 1 balance-sheet validation."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .line_items import items_for

STATUSES = ["PASS", "PASS_DERIVED", "FAIL", "NOT_TESTABLE"]
KEY_ITEMS = ["revenue", "net_income", "total_assets", "total_liabilities",
             "stockholders_equity", "cfo", "capex"]


def _fmt_bn(x) -> str:
    return "" if pd.isna(x) else f"{x / 1e9:,.2f}"


def build_report(validation: pd.DataFrame, companies: pd.DataFrame,
                 financials_long: pd.DataFrame, tolerance: float,
                 fiscal_periods: pd.DataFrame | None = None) -> str:
    v = validation.merge(companies[["cik", "ticker", "sector"]], on="cik")
    lines = ["# Gate 1 – Balance-sheet validation", ""]
    lines += [
        f"Check: Assets = Liabilities + Equity, tolerance {tolerance:.1%} of total assets.",
        "Equity includes non-controlling interests and redeemable (temporary) equity.",
        "Values are as first reported in each fiscal year's original 10-K.",
        "",
        "- **PASS**: total liabilities is tagged and the identity holds.",
        "- **PASS_DERIVED**: total liabilities is not tagged, so only Assets = "
        "\"Total liabilities and equity\" can be checked (weaker test).",
        "- **FAIL**: identity misses by more than the tolerance.",
        "- **NOT_TESTABLE**: a required total is missing.",
        "",
    ]

    counts = v["status"].value_counts().reindex(STATUSES, fill_value=0)
    total = int(counts.sum())
    lines += ["## Overall", "", "| Status | Company-years | Share |", "|---|---:|---:|"]
    for s in STATUSES:
        lines.append(f"| {s} | {counts[s]} | {counts[s] / total:.1%} |")
    lines += [f"| **Total** | **{total}** | |", ""]

    lines += ["## By company", "",
              "| Ticker | Sector | Years | First FY | Last FY | PASS | PASS_DERIVED | FAIL | NOT_TESTABLE |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for (ticker, sector), g in v.groupby(["ticker", "sector"], sort=False):
        c = g["status"].value_counts().reindex(STATUSES, fill_value=0)
        lines.append(f"| {ticker} | {sector} | {len(g)} | {g['fiscal_year'].min()} | "
                     f"{g['fiscal_year'].max()} | " + " | ".join(str(c[s]) for s in STATUSES) + " |")
    lines.append("")

    bad = v[v["status"].isin(["FAIL", "NOT_TESTABLE"])].sort_values(["ticker", "fiscal_year"])
    lines += ["## Failures and untestable years", ""]
    if bad.empty:
        lines += ["None.", ""]
    else:
        lines += ["| Ticker | FY | Period end | Status | Assets ($bn) | Liabilities ($bn) | "
                  "Equity ($bn) | Gap ($bn) | Gap % | Reason |",
                  "|---|---:|---|---|---:|---:|---:|---:|---:|---|"]
        for r in bad.itertuples():
            pct = "" if pd.isna(r.diff_pct) else f"{r.diff_pct:.2%}"
            lines.append(f"| {r.ticker} | {r.fiscal_year} | {r.period_end} | {r.status} | "
                         f"{_fmt_bn(r.assets)} | {_fmt_bn(r.liabilities)} | {_fmt_bn(r.equity)} | "
                         f"{_fmt_bn(r.diff)} | {pct} | {r.reason} |")
        lines.append("")

    # Coverage: share of fiscal years with a value for each key line item.
    fl = financials_long.merge(companies[["cik", "ticker"]], on="cik")
    years = v.groupby("ticker")["period_end"].nunique()
    have = fl[fl["item"].isin(KEY_ITEMS)].groupby(["ticker", "item"])["period_end"].nunique()
    cov = (have.unstack("item").reindex(columns=KEY_ITEMS).fillna(0)
           .div(years, axis=0).reindex(v["ticker"].unique()))
    lines += ["## Line-item coverage (share of fiscal years with a value)", "",
              "| Ticker | " + " | ".join(KEY_ITEMS) + " |",
              "|---|" + "---:|" * len(KEY_ITEMS)]
    for ticker, row in cov.iterrows():
        lines.append(f"| {ticker} | " + " | ".join(f"{x:.0%}" for x in row) + " |")
    lines.append("")

    if fiscal_periods is not None:
        fp = fiscal_periods.merge(companies[["cik", "ticker"]], on="cik")
        diff = fp[fp["fiscal_year"] != fp["fy_sec"]].sort_values(["ticker", "period_end"])
        lines += ["## Fiscal-year labels", "",
                  "Fiscal year is derived from the year-end date. Years where the SEC's "
                  "`fy` field disagrees:", ""]
        if diff.empty:
            lines += ["None.", ""]
        else:
            lines += ["| Ticker | Period end | Label used | SEC `fy` |", "|---|---|---:|---:|"]
            for r in diff.itertuples():
                lines.append(f"| {r.ticker} | {r.period_end} | {r.fiscal_year} | {r.fy_sec} |")
            lines.append("")

    # Which fallback tags were actually used.
    used = (financials_long[financials_long["item"].isin(items_for("income") + items_for("balance")
                                                          + items_for("cashflow"))]
            .groupby(["item", "tag"]).size().rename("company_years").reset_index())
    multi = used[used.groupby("item")["tag"].transform("nunique") > 1]
    lines += ["## Tag fallbacks in use", "",
              "Line items where more than one XBRL tag supplied values.", "",
              "| Line item | Tag | Company-years |", "|---|---|---:|"]
    for r in multi.sort_values(["item", "company_years"], ascending=[True, False]).itertuples():
        lines.append(f"| {r.item} | `{r.tag}` | {r.company_years} |")
    lines.append("")
    return "\n".join(lines)


def write_report(text: str, validation: pd.DataFrame, companies: pd.DataFrame,
                 out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / "gate1_validation.md"
    csv = out_dir / "gate1_validation.csv"
    md.write_text(text)
    (validation.merge(companies[["cik", "ticker"]], on="cik")
     .sort_values(["ticker", "fiscal_year"])
     .to_csv(csv, index=False))
    return md, csv
