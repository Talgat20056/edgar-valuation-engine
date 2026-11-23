"""Data access for the Streamlit app (app/streamlit_app.py).

Everything here is a plain function over the SQLite database so it can be unit-tested
without Streamlit. The app adds no new financial logic: statements come from the
Gate 1 tables, the DCF is edgar_engine.dcf, comps are the Gate 2 `comps` table, and
the backtest is a deterministic recomputation of the configurations logged in
reports/gate3_runs.jsonl (it is not logged again because nothing is changed).
"""
from __future__ import annotations

import json
import math
import sqlite3
from pathlib import Path

import pandas as pd

from . import config
from .backtest import growth_path
from .dcf import DCFInputs, run_dcf
from .prices import shares_at

# (column, label, kind) per statement; kind: "usd" in $ millions, "shares" in millions,
# "per_share" in $.
STATEMENTS: dict[str, tuple[str, list[tuple[str, str, str]]]] = {
    "Income statement": ("income_statement", [
        ("revenue", "Revenue", "usd"),
        ("cost_of_revenue", "Cost of revenue", "usd"),
        ("gross_profit", "Gross profit", "usd"),
        ("operating_income", "Operating income", "usd"),
        ("interest_expense", "Interest expense", "usd"),
        ("pretax_income", "Pretax income", "usd"),
        ("income_tax", "Income tax", "usd"),
        ("net_income", "Net income (parent)", "usd"),
        ("net_income_nci", "Net income to non-controlling interest", "usd"),
        ("eps_diluted", "Diluted EPS ($, as reported)", "per_share"),
        ("shares_diluted", "Diluted shares (m, as reported)", "shares"),
    ]),
    "Balance sheet": ("balance_sheet", [
        ("cash", "Cash and equivalents", "usd"),
        ("current_assets", "Current assets", "usd"),
        ("total_assets", "Total assets", "usd"),
        ("current_liabilities", "Current liabilities", "usd"),
        ("total_liabilities", "Total liabilities", "usd"),
        ("long_term_debt", "Long-term debt", "usd"),
        ("debt_current", "Current debt", "usd"),
        ("short_term_borrowings", "Short-term borrowings", "usd"),
        ("ltd_current", "Current portion of long-term debt", "usd"),
        ("temporary_equity", "Redeemable (temporary) equity", "usd"),
        ("stockholders_equity", "Shareholders' equity (parent)", "usd"),
        ("noncontrolling_interest", "Non-controlling interest", "usd"),
        ("total_equity", "Total equity", "usd"),
        ("liabilities_and_equity", "Liabilities and equity", "usd"),
    ]),
    "Cash flow": ("cash_flow", [
        ("cfo", "Cash from operations", "usd"),
        ("capex", "Capital expenditure", "usd"),
        ("capex_leased_equipment", "Equipment leased to others", "usd"),
        ("depreciation_amortization", "Depreciation and amortization", "usd"),
        ("stock_based_comp", "Stock-based compensation", "usd"),
        ("dividends_paid", "Dividends paid", "usd"),
        ("share_repurchases", "Share repurchases", "usd"),
    ]),
}

# Ratios shown under the statements: (column, label, kind); kind "pct" or "x".
KEY_METRICS: list[tuple[str, str, str]] = [
    ("fcf", "Free cash flow ($m)", "usd"),
    ("gross_margin", "Gross margin", "pct"),
    ("ebit_margin", "EBIT margin", "pct"),
    ("net_margin", "Net margin", "pct"),
    ("fcf_margin", "FCF margin", "pct"),
    ("asset_turnover", "Asset turnover", "x"),
    ("equity_multiplier", "Equity multiplier", "x"),
    ("roe", "ROE", "pct"),
    ("roic", "ROIC", "pct"),
    ("revenue_growth", "Revenue growth", "pct"),
    ("revenue_cagr_3y", "Revenue CAGR, 3 years", "pct"),
]

SCALE = {"usd": 1e6, "shares": 1e6, "per_share": 1.0, "pct": 1.0, "x": 1.0}


def connect(db_path: Path = config.DB_PATH) -> sqlite3.Connection:
    if not Path(db_path).exists():
        raise FileNotFoundError(
            f"{Path(db_path).name} not found. Build it first: python -m edgar_engine.build "
            "and python -m edgar_engine.build_gate2")
    # Read-only, shared across Streamlit's script threads (no writes, so this is safe).
    return sqlite3.connect(f"{Path(db_path).resolve().as_uri()}?mode=ro", uri=True,
                           check_same_thread=False)


def companies(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql("SELECT cik, ticker, name, sector FROM companies ORDER BY ticker", conn)


def _pivot(df: pd.DataFrame, rows: list[tuple[str, str, str]], years: int) -> pd.DataFrame:
    """Line items as rows, the latest `years` fiscal years as columns (oldest first)."""
    df = df.sort_values("period_end").tail(years)
    out = {}
    for _, r in df.iterrows():
        out[f"FY{int(r['fiscal_year'])}"] = [
            r[col] / SCALE[kind] if col in r and pd.notna(r[col]) else math.nan
            for col, _, kind in rows]
    return pd.DataFrame(out, index=[label for _, label, _ in rows])


def statement(conn: sqlite3.Connection, cik: int, name: str, years: int = 10) -> pd.DataFrame:
    """One annual statement (10-K values as first reported) in $ millions."""
    table, rows = STATEMENTS[name]
    df = pd.read_sql(f"SELECT * FROM {table} WHERE cik = ?", conn, params=(int(cik),))
    return _pivot(df, rows, years)


def filing_dates(conn: sqlite3.Connection, cik: int, years: int = 10) -> pd.DataFrame:
    df = pd.read_sql("SELECT fiscal_year, period_end, filed_10k FROM income_statement "
                     "WHERE cik = ? ORDER BY period_end", conn, params=(int(cik),)).tail(years)
    return df.rename(columns={"fiscal_year": "Fiscal year", "period_end": "Period end",
                              "filed_10k": "10-K filed"})


def key_metrics(conn: sqlite3.Connection, cik: int, years: int = 10) -> pd.DataFrame:
    df = pd.read_sql("SELECT * FROM metrics WHERE cik = ?", conn, params=(int(cik),))
    return _pivot(df, KEY_METRICS, years)


def balance_check(conn: sqlite3.Connection, cik: int) -> pd.DataFrame:
    return pd.read_sql("SELECT fiscal_year, status, diff_pct, reason FROM bs_validation "
                       "WHERE cik = ? ORDER BY fiscal_year", conn, params=(int(cik),))


# ---------------------------------------------------------------- DCF

def dcf_base(conn: sqlite3.Connection, ticker: str) -> dict:
    """Inputs the DCF takes from filings: the latest 10-K with FCF, debt, cash and
    shares, plus the 3-year average FCF and revenue CAGR used as starting points.

    Shares are converted to today's split basis (as in dcf.inputs_from_db) so the
    per-share value is comparable with today's price.
    """
    m = pd.read_sql("SELECT m.* FROM metrics m JOIN companies c USING (cik) WHERE c.ticker = ? "
                    "ORDER BY m.period_end", conn, params=(ticker,))
    m = m[m["fcf"].notna()]
    if m.empty:
        raise ValueError(f"{ticker}: no fiscal year with free cash flow")
    last = m.iloc[-1]
    if pd.isna(last["total_debt"]) or pd.isna(last["cash"]) or pd.isna(last["shares_diluted"]):
        raise ValueError(f"{ticker} FY{int(last['fiscal_year'])}: missing debt, cash or shares, "
                         "so equity value cannot be computed")
    splits = pd.read_sql("SELECT * FROM splits WHERE ticker = ?", conn, params=(ticker,))
    comp = pd.read_sql("SELECT * FROM comps WHERE ticker = ? ORDER BY as_of DESC LIMIT 1",
                       conn, params=(ticker,))
    price_date = comp["price_date"].iloc[0] if len(comp) else last["period_end"]
    shares = shares_at(float(last["shares_diluted"]), str(last["available_date"]), price_date,
                       ticker, splits)
    last3 = m.tail(3)
    return {
        "fiscal_year": int(last["fiscal_year"]), "period_end": last["period_end"],
        "fcf_latest": float(last["fcf"]),
        # Average of the last three fiscal years, only when all three exist (as in Gate 3).
        "fcf_avg3": float(last3["fcf"].mean()) if len(last3) == 3 else math.nan,
        "revenue_cagr_3y": float(last["revenue_cagr_3y"]) if pd.notna(last["revenue_cagr_3y"]) else math.nan,
        "net_debt": float(last["total_debt"] - last["cash"]),
        "nci": float(last["noncontrolling_interest"]) if pd.notna(last["noncontrolling_interest"]) else 0.0,
        "diluted_shares": shares,
        "price": float(comp["price"].iloc[0]) if len(comp) else math.nan,
        "price_date": price_date,
        "market_cap": float(comp["market_cap"].iloc[0]) if len(comp) else math.nan,
        # Shares behind the market cap (latest cover page, see comps.py), to flag a
        # mismatch with the 10-K diluted count used for the per-share value.
        "market_shares": (float(comp["shares"].iloc[0]) if len(comp) and pd.notna(comp["shares"].iloc[0])
                          else math.nan),
    }


def share_mismatch(base: dict, tolerance: float = 0.10) -> float:
    """Relative gap between the DCF's diluted share count and the market-cap share
    count; NaN if within tolerance or unknown. When large, the per-share and
    total-value comparisons disagree (e.g. a spin-off or big buyback after year end)."""
    a, b = base["diluted_shares"], base.get("market_shares", math.nan)
    if not (math.isfinite(a) and math.isfinite(b)) or b <= 0:
        return math.nan
    gap = a / b - 1
    return gap if abs(gap) > tolerance else math.nan


def starting_growth(revenue_cagr_3y: float, terminal_growth: float,
                    floor: float = -0.05, cap: float = 0.15) -> tuple[float, ...]:
    """Starting point for the growth inputs, the Gate 3 rule: year-1 growth = 3-year
    revenue CAGR clipped to [floor, cap], fading linearly to terminal growth by year 5.
    Shown in the app as an editable starting point, not a forecast."""
    g1 = 0.0 if not math.isfinite(revenue_cagr_3y) else min(max(revenue_cagr_3y, floor), cap)
    return growth_path(g1, terminal_growth)


def implied_upside(equity_value: float, market_cap: float) -> float:
    """(implied equity - market value) / market value, from totals."""
    if not (math.isfinite(equity_value) and math.isfinite(market_cap)) or market_cap <= 0:
        return math.nan
    return equity_value / market_cap - 1


def sensitivity(base: dict, base_fcf: float, growth: tuple[float, ...],
                waccs: list[float], terminal_growths: list[float]) -> pd.DataFrame:
    """Value per share for each WACC (rows) x terminal growth (columns); empty where
    WACC <= terminal growth."""
    out = pd.DataFrame(index=[f"{w:.1%}" for w in waccs], columns=[f"{g:.1%}" for g in terminal_growths],
                       dtype=float)
    for w in waccs:
        for g in terminal_growths:
            if w <= g:
                continue
            r = run_dcf(DCFInputs(base_fcf=base_fcf, fcf_growth=growth, wacc=w, terminal_growth=g,
                                  net_debt=base["net_debt"], minority_interest=base["nci"],
                                  diluted_shares=base["diluted_shares"]))
            out.loc[f"{w:.1%}", f"{g:.1%}"] = r.value_per_share
    return out


# ---------------------------------------------------------------- comps

COMPS_COLUMNS = {
    "ticker": "Ticker", "basis": "Basis", "period_end": "Period end",
    "market_cap": "Market cap ($bn)", "enterprise_value": "EV ($bn)",
    "ev_ebitda": "EV/EBITDA", "ev_ebitda_vs_peers": "vs peers",
    "pe": "P/E", "pe_vs_peers": "vs peers ",
    "ev_sales": "EV/Sales", "ev_sales_vs_peers": "vs peers  ",
    "ev_note": "Note",
}


def comps_table(conn: sqlite3.Connection, sector: str) -> tuple[pd.DataFrame, str]:
    df = pd.read_sql("SELECT * FROM comps WHERE sector = ? ORDER BY market_cap DESC", conn,
                     params=(sector,))
    as_of = df["as_of"].max() if len(df) else ""
    df = df[list(COMPS_COLUMNS)].copy()
    for c in ("market_cap", "enterprise_value"):
        df[c] = df[c] / 1e9
    return df.rename(columns=COMPS_COLUMNS), as_of


def peer_medians(conn: sqlite3.Connection, sector: str) -> dict:
    df = pd.read_sql("SELECT ev_ebitda, pe, ev_sales FROM comps WHERE sector = ?", conn,
                     params=(sector,))
    return {c: float(df[c].median()) for c in df.columns}


# ---------------------------------------------------------------- backtest

def logged_runs(path: Path = config.REPORTS_DIR / "gate3_runs.jsonl") -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def latest_logged_summary(name: str, runs: list[dict]) -> dict:
    hits = [r for r in runs if r["config"]["name"] == name]
    return hits[-1]["summary"] if hits else {}


def matches_log(summary: dict, logged: dict, tol: float = 1e-9) -> bool:
    """True if a recomputed summary equals the last logged run of the same config."""
    keys = ("n_cohorts", "mean_spread", "t_spread", "hit_rate")
    return bool(logged) and all(
        abs(float(summary[k]) - float(logged[k])) <= tol for k in keys)


def backtest_results() -> list[dict]:
    """Recompute the pre-registered and exploratory configurations (about 10 seconds)."""
    from . import backtest as B
    data = B.load_data()
    return [B.run_config(cfg, data) for cfg in B.PREREGISTERED + B.EXPLORATORY]
