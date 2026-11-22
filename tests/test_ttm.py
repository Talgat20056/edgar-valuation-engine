"""TTM construction, hand-calculated.

Company with a calendar fiscal year ($m):
- FY2024 10-K (filed 2025-02-01): revenue 400, capex 60, assets 1,000.
- Q3 2025 10-Q (filed 2025-11-01):
    revenue 9M 2025 = 330, 9M 2024 = 300 (3-month figures 120 / 110 must be ignored)
    capex   9M 2025 = 50,  9M 2024 = 45 (cash flow is reported year-to-date only)
    assets at 2025-09-30 = 1,100 (and the 2024-12-31 comparative 1,000)
TTM to 2025-09-30: revenue 400 + 330 - 300 = 430; capex 60 + 50 - 45 = 65;
assets 1,100. Available on 2025-11-01.
"""
import pandas as pd
import pytest

from edgar_engine.normalize import normalize_company
from edgar_engine.ttm import build_ttm


def f(val, end, accn, filed, form, start=None):
    d = {"val": val, "end": end, "accn": accn, "filed": filed, "form": form, "fy": 0, "fp": ""}
    if start:
        d["start"] = start
    return d


K24 = dict(accn="K24", filed="2025-02-01", form="10-K")
Q325 = dict(accn="Q325", filed="2025-11-01", form="10-Q")

FACTS = {"facts": {
    "us-gaap": {
        "Revenues": {"units": {"USD": [
            f(400, "2024-12-31", start="2024-01-01", **K24),
            f(330, "2025-09-30", start="2025-01-01", **Q325),
            f(300, "2024-09-30", start="2024-01-01", **Q325),
            f(120, "2025-09-30", start="2025-07-01", **Q325),
            f(110, "2024-09-30", start="2024-07-01", **Q325),
        ]}},
        "PaymentsToAcquirePropertyPlantAndEquipment": {"units": {"USD": [
            f(60, "2024-12-31", start="2024-01-01", **K24),
            f(50, "2025-09-30", start="2025-01-01", **Q325),
            f(45, "2024-09-30", start="2024-01-01", **Q325),
        ]}},
        "Assets": {"units": {"USD": [
            f(1000, "2024-12-31", **K24),
            f(1100, "2025-09-30", **Q325),
            f(1000, "2024-12-31", **Q325),
        ]}},
    },
    "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [
        f(50, "2025-01-20", **K24),
        f(48, "2025-10-25", **Q325),
    ]}}},
}}


@pytest.fixture(scope="module")
def ttm():
    tables = normalize_company(FACTS, cik=1)
    return build_ttm(FACTS, 1, tables)


def test_ttm_formula_hand_checked(ttm):
    q = ttm["ttm"].set_index("period_end").loc["2025-09-30"]
    assert q["basis"] == "TTM"
    assert q["revenue"] == 430          # 400 + 330 - 300
    assert q["capex"] == 65             # 60 + 50 - 45
    assert q["total_assets"] == 1100    # balance at the quarter end
    assert q["available_date"] == "2025-11-01"


def test_fiscal_year_end_row_is_the_fiscal_year(ttm):
    fy = ttm["ttm"].set_index("period_end").loc["2024-12-31"]
    assert fy["basis"] == "FY" and fy["revenue"] == 400


def test_quarter_without_prior_year_comparative_is_skipped():
    facts = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
        f(400, "2024-12-31", start="2024-01-01", **K24),
        f(330, "2025-09-30", start="2025-01-01", **Q325),   # no 2024 YTD comparative
    ]}}}}}
    out = build_ttm(facts, 1, normalize_company(facts, cik=1))["ttm"]
    assert "2025-09-30" not in set(out["period_end"])


def test_cover_page_shares(ttm):
    s = ttm["cover_shares"]
    assert list(s["shares"]) == [50, 48] and list(s["as_of"]) == ["2025-01-20", "2025-10-25"]


def test_comps_use_cover_shares_and_ttm():
    from edgar_engine.comps import build_comps
    metrics_ttm = pd.DataFrame([dict(
        cik=1, fiscal_year=2025, period_end="2025-09-30", available_date="2025-11-01",
        basis="TTM", shares_diluted=52.0, total_debt=100.0, cash=40.0,
        noncontrolling_interest=float("nan"), revenue=430.0, ebitda=86.0, eps_diluted=2.0,
        net_income=96.0)])
    companies = pd.DataFrame({"cik": [1], "ticker": ["X"], "sector": ["A"]})
    prices = pd.DataFrame({"ticker": ["X"], "date": ["2025-11-14"], "close": [30.0],
                           "adj_close": [30.0]})
    shares = pd.DataFrame({"cik": [1, 1], "as_of": ["2025-01-20", "2025-10-25"],
                           "shares": [50.0, 48.0], "filed": ["2025-02-01", "2025-11-01"]})
    splits = pd.DataFrame(columns=["ticker", "date", "ratio", "kind"])
    r = build_comps(metrics_ttm, companies, prices, shares, splits, "2025-11-14").iloc[0]
    # market cap 30 x 48 = 1,440; EV = 1,440 + 100 - 40 = 1,500
    assert r["market_cap"] == 1440 and r["enterprise_value"] == 1500
    assert r["ev_ebitda"] == pytest.approx(1500 / 86)
    assert r["pe"] == pytest.approx(15.0)       # market value 1,440 / TTM net income 96
    assert r["ev_sales"] == pytest.approx(1500 / 430)


def test_quarter_without_debt_tags_carries_10k_debt_forward():
    # 10-K: long-term debt 300; the 10-Q tags no debt line at all -> carry 300 forward.
    facts = {"facts": {"us-gaap": {
        "Revenues": FACTS["facts"]["us-gaap"]["Revenues"],
        "LongTermDebtNoncurrent": {"units": {"USD": [f(300, "2024-12-31", **K24)]}},
    }}}
    out = build_ttm(facts, 1, normalize_company(facts, cik=1))
    q = out["ttm"].set_index("period_end").loc["2025-09-30"]
    assert q["long_term_debt"] == 300
    tag = out["ttm_long"].query("period_end == '2025-09-30' and item == 'long_term_debt'")["tag"].iloc[0]
    assert "carried from 10-K 2024-12-31" in tag
    assert q["available_date"] == "2025-11-01"  # still the 10-Q date


def test_missing_interest_expense_takes_previous_ttm_value():
    from edgar_engine.ttm import fill_stable_flows
    wide = pd.DataFrame({
        "cik": [1, 1, 1], "period_end": ["2024-12-31", "2025-03-31", "2025-06-30"],
        "interest_expense": [30.0, float("nan"), float("nan")],
        "depreciation_amortization": [10.0, 11.0, float("nan")],
    })
    out = fill_stable_flows(wide)
    assert list(out["interest_expense"]) == [30.0, 30.0, 30.0]
    assert list(out["depreciation_amortization"]) == [10.0, 11.0, 11.0]
    assert list(out["filled_items"]) == ["", "interest_expense",
                                         "interest_expense depreciation_amortization"]


def test_implausible_cover_share_counts_are_dropped():
    from edgar_engine.ttm import extract_cover_shares
    entries = [f(1.10e9, "2011-07-01", "A", "2011-07-21", "10-Q"),
               f(1.0, "2011-04-01", "B", "2011-04-20", "10-Q"),        # CSX's data-entry error
               f(1.05e9, "2011-09-30", "C", "2011-10-26", "10-Q")]
    out = extract_cover_shares({"facts": {"dei": {"EntityCommonStockSharesOutstanding":
                                                  {"units": {"shares": entries}}}}}, cik=1)
    assert sorted(out["shares"]) == [1.05e9, 1.10e9]
