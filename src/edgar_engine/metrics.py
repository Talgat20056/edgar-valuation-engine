"""Per-company, per-fiscal-year metrics built from the Gate 1 statement tables.

Conventions (each is an accounting assumption):
- Values are as first reported in the original 10-K.
- Return ratios divide by the *average* of opening and closing balances: the period
  end and the same company's period end one year earlier. A company's first year, or
  a year after a gap, has no average, so its return ratios are left empty rather than
  mixing in year-end values.
- Growth rates compare with the period ending one year earlier and need a positive
  base; growth off a zero or negative base is not meaningful and is left empty.
- The same code runs on annual rows (`metrics`) and on quarterly TTM rows
  (`metrics_ttm`), where "one year earlier" is the TTM ending four quarters before.
"""
from __future__ import annotations

import math
import sqlite3
from pathlib import Path

import pandas as pd

STATUTORY_TAX_RATE_PRE_2018 = 0.35  # US federal rate before the 2017 tax reform
STATUTORY_TAX_RATE_FROM_2018 = 0.21
MAX_PLAUSIBLE_TAX_RATE = 0.50


def _ok(*xs) -> bool:
    return all(x is not None and not (isinstance(x, float) and math.isnan(x)) for x in xs)


def safe_div(a, b) -> float:
    if not _ok(a, b) or b == 0:
        return math.nan
    return a / b


# ---------------------------------------------------------------- building blocks

def gross_profit(revenue, gross_profit_tagged, cost_of_revenue) -> float:
    """Tagged gross profit, else revenue - cost of revenue. Filers with no cost-of-revenue
    line (e.g. railroads, some software companies) get no gross profit."""
    if _ok(gross_profit_tagged):
        return gross_profit_tagged
    if _ok(revenue, cost_of_revenue):
        return revenue - cost_of_revenue
    return math.nan


def pretax_income(total, domestic, foreign) -> float:
    """Tagged total, else domestic + foreign (some filers tag only the split)."""
    if _ok(total):
        return total
    if _ok(domestic, foreign):
        return domestic + foreign
    return math.nan


def ebit(operating_income, pretax, interest_expense) -> tuple[float, str | None]:
    """Operating income if reported. Many pharma and some industrial filers report no
    operating-income line; then EBIT = pretax income + interest expense, which also
    includes other non-operating items (investment income, FX, pension costs)."""
    if _ok(operating_income):
        return operating_income, "operating_income"
    if _ok(pretax, interest_expense):
        return pretax + interest_expense, "pretax + interest"
    return math.nan, None


def effective_tax_rate(income_tax, pretax, fiscal_year) -> tuple[float, str]:
    """Income tax / pretax income when that is between 0% and 50%. Otherwise (losses,
    one-off tax charges or benefits) the US statutory rate for that year is used."""
    if _ok(income_tax, pretax) and pretax > 0:
        rate = income_tax / pretax
        if 0 <= rate <= MAX_PLAUSIBLE_TAX_RATE:
            return rate, "effective"
    statutory = STATUTORY_TAX_RATE_FROM_2018 if fiscal_year >= 2018 else STATUTORY_TAX_RATE_PRE_2018
    return statutory, "statutory"


def total_debt(debt_current, short_term_borrowings, ltd_current, ltd_due_next_12m,
               long_term_debt) -> tuple[float, str]:
    """Interest-bearing debt = current debt + long-term debt (excludes lease liabilities).

    Current debt is DebtCurrent if tagged; otherwise short-term borrowings plus the
    current portion of long-term debt, using the debt-maturity note's next-12-months
    amount as a proxy when the current portion has a company-specific tag.
    If no debt line is tagged at all, debt is taken as zero. If current debt is tagged
    but long-term debt is not (company-specific tag), total debt is left empty.
    """
    notes = []
    if _ok(debt_current):
        current = debt_current
    else:
        current = short_term_borrowings if _ok(short_term_borrowings) else 0.0
        if _ok(ltd_current):
            current += ltd_current
        elif _ok(ltd_due_next_12m):
            current += ltd_due_next_12m
            notes.append("current portion from maturity note")
    any_tag = any(_ok(x) for x in (debt_current, short_term_borrowings, ltd_current,
                                   ltd_due_next_12m, long_term_debt))
    if _ok(long_term_debt):
        return current + long_term_debt, "; ".join(notes)
    if not any_tag:
        return 0.0, "no debt tagged (assumed 0)"
    return math.nan, "long-term debt not tagged"


def equity_incl_nci(total_equity, stockholders_equity, nci) -> float:
    if _ok(total_equity):
        return total_equity
    if _ok(stockholders_equity):
        return stockholders_equity + (nci if _ok(nci) else 0.0)
    return math.nan


def invested_capital(debt, equity, cash) -> float:
    """Financing view: debt + equity (incl. NCI) - cash and equivalents. Marketable
    securities are not subtracted, so cash-rich companies show lower ROIC than
    sources that net all liquid investments."""
    if not _ok(debt, equity, cash):
        return math.nan
    return debt + equity - cash


def free_cash_flow(cfo, capex, capex_leased_equipment) -> float:
    """CFO - capital expenditure (tagged as positive payments). Capex includes purchases
    of equipment leased to customers when tagged (captive-finance filers): those are
    long-lived asset purchases, and Yahoo Finance counts them the same way."""
    if not _ok(cfo, capex):
        return math.nan
    return cfo - capex - (capex_leased_equipment if _ok(capex_leased_equipment) else 0.0)


def dupont(net_income, revenue, avg_assets, avg_equity) -> dict[str, float]:
    """3-step DuPont: ROE = net margin x asset turnover x equity multiplier.
    With zero or negative average equity, ROE is not meaningful and is left empty."""
    margin = safe_div(net_income, revenue)
    turnover = safe_div(revenue, avg_assets)
    multiplier = safe_div(avg_assets, avg_equity) if _ok(avg_equity) and avg_equity > 0 else math.nan
    return {"net_margin": margin, "asset_turnover": turnover,
            "equity_multiplier": multiplier, "roe": margin * turnover * multiplier}


def roic(nopat, avg_invested_capital) -> float:
    if not _ok(nopat, avg_invested_capital) or avg_invested_capital <= 0:
        return math.nan
    return nopat / avg_invested_capital


def growth(current, previous) -> float:
    if not _ok(current, previous) or previous <= 0:
        return math.nan
    return current / previous - 1


def cagr(current, base, years: int) -> float:
    if not _ok(current, base) or base <= 0 or current <= 0:
        return math.nan
    return (current / base) ** (1 / years) - 1


# ---------------------------------------------------------------- table builder

def load_fundamentals(db_path: Path) -> pd.DataFrame:
    with sqlite3.connect(db_path) as conn:
        inc = pd.read_sql("SELECT * FROM income_statement", conn)
        bal = pd.read_sql("SELECT * FROM balance_sheet", conn)
        cf = pd.read_sql("SELECT * FROM cash_flow", conn)
    shared = ["fiscal_year", "fy_sec", "accn_10k", "filed_10k"]
    df = (inc.merge(bal.drop(columns=shared), on=["cik", "period_end"], suffixes=("", "_bs"))
             .merge(cf.drop(columns=shared), on=["cik", "period_end"], suffixes=("", "_cf")))
    df["available_date"] = df[["available_date", "available_date_bs", "available_date_cf"]].max(axis=1)
    return df.drop(columns=["available_date_bs", "available_date_cf"])


def _row_metrics(r: dict) -> dict:
    gp = gross_profit(r["revenue"], r["gross_profit"], r["cost_of_revenue"])
    pti = pretax_income(r["pretax_income"], r["pretax_domestic"], r["pretax_foreign"])
    e, e_src = ebit(r["operating_income"], pti, r["interest_expense"])
    rate, rate_src = effective_tax_rate(r["income_tax"], pti, r["fiscal_year"])
    debt, debt_note = total_debt(r["debt_current"], r["short_term_borrowings"],
                                 r["ltd_current"], r["ltd_due_next_12m"], r["long_term_debt"])
    eq = equity_incl_nci(r["total_equity"], r["stockholders_equity"], r["noncontrolling_interest"])
    da = r["depreciation_amortization"]
    return {
        "gross_profit_calc": gp, "pretax_calc": pti, "ebit": e, "ebit_source": e_src,
        "ebitda": e + da if _ok(e, da) else math.nan,
        "tax_rate": rate, "tax_rate_source": rate_src,
        "nopat": e * (1 - rate) if _ok(e) else math.nan,
        "total_debt": debt, "debt_note": debt_note, "equity_incl_nci": eq,
        "invested_capital": invested_capital(debt, eq, r["cash"]),
        "fcf": free_cash_flow(r["cfo"], r["capex"], r["capex_leased_equipment"]),
    }


def years_back_index(df: pd.DataFrame, years: int, tol_days: int = 10) -> pd.Series:
    """For each row, the index of the same company's row ending `years` years earlier
    (within `tol_days`, which absorbs 52/53-week calendars), or NaN if there is none.
    Works for annual rows and for quarterly TTM rows alike."""
    ends = pd.to_datetime(df["period_end"])
    target = ends - pd.DateOffset(years=years)
    out = pd.Series(float("nan"), index=df.index)
    for _, g in df.groupby("cik"):
        g_ends = ends[g.index]
        for i in g.index:
            gap = (g_ends - target[i]).abs()
            j = gap.idxmin()
            if gap[j] <= pd.Timedelta(days=tol_days) and j != i:
                out[i] = j
    return out


def compute_metrics(fund: pd.DataFrame) -> pd.DataFrame:
    df = fund.sort_values(["cik", "period_end"]).reset_index(drop=True)
    df = pd.concat([df, pd.DataFrame([_row_metrics(r) for r in df.to_dict("records")])], axis=1)

    one_back, three_back_idx = years_back_index(df, 1), years_back_index(df, 3)

    def prev(col, idx=one_back):
        vals = df[col].reindex(idx.dropna().astype(int)).to_numpy()
        out = pd.Series(float("nan"), index=df.index)
        out[idx.dropna().index] = vals
        return out

    avg = lambda col: (df[col] + prev(col)) / 2

    def avg_positive(col):
        """Average only when both balances are positive: if equity crosses zero
        (buyback-heavy filers), the average can be tiny and ROE explodes."""
        both_pos = (df[col] > 0) & (prev(col) > 0)
        return avg(col).where(both_pos)

    df["avg_assets"] = avg("total_assets")
    df["avg_equity"] = avg_positive("stockholders_equity")  # parent equity, matching parent NI
    df["avg_invested_capital"] = avg_positive("invested_capital")

    rows = []
    for r in df.to_dict("records"):
        d = dupont(r["net_income"], r["revenue"], r["avg_assets"], r["avg_equity"])
        rows.append({
            **d,
            "gross_margin": safe_div(r["gross_profit_calc"], r["revenue"]),
            "ebit_margin": safe_div(r["ebit"], r["revenue"]),
            "ebitda_margin": safe_div(r["ebitda"], r["revenue"]),
            "fcf_margin": safe_div(r["fcf"], r["revenue"]),
            "roic": roic(r["nopat"], r["avg_invested_capital"]),
        })
    df = pd.concat([df, pd.DataFrame(rows)], axis=1)

    for col in ("revenue", "net_income", "fcf", "eps_diluted"):
        df[f"{col}_growth"] = [growth(c, p) for c, p in zip(df[col], prev(col))]
    three_back = prev("revenue", three_back_idx)
    df["revenue_cagr_3y"] = [cagr(c, b, 3) for c, b in zip(df["revenue"], three_back)]

    keep = [
        "cik", "fiscal_year", "period_end", "available_date",
        *(["basis"] if "basis" in df.columns else []),
        "revenue", "gross_profit_calc", "ebit", "ebit_source", "ebitda", "net_income",
        "eps_diluted", "shares_diluted", "cfo", "capex", "capex_leased_equipment", "fcf",
        "depreciation_amortization",
        "cash", "total_debt", "debt_note", "equity_incl_nci", "stockholders_equity",
        "noncontrolling_interest", "invested_capital", "tax_rate", "tax_rate_source", "nopat",
        "gross_margin", "ebit_margin", "ebitda_margin", "net_margin", "fcf_margin",
        "asset_turnover", "equity_multiplier", "roe", "roic",
        "revenue_growth", "net_income_growth", "fcf_growth", "eps_diluted_growth",
        "revenue_cagr_3y",
    ]
    return df[keep].rename(columns={"gross_profit_calc": "gross_profit"})
