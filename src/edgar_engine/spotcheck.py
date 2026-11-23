"""Spot-check my metrics against Yahoo Finance (via yfinance) for 5 companies.

Fundamental metrics are compared for the same fiscal year using Yahoo's annual
statements. Multiples (built on my TTM figures from the latest 10-Q) are compared with
Yahoo's quote-page figures, which also use trailing twelve months. The "likely reason" for each gap comes from splitting the metric
into its parts (numerator vs denominator) and naming the part that differs.

Yahoo responses are cached under data/cache/yahoo/ (git-ignored).

Usage: python -m edgar_engine.spotcheck
"""
from __future__ import annotations

import json
import math
import sqlite3
import sys
from pathlib import Path

import pandas as pd

from . import config

TICKERS = ["AAPL", "MSFT", "JNJ", "KO", "CAT"]
CACHE_DIR = config.DATA_DIR / "cache" / "yahoo"
STATEMENTS = ("income_stmt", "cashflow", "balance_sheet",
              "quarterly_income_stmt", "quarterly_balance_sheet")
INFO_KEYS = ("currentPrice", "marketCap", "enterpriseValue", "trailingPE", "trailingEps",
             "enterpriseToEbitda", "enterpriseToRevenue", "ebitda", "totalRevenue",
             "sharesOutstanding", "mostRecentQuarter")
MATCH_PP = 0.002   # ratios within 0.2 percentage points count as a match
MATCH_REL = 0.01   # amounts and multiples within 1%


# ---------------------------------------------------------------- Yahoo data

def load_yahoo(ticker: str, refresh: bool = False) -> dict:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out = {}
    paths = {s: CACHE_DIR / f"{ticker}_{s}.csv" for s in STATEMENTS}
    info_path = CACHE_DIR / f"{ticker}_info.json"
    if refresh or not all(p.exists() for p in [*paths.values(), info_path]):
        import yfinance as yf
        t = yf.Ticker(ticker)
        for s, p in paths.items():
            getattr(t, s).to_csv(p)
        info = t.info
        info_path.write_text(json.dumps({k: info.get(k) for k in INFO_KEYS}))
    for s, p in paths.items():
        df = pd.read_csv(p, index_col=0)
        df.columns = pd.to_datetime(df.columns)
        out[s] = df
    out["info"] = json.loads(info_path.read_text())
    return out


def _col_for(df: pd.DataFrame, period_end: str, days: int = 15):
    target = pd.Timestamp(period_end)
    gaps = [(abs((c - target).days), c) for c in df.columns]
    gap, col = min(gaps)
    return col if gap <= days else None


def _get(df: pd.DataFrame, row: str, col) -> float:
    if col is None or row not in df.index:
        return math.nan
    v = df.at[row, col]
    return float(v) if pd.notna(v) else math.nan


def _prev_col(df: pd.DataFrame, col):
    earlier = sorted(c for c in df.columns if c < col)
    return earlier[-1] if earlier else None


# ---------------------------------------------------------------- comparison

def _gap(mine: float, public: float, kind: str) -> tuple[float, bool]:
    """kind 'pct': gap in percentage points; 'amt'/'x': relative gap."""
    if not (math.isfinite(mine) and math.isfinite(public)):
        return math.nan, False
    if kind == "pct":
        g = mine - public
        return g, abs(g) <= MATCH_PP
    g = mine / public - 1 if public else math.nan
    return g, math.isfinite(g) and abs(g) <= MATCH_REL


def _rel(a, b) -> str:
    return f"{a / b - 1:+.1%}" if b and math.isfinite(a) and math.isfinite(b) else "n/a"


def _bn(x) -> str:
    return f"${x / 1e9:,.1f}bn"


def spot_check_company(ticker: str, m: dict, comp: dict, y: dict) -> list[dict]:
    inc, cf, bs, info = y["income_stmt"], y["cashflow"], y["balance_sheet"], y["info"]
    col = _col_for(inc, m["period_end"])
    pcol = _prev_col(inc, col) if col is not None else None
    bcol, bpcol = _col_for(bs, m["period_end"]), None
    if bcol is not None:
        bpcol = _prev_col(bs, bcol)
    ccol = _col_for(cf, m["period_end"])
    fy = f"FY{m['fiscal_year']}"

    rev, rev_p = _get(inc, "Total Revenue", col), _get(inc, "Total Revenue", pcol)
    ni = _get(inc, "Net Income", col)
    rows = []

    # Each reason comes in two forms: `detail` quotes amounts on both sides (written only
    # to the git-ignored local report) and `words` names the cause without any figure,
    # because Yahoo's terms restrict redistributing its data.
    def add(metric, kind, mine, public, detail, words, period=fy):
        gap, match = _gap(mine, public, kind)
        if not math.isfinite(mine):
            reason = (detail, words)
        elif not math.isfinite(public):
            reason = ("Not available from Yahoo",) * 2
        else:
            reason = ("Match: same filed figures",) * 2 if match else (detail, words)
        rows.append({"ticker": ticker, "period": period, "metric": metric, "kind": kind,
                     "mine": mine, "public": public, "gap": gap, "match": match,
                     "likely_reason": reason[0], "reason_words": reason[1]})

    # Revenue growth
    add("Revenue growth", "pct", m["revenue_growth"], rev / rev_p - 1 if rev_p else math.nan,
        f"Revenue differs: mine {_bn(m['revenue'])} vs Yahoo {_bn(rev)}",
        "Revenue differs from Yahoo's")

    # Gross margin
    gp = _get(inc, "Gross Profit", col)
    if not math.isfinite(m["gross_margin"]):
        gm_reason = ("No gross-profit or cost-of-revenue line in the 10-K; Yahoo constructs one",) * 2
    else:
        gm_reason = (
            f"Yahoo's cost of revenue ({_bn(rev - gp)}) differs from the 10-K's tagged "
            f"cost of revenue ({_bn(m['revenue'] - m['gross_profit'])}); the "
            f"{_bn(abs(rev - gp - (m['revenue'] - m['gross_profit'])))} difference does not "
            f"match any single tagged line, so its source is not confirmed",
            "Yahoo's cost of revenue differs from the 10-K's tagged cost of revenue; the "
            "difference does not match any single tagged line, so its source is not confirmed")
    add("Gross margin", "pct", m["gross_margin"], gp / rev, *gm_reason)

    # Operating margin
    op = _get(inc, "Operating Income", col)
    op_reported = _get(inc, "Total Operating Income As Reported", col)
    if m["ebit_source"] == "pretax + interest":
        op_reason = ("No operating-income line in the 10-K; mine = pretax + interest "
                     f"({_bn(m['ebit'])}, includes non-operating items) vs Yahoo's own "
                     f"operating-income estimate {_bn(op)}",
                     "No operating-income line in the 10-K; mine = pretax + interest "
                     "(includes non-operating items), Yahoo uses its own operating-income estimate")
    elif abs(op_reported - m["ebit"]) <= MATCH_REL * abs(m["ebit"]):
        op_reason = (f"Yahoo's operating income adds back {_bn(op - op_reported)} of special "
                     f"charges; its as-reported figure ({_bn(op_reported)}) matches mine",
                     "Yahoo's operating income adds back special charges; its as-reported "
                     "figure matches mine")
    else:
        op_reason = (f"Operating income differs: mine {_bn(m['ebit'])} vs Yahoo {_bn(op)}",
                     "Operating income differs from Yahoo's")
    add("Operating (EBIT) margin", "pct", m["ebit_margin"], op / rev, *op_reason)

    # Yahoo's EBIT definition (used by its EBITDA and here for its ROIC)
    y_ebit = _get(inc, "EBIT", col)
    y_pti, y_int = _get(inc, "Pretax Income", col), _get(inc, "Interest Expense", col)
    my_ebit_name = "operating income" if m["ebit_source"] == "operating_income" else "EBIT"
    if math.isfinite(y_int) and abs(y_pti + y_int - y_ebit) <= MATCH_REL * abs(y_ebit):
        ebit_def = (f"Yahoo EBIT = pretax + interest ({_bn(y_ebit)}), which includes "
                    f"{_bn(y_ebit - m['ebit'])} of non-operating items vs my "
                    f"{my_ebit_name} ({_bn(m['ebit'])})",
                    f"Yahoo EBIT = pretax + interest, which includes non-operating items; "
                    f"mine is {my_ebit_name}")
    else:
        ebit_def = (f"EBIT mine {_bn(m['ebit'])} vs Yahoo {_bn(y_ebit)}",
                    "EBIT defined differently")

    # Net margin
    add("Net margin", "pct", m["net_margin"], ni / rev,
        f"Net income differs: mine {_bn(m['net_income'])} vs Yahoo {_bn(ni)}",
        "Net income differs from Yahoo's")

    # ROE, same formula on Yahoo statements
    eq, eq_p = _get(bs, "Stockholders Equity", bcol), _get(bs, "Stockholders Equity", bpcol)
    y_avg_eq = (eq + eq_p) / 2
    roe_reason = ((f"Average equity differs: mine {_bn(m['avg_equity'])} vs Yahoo {_bn(y_avg_eq)}",
                   "Average equity differs from Yahoo's")
                  if math.isfinite(m["avg_equity"]) else ("Equity crossed zero; ROE left empty",) * 2)
    add("ROE (avg equity)", "pct", m["roe"], ni / y_avg_eq, *roe_reason)

    # ROIC, Yahoo's own invested capital and tax rate
    ic, ic_p = _get(bs, "Invested Capital", bcol), _get(bs, "Invested Capital", bpcol)
    y_tax = _get(inc, "Tax Rate For Calcs", col)
    y_roic = y_ebit * (1 - y_tax) / ((ic + ic_p) / 2)
    roic_detail = (f"Invested capital: Yahoo's (debt + equity, cash not netted) averages "
                   f"{_bn((ic + ic_p) / 2)} vs mine {_bn(m['avg_invested_capital'])} (net of cash)")
    roic_words = "Invested capital: Yahoo's is debt + equity with cash not netted; mine is net of cash"
    if abs(m["nopat"] - y_ebit * (1 - y_tax)) > MATCH_REL * abs(m["nopat"]):
        roic_detail += f"; NOPAT mine {_bn(m['nopat'])} vs Yahoo {_bn(y_ebit * (1 - y_tax))} ({ebit_def[0]})"
        roic_words += f"; NOPAT also differs ({ebit_def[1]})"
    add("ROIC", "pct", m["roic"], y_roic, roic_detail, roic_words)

    # FCF
    y_cfo, y_capex = _get(cf, "Operating Cash Flow", ccol), -_get(cf, "Capital Expenditure", ccol)
    my_capex = m["capex"] + (m["capex_leased_equipment"] if pd.notna(m["capex_leased_equipment"]) else 0)
    y_ppe, y_intang = -_get(cf, "Purchase Of PPE", ccol), -_get(cf, "Purchase Of Intangibles", ccol)
    if abs(m["cfo"] - y_cfo) <= MATCH_REL * abs(y_cfo) and math.isfinite(y_intang) \
            and abs(my_capex + y_intang - y_capex) <= MATCH_REL * y_capex:
        fcf_reason = (f"Same CFO; Yahoo's capex ({_bn(y_capex)}) adds {_bn(y_intang)} of "
                      f"intangible-asset purchases to PP&E ({_bn(y_ppe)}); mine is PP&E only",
                      "Same CFO; Yahoo's capex adds intangible-asset purchases to PP&E; "
                      "mine is PP&E only")
    else:
        fcf_reason = (f"CFO mine {_bn(m['cfo'])} vs Yahoo {_bn(y_cfo)}; capex mine "
                      f"{_bn(my_capex)} vs Yahoo {_bn(y_capex)}",
                      "Cash from operations or capex differs from Yahoo's")
    add("Free cash flow", "amt", m["fcf"], _get(cf, "Free Cash Flow", ccol), *fcf_reason)

    # EBITDA
    y_da = _get(inc, "Reconciled Depreciation", col)
    da = m["depreciation_amortization"]
    ebitda_detail, ebitda_words = ebit_def
    if abs(da - y_da) > MATCH_REL * abs(y_da):
        ebitda_detail += f"; D&A mine {_bn(da)} vs Yahoo {_bn(y_da)}"
        ebitda_words += "; D&A also differs"
    add("EBITDA", "amt", m["ebitda"], _get(inc, "EBITDA", col), ebitda_detail, ebitda_words)

    # Multiples: my TTM (latest 10-Q) vs Yahoo's quote page (TTM, current share count)
    q_end = pd.Timestamp(info["mostRecentQuarter"], unit="s").date() if info.get("mostRecentQuarter") else None
    same_period = q_end is not None and abs((pd.Timestamp(q_end) - pd.Timestamp(comp["period_end"])).days) <= 15
    period_note = ("same TTM period" if same_period else
                   f"my TTM to {comp['period_end']} vs Yahoo TTM to {q_end}")
    share_note = (f"market cap {_rel(comp['market_cap'], info['marketCap'])}: shares mine "
                  f"{comp['shares'] / 1e9:.3f}bn ({comp['shares_source']}) vs Yahoo "
                  f"{info['sharesOutstanding'] / 1e9:.3f}bn")
    same_mcap = abs(comp["market_cap"] / info["marketCap"] - 1) <= MATCH_REL
    share_words = ("same share count as Yahoo" if same_mcap else
                   "market cap differs because the share counts differ")
    # EV bridge: my net claims (debt - cash + NCI) vs Yahoo's (EV - market cap)
    my_claims = comp["enterprise_value"] - comp["market_cap"]
    y_claims = info["enterpriseValue"] - info["marketCap"]
    nci = m.get("noncontrolling_interest")
    qb = y["quarterly_balance_sheet"]
    qb_col = max(qb.columns) if len(qb.columns) else None
    y_leases = _get(qb, "Capital Lease Obligations", qb_col)
    claims_note = f"debt net of cash mine {_bn(my_claims)} vs Yahoo {_bn(y_claims)}"
    same_claims = abs(my_claims - y_claims) <= MATCH_REL * info["enterpriseValue"]
    claims_words = ("similar debt net of cash (within the match tolerance)" if same_claims
                    else "debt net of cash differs")
    if pd.notna(nci) and nci and abs(my_claims - nci - y_claims) <= MATCH_REL * info["enterpriseValue"]:
        claims_note += f"; the gap is my non-controlling interest ({_bn(nci)}), which Yahoo does not add"
        claims_words = ("debt net of cash differs by my non-controlling interest, which Yahoo "
                        "does not add")
    elif math.isfinite(y_leases) and y_leases > 0:
        claims_note += (f"; Yahoo's total debt includes {_bn(y_leases)} of finance leases, which "
                        f"I exclude (the rest of the gap is not reconciled)")
        if not same_claims:
            claims_words += (": Yahoo's total debt includes finance leases, which I exclude "
                             "(the rest of the gap is not reconciled)")
    ev_note = f"EV {_rel(comp['enterprise_value'], info['enterpriseValue'])} ({share_note}; {claims_note})"
    ev_words = f"EV: {share_words}; {claims_words}"
    m_label = f"TTM to {comp['period_end']}"

    # Yahoo's P/E is price / TTM EPS; mine is market value / TTM net income (totals).
    y_ni = info["marketCap"] / info["trailingPE"] if info.get("trailingPE") else math.nan
    pe_method = ("Yahoo divides price by TTM diluted EPS (weighted-average diluted shares over "
                 "the year), I divide market value (current shares outstanding) by TTM net income")
    add("P/E", "x", comp["pe"], info.get("trailingPE") or math.nan,
        f"{period_note}: TTM net income mine {_bn(comp['net_income'])} vs Yahoo-implied "
        f"{_bn(y_ni)}: {pe_method}; {share_note}",
        f"{period_note}: {pe_method}; {share_words}",
        period=m_label)

    # Yahoo's quote EBITDA: reported or normalized, summed over its last 4 quarters?
    y_ttm_ebitda = (info["enterpriseValue"] / info["enterpriseToEbitda"]
                    if info.get("enterpriseToEbitda") else math.nan)
    qi = y["quarterly_income_stmt"]
    last4 = sorted(qi.columns)[-4:]
    q_sum = lambda row: qi.loc[row, last4].sum() if row in qi.index and qi.loc[row, last4].notna().all() else math.nan
    rep4, norm4 = q_sum("EBITDA"), q_sum("Normalized EBITDA")
    close = lambda a, b: math.isfinite(a) and math.isfinite(b) and abs(a / b - 1) <= 0.02
    if close(y_ttm_ebitda, norm4) and not close(y_ttm_ebitda, rep4):
        ebitda_note = (f"Yahoo's quote uses normalized EBITDA ({_bn(norm4)}, excludes unusual "
                       f"items); its reported EBITDA for the same 4 quarters is {_bn(rep4)}")
        ebitda_words = ("Yahoo's quote uses normalized EBITDA (excludes unusual items) rather "
                        "than its reported EBITDA for the same 4 quarters")
        if close(comp["ebitda"], rep4):
            ebitda_note += ", equal to mine"
            ebitda_words += ", which equals mine"
    elif not close(comp["ebitda"], y_ttm_ebitda):
        ebitda_note = ebitda_words = ("EBITDA defined differently; Yahoo's EBIT includes "
                                      "non-operating items, see the EBITDA row")
    else:
        ebitda_note = ebitda_words = "same EBITDA"
    add("EV/EBITDA", "x", comp["ev_ebitda"], info.get("enterpriseToEbitda") or math.nan,
        f"{period_note}: TTM EBITDA mine {_bn(comp['ebitda'])} vs Yahoo {_bn(y_ttm_ebitda)} "
        f"({ebitda_note}); {ev_note}",
        f"{period_note}: {ebitda_words}; {ev_words}", period=m_label)
    same_rev = close(comp["revenue"], info["totalRevenue"])
    add("EV/Sales", "x", comp["ev_sales"], info.get("enterpriseToRevenue") or math.nan,
        f"{period_note}: TTM revenue mine {_bn(comp['revenue'])} vs Yahoo "
        f"{_bn(info['totalRevenue'])}; {ev_note}",
        f"{period_note}: {'same' if same_rev else 'different'} TTM revenue; {ev_words}",
        period=m_label)
    return rows


def run(refresh: bool = False) -> pd.DataFrame:
    with sqlite3.connect(config.DB_PATH) as conn:
        metrics = pd.read_sql("SELECT m.*, c.ticker FROM metrics m JOIN companies c USING (cik)", conn)
        comps = pd.read_sql("SELECT * FROM comps", conn)
    rows = []
    for t in TICKERS:
        comp = comps[comps["ticker"] == t].iloc[0].to_dict()
        # Annual metrics: latest fiscal year public on the comps date
        mt = metrics[(metrics["ticker"] == t) & (metrics["available_date"] <= comp["as_of"])]
        mt = mt.sort_values("period_end")
        m, prev = mt.iloc[-1].to_dict(), mt.iloc[-2]
        m["avg_equity"] = (m["stockholders_equity"] + prev["stockholders_equity"]) / 2 \
            if m["stockholders_equity"] > 0 and prev["stockholders_equity"] > 0 else math.nan
        m["avg_invested_capital"] = (m["invested_capital"] + prev["invested_capital"]) / 2
        rows += spot_check_company(t, m, comp, load_yahoo(t, refresh))
    return pd.DataFrame(rows)


def _fmt(v, kind) -> str:
    if not math.isfinite(v):
        return "n/a"
    return {"pct": f"{v:.1%}", "amt": _bn(v), "x": f"{v:.1f}x"}[kind]


def _fmt_gap(g, kind) -> str:
    if not math.isfinite(g):
        return "n/a"
    return f"{g * 100:+.1f} pp" if kind == "pct" else f"{g:+.1%}"


def to_markdown(df: pd.DataFrame, as_of: str, public: bool) -> str:
    """public=True leaves out Yahoo's figures (its terms restrict redistribution):
    only my figure, the gap and the reason in words are shown."""
    if public:
        # Guard: a public reason must not quote any amount, share count or ratio.
        leaked = df[df["reason_words"].str.contains(r"\$|\d+(?:\.\d+)?(?:bn|x|%)", regex=True)]
        if not leaked.empty:
            raise ValueError(f"public reasons quote figures: {leaked['reason_words'].tolist()}")
    n, matched = len(df), int(df["match"].sum())
    lines = [
        "# Gate 2 – Spot check against Yahoo Finance", "",
        f"Comparison with Yahoo Finance (via yfinance) annual statements and quote data, "
        f"prices as of {as_of}. My figures come from the companies' SEC XBRL filings.",
        "Ratios: gap in percentage points (mine − public). Amounts and multiples: relative gap.",
        f"Match = within {MATCH_PP * 100:.1f} pp or {MATCH_REL:.0%}. "
        f"**{matched} of {n} rows match.**", "",
    ]
    if public:
        lines += ["Yahoo's own figures are not reproduced here: each row shows my figure, the "
                  "gap and the reason in words. The full side-by-side table is kept locally.", "",
                  "| Ticker | Period | Metric | Mine | Gap vs Yahoo | Likely reason |",
                  "|---|---|---|---:|---:|---|"]
    else:
        lines += ["| Ticker | Period | Metric | Mine | Public | Gap | Likely reason |",
                  "|---|---|---|---:|---:|---:|---|"]
    for r in df.itertuples():
        public_col = "" if public else f"{_fmt(r.public, r.kind)} | "
        reason = r.reason_words if public else r.likely_reason
        lines.append(f"| {r.ticker} | {r.period} | {r.metric} | {_fmt(r.mine, r.kind)} | "
                     f"{public_col}{_fmt_gap(r.gap, r.kind)} | {reason} |")
    lines += ["", "Independent analysis using public data. Not affiliated with or endorsed by "
              "the companies named. Not investment advice.", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    refresh = "--refresh" in (argv or sys.argv[1:])
    df = run(refresh)
    with sqlite3.connect(config.DB_PATH) as conn:
        as_of = conn.execute("SELECT MAX(as_of) FROM comps").fetchone()[0]
    out = config.REPORTS_DIR / "gate2_spotcheck.md"
    out.write_text(to_markdown(df, as_of, public=True))
    private = config.PROJECT_ROOT / "private" / "gate2_spotcheck_full.md"  # git-ignored
    private.parent.mkdir(exist_ok=True)
    private.write_text(to_markdown(df, as_of, public=False))
    print(out.relative_to(config.PROJECT_ROOT), "and", private.relative_to(config.PROJECT_ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
