"""EDGAR Valuation Engine – Streamlit app.

Run: PYTHONPATH=src streamlit run app/streamlit_app.py
Needs data/edgar.db, built locally by edgar_engine.build and edgar_engine.build_gate2.
"""
from __future__ import annotations

import math

import altair as alt
import pandas as pd
import streamlit as st

from edgar_engine import app_data as D
from edgar_engine.dcf import DCFInputs, run_dcf

st.set_page_config(page_title="EDGAR Valuation Engine", layout="wide")

POS, NEG, NEUTRAL = "#2a78d6", "#e34948", "#898781"   # diverging poles, gray reference


@st.cache_resource
def _conn():
    return D.connect()


@st.cache_data
def _companies():
    return D.companies(_conn())


@st.cache_data(show_spinner="Recomputing the logged backtest runs (about 10 seconds)…")
def _backtest():
    results = D.backtest_results()
    runs = D.logged_runs()
    out = []
    for r in results:
        cfg = r["config"]
        out.append({"name": cfg.name, "preregistered": cfg.preregistered, "nw_lags": cfg.nw_lags,
                    "summary": r["summary"], "early": r["summary_early"], "late": r["summary_late"],
                    "per_cohort": r["per_cohort"],
                    "matches_log": D.matches_log(r["summary"], D.latest_logged_summary(cfg.name, runs))})
    return out


def money_bn(x: float) -> str:
    return "n/a" if not math.isfinite(x) else f"${x / 1e9:,.1f}bn"


def fmt_table(df: pd.DataFrame, kinds: list[str]) -> pd.DataFrame:
    """Format rows by kind: usd/shares with thousands separators, pct, multiples."""
    def f(v, k):
        if pd.isna(v):
            return "–"
        return {"usd": f"{v:,.0f}", "shares": f"{v:,.0f}", "per_share": f"{v:,.2f}",
                "pct": f"{v:.1%}", "x": f"{v:.2f}x"}[k]
    return pd.DataFrame([[f(v, k) for v in row] for row, k in zip(df.values, kinds)],
                        index=df.index, columns=df.columns)


# ---------------------------------------------------------------- sidebar

try:
    comp = _companies()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

st.sidebar.title("EDGAR Valuation Engine")
sectors = sorted(comp["sector"].unique())
sector = st.sidebar.selectbox("Sector", ["All sectors"] + sectors)
pool = comp if sector == "All sectors" else comp[comp["sector"] == sector]
labels = {r.ticker: f"{r.ticker} – {r.name}" for r in pool.itertuples()}
default = list(labels).index("AAPL") if "AAPL" in labels else 0
ticker = st.sidebar.selectbox("Company", list(labels), index=default, format_func=labels.get)
row = comp[comp["ticker"] == ticker].iloc[0]
years = st.sidebar.slider("Fiscal years shown", 3, 16, 8)
st.sidebar.caption("Source: SEC EDGAR XBRL (10-K, as first reported); prices from Yahoo "
                   "Finance via yfinance. Independent analysis using public data. Not "
                   "affiliated with or endorsed by the companies shown. Not investment advice.")

st.title(f"{row['name']} ({ticker})")
st.caption(f"{row['sector']} · CIK {int(row['cik'])}")

tab_fs, tab_dcf, tab_comps, tab_bt = st.tabs(["3 statements", "DCF", "Comps", "Backtest"])

# ---------------------------------------------------------------- statements

with tab_fs:
    conn = _conn()
    st.markdown("Annual 10-K figures **as first reported**, in $ millions unless stated. "
                "Each value is the one in the filing for that year, not later restatements.")
    for name, (_, rows) in D.STATEMENTS.items():
        st.subheader(name)
        df = D.statement(conn, row["cik"], name, years)
        st.dataframe(fmt_table(df, [k for _, _, k in rows]), width="stretch")
    st.subheader("Key metrics (DuPont, ROIC, FCF)")
    km = D.key_metrics(conn, row["cik"], years)
    st.dataframe(fmt_table(km, [k for _, _, k in D.KEY_METRICS]), width="stretch")
    st.caption("FCF = cash from operations − capex (incl. equipment leased to others). "
               "Return ratios use the average of opening and closing balances and are "
               "left empty when either is negative.")
    with st.expander("Filing dates and balance-sheet check"):
        c1, c2 = st.columns(2)
        c1.dataframe(D.filing_dates(conn, row["cik"], years), hide_index=True, width="stretch")
        bc = D.balance_check(conn, row["cik"]).tail(years)
        bc["diff_pct"] = bc["diff_pct"].map(lambda v: "–" if pd.isna(v) else f"{v:.3%}")
        c2.dataframe(bc.rename(columns={"fiscal_year": "Fiscal year", "status": "Assets = L + E",
                                        "diff_pct": "Gap", "reason": "Reason"}),
                     hide_index=True, width="stretch")

# ---------------------------------------------------------------- DCF

with tab_dcf:
    try:
        base = D.dcf_base(_conn(), ticker)
    except ValueError as e:
        st.warning(f"DCF not available: {e}")
        base = None
    if base:
        st.markdown(f"Five-year free-cash-flow DCF from the FY{base['fiscal_year']} 10-K "
                    f"(period end {base['period_end']}). **Every input below is yours to set**; "
                    "the starting values follow the Gate 3 rule (3-year revenue CAGR clipped "
                    "to −5%…+15%, fading to terminal growth) and are not a forecast.")
        c1, c2, c3 = st.columns(3)
        choice = c1.radio("Base FCF", ["Latest fiscal year", "3-year average"], horizontal=True,
                          disabled=not math.isfinite(base["fcf_avg3"]))
        base_fcf = base["fcf_latest"] if choice == "Latest fiscal year" else base["fcf_avg3"]
        # Inputs are entered in percent and converted to decimals.
        wacc = c2.slider("WACC (%)", 4.0, 15.0, 8.0, 0.25, format="%.2f%%") / 100
        gT = c3.slider("Terminal growth (%)", 0.0, 4.0, 2.5, 0.25, format="%.2f%%") / 100
        start = D.starting_growth(base["revenue_cagr_3y"], gT)
        st.markdown("FCF growth by year (%)")
        gcols = st.columns(5)
        # Keys depend on ticker and terminal growth so the starting values refresh with them.
        growth = tuple(gcols[i].number_input(f"Year {i + 1}", -30.0, 50.0, round(start[i] * 100, 2), 0.5,
                                             format="%.2f", key=f"g{i}-{ticker}-{gT}") / 100
                       for i in range(5))
        if wacc <= gT:
            st.error("WACC must be above terminal growth.")
        else:
            res = run_dcf(DCFInputs(base_fcf=base_fcf, fcf_growth=growth, wacc=wacc,
                                    terminal_growth=gT, net_debt=base["net_debt"],
                                    minority_interest=base["nci"],
                                    diluted_shares=base["diluted_shares"]))
            up = D.implied_upside(res.equity_value, base["market_cap"])
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Value per share", f"${res.value_per_share:,.2f}")
            m2.metric("Price", f"${base['price']:,.2f}" if math.isfinite(base["price"]) else "n/a",
                      help=f"Close on {base['price_date']}")
            m3.metric("Gap vs market cap", "n/a" if not math.isfinite(up) else f"{up:+.0%}",
                      help="Implied equity value / market capitalization − 1, from totals")
            m4.metric("Terminal value / EV", f"{res.terminal_share_of_ev:.0%}")
            mis = D.share_mismatch(base)
            if math.isfinite(mis):
                st.warning(
                    f"Share counts disagree by {mis:+.0%}: the FY{base['fiscal_year']} 10-K diluted count "
                    f"({base['diluted_shares'] / 1e6:,.0f}m, today's split basis) vs the latest cover-page "
                    f"count behind the market cap ({base['market_shares'] / 1e6:,.0f}m). Value per share vs "
                    "price and implied equity vs market cap therefore point to different answers; check "
                    "for a spin-off, merger or large buyback since the 10-K.")
            bridge = pd.DataFrame({
                "Year": [f"Year {t}" for t in range(1, 6)],
                "Growth": [f"{g:.1%}" for g in growth],
                "FCF ($bn)": [f / 1e9 for f in res.projected_fcf],
                "Discount factor": res.discount_factors,
                "PV ($bn)": [p / 1e9 for p in res.pv_fcf]})
            st.dataframe(bridge, hide_index=True, width="stretch",
                         column_config={"FCF ($bn)": st.column_config.NumberColumn(format="%.2f"),
                                        "Discount factor": st.column_config.NumberColumn(format="%.4f"),
                                        "PV ($bn)": st.column_config.NumberColumn(format="%.2f")})
            st.markdown(
                f"Base FCF {money_bn(base_fcf)} · PV of years 1–5 {money_bn(sum(res.pv_fcf))} + PV of "
                f"terminal value {money_bn(res.pv_terminal_value)} = EV {money_bn(res.enterprise_value)} "
                f"− net debt {money_bn(base['net_debt'])} − NCI {money_bn(base['nci'])} = equity "
                f"{money_bn(res.equity_value)} ÷ {base['diluted_shares'] / 1e6:,.0f}m diluted shares "
                "(today's split basis).")
            st.subheader("Sensitivity: value per share")
            waccs = [round(wacc + d, 4) for d in (-0.02, -0.01, 0, 0.01, 0.02)]
            gts = [round(gT + d, 4) for d in (-0.01, -0.005, 0, 0.005, 0.01)]
            sens = D.sensitivity(base, base_fcf, growth, waccs, gts)
            st.dataframe(sens.map(lambda v: "–" if pd.isna(v) else f"${v:,.0f}"), width="stretch")
            st.caption("Rows: WACC. Columns: terminal growth. End-of-year discounting, Gordon "
                       "terminal value, one discount rate for the whole company. The Gate 3 "
                       "backtest found that gaps from this kind of DCF did not predict returns.")

# ---------------------------------------------------------------- comps

with tab_comps:
    tbl, as_of = D.comps_table(_conn(), row["sector"])
    st.markdown(f"**{row['sector']}** peers on {as_of}. Multiples from totals on the latest "
                "public TTM figures (P/E = market cap / TTM net income). \"vs peers\" = the "
                "company's multiple relative to the median of the *other* companies in the sector.")
    med = D.peer_medians(_conn(), row["sector"])
    c1, c2, c3 = st.columns(3)
    c1.metric("Sector median EV/EBITDA", f"{med['ev_ebitda']:.1f}x")
    c2.metric("Sector median P/E", f"{med['pe']:.1f}x")
    c3.metric("Sector median EV/Sales", f"{med['ev_sales']:.1f}x")
    pct = st.column_config.NumberColumn(format="%+.0f%%")
    mult = st.column_config.NumberColumn(format="%.1fx")
    tbl = tbl.copy()
    for c in ("vs peers", "vs peers ", "vs peers  "):
        tbl[c] = tbl[c] * 100
    tbl["Ticker"] = tbl["Ticker"].map(lambda t: f"▶ {t}" if t == ticker else t)  # selected company
    st.dataframe(
        tbl, hide_index=True, width="stretch",
        column_config={"Market cap ($bn)": st.column_config.NumberColumn(format="%.0f"),
                       "EV ($bn)": st.column_config.NumberColumn(format="%.0f"),
                       "EV/EBITDA": mult, "P/E": mult, "EV/Sales": mult,
                       "vs peers": pct, "vs peers ": pct, "vs peers  ": pct})
    st.caption("None: a negative denominator (multiple not meaningful) or missing "
               "debt (reason in Note). EV = market cap + debt − cash + NCI; leases and "
               "marketable securities are not adjusted for.")

# ---------------------------------------------------------------- backtest

with tab_bt:
    bt = _backtest()
    names = {b["name"]: b for b in bt}
    titles = {"primary_dcf_annual": "Primary: DCF gap, annual (pre-registered)",
              "secondary_comps_annual": "EV/EBITDA vs sector peers, annual (pre-registered)",
              "robust_dcf_quarterly_ttm": "DCF gap, quarterly on TTM (pre-registered)",
              "exploratory_dcf_annual_sector_neutral": "DCF gap within sectors (exploratory)"}
    pick = st.selectbox("Test", list(names), format_func=lambda n: titles.get(n, n))
    b = names[pick]
    s = b["summary"]
    st.markdown("Does the valuation gap predict 12-month returns? Each rebalance date ranks the "
                "universe into fifths by gap using only filings public before that date; Q5 is "
                "the most undervalued. **The pre-registered test fails: cheap stocks did worse, "
                "not better.**")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Spread / year", f"{s['mean_spread']:+.1%}",
              help="Mean Q5 − Q1 12-month excess return across cohorts")
    c2.metric("t-stat", f"{s['t_spread']:.2f}",
              help="Newey-West, 3 lags (overlapping windows)" if b["nw_lags"] else "Plain t-statistic")
    c3.metric("Hit rate", f"{s['hit_rate']:.0%}", help="Share of cohorts with a positive spread")
    c4.metric("Cohorts", f"{s['n_cohorts']}")

    per = b["per_cohort"]
    per = per[per["skipped"] == ""].copy()
    per["Sign"] = per["spread"].map(lambda v: "Positive" if v > 0 else "Negative")
    per["Spread"] = per["spread"]
    per["Rebalance"] = per["R"]
    per["Companies"] = per["n_valid"]
    bars = alt.Chart(per).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X("Rebalance:N", title=None, axis=alt.Axis(labelAngle=-45 if len(per) > 20 else 0,
                                                         labelExpr="slice(datum.value, 0, 7)")),
        y=alt.Y("Spread:Q", title="Q5 − Q1 12-month excess return", axis=alt.Axis(format="%")),
        color=alt.Color("Sign:N", scale=alt.Scale(domain=["Positive", "Negative"], range=[POS, NEG]),
                        legend=alt.Legend(title=None, orient="top")),
        tooltip=[alt.Tooltip("Rebalance:N"), alt.Tooltip("Spread:Q", format="+.1%"),
                 alt.Tooltip("Companies:Q")])
    mean = alt.Chart(pd.DataFrame({"y": [s["mean_spread"]],
                                   "label": [f"mean {s['mean_spread']:+.1%}"]}))
    rule = mean.mark_rule(strokeDash=[4, 4], color=NEUTRAL, strokeWidth=1.5).encode(y="y:Q")
    text = mean.mark_text(align="right", dy=-6, color=NEUTRAL).encode(
        y="y:Q", text="label:N", x=alt.value("width"))
    st.subheader("Spread by rebalance date")
    st.altair_chart((bars + rule + text).properties(height=320), width="stretch")

    q = pd.DataFrame({"Quintile": [f"Q{i}" for i in range(1, 6)],
                      "Excess": [s[f"q{i}_mean_excess"] for i in range(1, 6)]})
    q["Label"] = ["Q1 (most overvalued)", "Q2", "Q3", "Q4", "Q5 (most undervalued)"]
    st.subheader("Mean 12-month excess return by quintile")
    qc = alt.Chart(q).mark_bar(cornerRadiusEnd=4, color=POS).encode(
        x=alt.X("Quintile:N", title="Q1 = most overvalued … Q5 = most undervalued", sort=None,
                axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Excess:Q", title="vs equal-weight universe", axis=alt.Axis(format="%")),
        tooltip=[alt.Tooltip("Label:N", title="Quintile"), alt.Tooltip("Excess:Q", format="+.1%")])
    st.altair_chart(qc.properties(height=260), width="stretch")

    with st.expander("Table and halves of the sample"):
        st.dataframe(per[["Rebalance", "Companies", "benchmark", "q1_excess", "q5_excess", "spread", "ic"]]
                     .rename(columns={"benchmark": "Universe return", "q1_excess": "Q1 excess",
                                      "q5_excess": "Q5 excess", "spread": "Q5 − Q1", "ic": "Rank IC"}),
                     hide_index=True, width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="percent")
                                    for c in ("Universe return", "Q1 excess", "Q5 excess", "Q5 − Q1")})
        st.markdown(f"Before 2018: spread {b['early']['mean_spread']:+.1%} "
                    f"({b['early']['n_cohorts']} cohorts) · from 2018: {b['late']['mean_spread']:+.1%} "
                    f"({b['late']['n_cohorts']} cohorts).")
    st.caption(("Reproduces the last logged run of this test in reports/gate3_runs.jsonl."
                if b["matches_log"] else "WARNING: does not match the last logged run; the data "
                "or code changed since.") + " Universe: 78 of today's large caps, so the sample "
               "has survivorship bias. One 8% WACC for all companies. No trading costs.")
