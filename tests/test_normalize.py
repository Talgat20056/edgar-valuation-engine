"""Normalization tests on a small hand-built companyfacts payload.

Company 1, calendar fiscal year:
- FY2017 10-K (accn A17, filed 2018-02-01) reports revenue under the pre-ASC 606 tag
  SalesRevenueNet: FY2017 = 100, FY2016 comparative = 90.
- FY2018 10-K (accn A18, filed 2019-02-01) reports FY2018 under two tags: Revenues = 120
  and RevenueFromContractWithCustomer... = 110 (Revenues has priority). It restates
  FY2017 to 98 and also carries a Q4-only figure (35) that must be ignored.
- Assets: FY2017 = 500 first reported, later restated to 505; FY2018 = 560.
"""
import pandas as pd
import pytest

from edgar_engine.normalize import (
    extract_observations, identify_fiscal_periods, normalize_company, select_first_reported,
)


def fact(val, end, accn, filed, fy, start=None, form="10-K", fp="FY"):
    d = {"val": val, "end": end, "accn": accn, "fy": fy, "fp": fp, "form": form, "filed": filed}
    if start:
        d["start"] = start
    return d


A17 = dict(accn="A17", filed="2018-02-01", fy=2017)
A18 = dict(accn="A18", filed="2019-02-01", fy=2018)

FACTS = {"facts": {"us-gaap": {
    "SalesRevenueNet": {"units": {"USD": [
        fact(100, "2017-12-31", start="2017-01-01", **A17),
        fact(90, "2016-12-31", start="2016-01-01", **A17),
    ]}},
    "Revenues": {"units": {"USD": [
        fact(120, "2018-12-31", start="2018-01-01", **A18),
        fact(35, "2018-12-31", start="2018-10-01", **A18),            # Q4 only: excluded
        fact(30, "2018-09-30", start="2018-07-01", form="10-Q",
             accn="Q3", filed="2018-11-01", fy=2018, fp="Q3"),        # 10-Q: excluded
    ]}},
    "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [
        fact(110, "2018-12-31", start="2018-01-01", **A18),           # lower priority than Revenues
        fact(98, "2017-12-31", start="2017-01-01", **A18),            # restated FY2017
    ]}},
    "Assets": {"units": {"USD": [
        fact(500, "2017-12-31", **A17),
        fact(450, "2016-12-31", **A17),
        fact(560, "2018-12-31", **A18),
        fact(505, "2017-12-31", **A18),                               # restated FY2017
    ]}},
}}}


def test_extract_keeps_only_annual_10k_durations():
    obs = extract_observations(FACTS, cik=1)
    rev = obs[obs["item"] == "revenue"]
    assert sorted(rev["value"]) == [90, 98, 100, 110, 120]  # Q4 (35) and 10-Q (30) dropped
    assert set(obs[obs["item"] == "total_assets"]["value"]) == {450, 500, 505, 560}


def test_fiscal_periods_come_from_original_10k_primary_period():
    periods = identify_fiscal_periods(extract_observations(FACTS, cik=1))
    assert periods[["period_end", "fiscal_year", "accn", "filed"]].to_dict("records") == [
        {"period_end": "2017-12-31", "fiscal_year": 2017, "accn": "A17", "filed": "2018-02-01"},
        {"period_end": "2018-12-31", "fiscal_year": 2018, "accn": "A18", "filed": "2019-02-01"},
    ]  # FY2016 exists only as a comparative, so it is not a fiscal period here


def test_first_reported_value_tag_fallback_and_restatement():
    obs = extract_observations(FACTS, cik=1)
    sel = select_first_reported(obs, identify_fiscal_periods(obs)).set_index(["fiscal_year", "item"])

    fy17 = sel.loc[(2017, "revenue")]
    assert fy17["value"] == 100 and fy17["tag"] == "SalesRevenueNet"
    assert fy17["filed"] == "2018-02-01"
    assert fy17["latest_value"] == 98 and bool(fy17["restated"])
    assert fy17["n_filings"] == 2

    fy18 = sel.loc[(2018, "revenue")]
    assert fy18["value"] == 120 and fy18["tag"] == "Revenues"  # priority within one filing
    assert not bool(fy18["restated"])

    assets17 = sel.loc[(2017, "total_assets")]
    assert assets17["value"] == 500 and assets17["latest_value"] == 505


def test_wide_tables_have_one_row_per_year_and_available_date():
    tables = normalize_company(FACTS, cik=1)
    inc = tables["income_statement"].set_index("fiscal_year")
    assert list(inc.index) == [2017, 2018]
    assert inc.loc[2017, "revenue"] == 100
    assert inc.loc[2017, "available_date"] == "2018-02-01"
    assert pd.isna(inc.loc[2017, "net_income"])
    bs = tables["balance_sheet"].set_index("fiscal_year")
    assert bs.loc[2018, "total_assets"] == 560


def test_fiscal_year_label_from_period_end():
    from edgar_engine.normalize import fiscal_year_from_end
    assert fiscal_year_from_end("2023-01-01") == 2022  # 52/53-week year ending first week of Jan
    assert fiscal_year_from_end("2024-01-28") == 2024  # late-January year end keeps its year
    assert fiscal_year_from_end("2023-09-30") == 2023
    assert fiscal_year_from_end("2021-12-31") == 2021


def _equity_facts(nci):
    """FY2020 10-K tags only total equity incl. NCI (400), optionally NCI (25)."""
    a = dict(accn="E20", filed="2021-02-10", fy=2020)
    gaap = {
        "Revenues": {"units": {"USD": [fact(1000, "2020-12-31", start="2020-01-01", **a)]}},
        "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest":
            {"units": {"USD": [fact(400, "2020-12-31", **a)]}},
    }
    if nci:
        gaap["MinorityInterest"] = {"units": {"USD": [fact(25, "2020-12-31", **a)]}}
    return {"facts": {"us-gaap": gaap}}


def test_parent_equity_derived_from_total_minus_nci():
    sel = normalize_company(_equity_facts(nci=True), cik=2)["financials_long"]
    row = sel[sel["item"] == "stockholders_equity"].iloc[0]
    assert row["value"] == 375  # 400 - 25
    assert row["tag"] == "derived: total_equity - noncontrolling_interest"
    assert row["filed"] == "2021-02-10"


def test_parent_equity_without_nci_assumes_zero():
    bs = normalize_company(_equity_facts(nci=False), cik=2)["balance_sheet"]
    assert bs.loc[0, "stockholders_equity"] == 400


def test_profit_loss_fallback_subtracts_nci_share():
    # No NetIncomeLoss tag. ProfitLoss 10,332 includes an NCI loss of -3,
    # so profit attributable to the parent = 10,332 - (-3) = 10,335.
    a = dict(accn="P23", filed="2024-02-16", fy=2023)
    dur = dict(start="2023-01-01", **a)
    facts = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [fact(67060, "2023-12-31", **dur)]}},
        "ProfitLoss": {"units": {"USD": [fact(10332, "2023-12-31", **dur)]}},
        "NetIncomeLossAttributableToNoncontrollingInterest":
            {"units": {"USD": [fact(-3, "2023-12-31", **dur)]}},
    }}}
    inc = normalize_company(facts, cik=3)["income_statement"]
    assert inc.loc[0, "net_income"] == 10335


def test_bare_depreciation_gets_intangible_amortization_added():
    # MSFT FY2026 ($bn): Depreciation 34.3 + AmortizationOfIntangibleAssets 4.7 = 39.0
    a = dict(accn="M26", filed="2026-07-30", fy=2026)
    dur = dict(start="2025-07-01", **a)
    facts = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [fact(331.8, "2026-06-30", **dur)]}},
        "Depreciation": {"units": {"USD": [fact(34.3, "2026-06-30", **dur)]}},
        "AmortizationOfIntangibleAssets": {"units": {"USD": [fact(4.7, "2026-06-30", **dur)]}},
    }}}
    cf = normalize_company(facts, cik=4)["cash_flow"]
    assert cf.loc[0, "depreciation_amortization"] == pytest.approx(39.0)


def test_revenue_takes_largest_tag_within_a_filing():
    # PG FY2014 10-K ($bn): Revenues 29.4 (a partial amount) next to SalesRevenueNet 83.06
    a = dict(accn="PG14", filed="2014-08-08", fy=2014)
    dur = dict(start="2013-07-01", **a)
    facts = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [fact(29.4, "2014-06-30", **dur)]}},
        "SalesRevenueNet": {"units": {"USD": [fact(83.06, "2014-06-30", **dur)]}},
    }}}
    inc = normalize_company(facts, cik=5)["income_statement"]
    assert inc.loc[0, "revenue"] == 83.06
