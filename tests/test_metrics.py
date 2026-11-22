"""Each metric with a hand-calculated example (figures in $m unless noted)."""
import math

import pandas as pd
import pytest

from edgar_engine import metrics as M


def test_gross_profit_tagged_or_derived():
    assert M.gross_profit(1000, 410, 600) == 410          # tagged value wins
    assert M.gross_profit(1000, math.nan, 600) == 400     # 1,000 - 600
    assert math.isnan(M.gross_profit(1000, math.nan, math.nan))


def test_pretax_income_from_geographic_split():
    # ORCL FY2026 tags only domestic 8,693 + foreign 10,861 = 19,554
    assert M.pretax_income(math.nan, 8693, 10861) == 19554
    assert M.pretax_income(20377, 13728, 6649) == 20377


def test_ebit_operating_income_or_pretax_plus_interest():
    assert M.ebit(250, 200, 30) == (250, "operating_income")
    # JNJ FY2025: pretax 32,581 + interest 971 = 33,552
    assert M.ebit(math.nan, 32581, 971) == (33552, "pretax + interest")
    assert M.ebit(math.nan, 200, math.nan)[1] is None


def test_effective_tax_rate_and_statutory_fallback():
    assert M.effective_tax_rate(42, 200, 2020) == (pytest.approx(0.21), "effective")
    assert M.effective_tax_rate(-10, 200, 2020) == (0.21, "statutory")   # tax benefit
    assert M.effective_tax_rate(150, 200, 2020) == (0.21, "statutory")   # 75% one-off charge
    assert M.effective_tax_rate(10, -50, 2015) == (0.35, "statutory")    # pre-2018 loss year


def test_total_debt_rules():
    # ORCL FY2026: DebtCurrent 7,199 + LongTermNotesPayable 122,342 = 129,541
    assert M.total_debt(7199, math.nan, math.nan, math.nan, 122342) == (129541, "")
    # ABBV FY2025: short-term 2,499 + current portion 6,056 + long-term 58,941 = 67,496
    assert M.total_debt(math.nan, 2499, 6056, math.nan, 58941) == (67496, "")
    # CAT FY2025: short-term 5,514 + maturity-note proxy 7,120 + long-term 30,696 = 43,330
    v, note = M.total_debt(math.nan, 5514, math.nan, 7120, 30696)
    assert v == 43330 and note == "current portion from maturity note"
    assert M.total_debt(math.nan, math.nan, math.nan, math.nan, math.nan) == (0.0, "no debt tagged (assumed 0)")
    v, note = M.total_debt(13796, math.nan, math.nan, math.nan, math.nan)
    assert math.isnan(v) and note == "long-term debt not tagged"


def test_equity_and_invested_capital():
    assert M.equity_incl_nci(math.nan, 780, 20) == 800
    assert M.equity_incl_nci(805, 780, 20) == 805
    assert M.invested_capital(1000, 800, 300) == 1500     # 1,000 + 800 - 300


def test_free_cash_flow():
    # Apple FY2023: CFO 110,543 - capex 10,959 = 99,584
    assert M.free_cash_flow(110543, 10959, math.nan) == 99584
    # CAT FY2025 ($m, rounded): CFO 11,739 - PP&E 2,821 - equipment leased to others 1,470 = 7,448
    assert M.free_cash_flow(11739, 2821, 1470) == 7448
    assert math.isnan(M.free_cash_flow(500, math.nan, math.nan))


def test_dupont_three_step():
    # NI 100, revenue 1,000, avg assets 2,000, avg equity 800
    d = M.dupont(100, 1000, 2000, 800)
    assert d["net_margin"] == pytest.approx(0.10)
    assert d["asset_turnover"] == pytest.approx(0.50)
    assert d["equity_multiplier"] == pytest.approx(2.50)
    assert d["roe"] == pytest.approx(0.125)  # = 100 / 800
    assert math.isnan(M.dupont(100, 1000, 2000, -50)["roe"])  # negative equity


def test_roic():
    # EBIT 250 x (1 - 21%) = 197.5; / avg invested capital 1,500 = 13.17%
    assert M.roic(250 * (1 - 0.21), 1500) == pytest.approx(0.131667, abs=1e-6)
    assert math.isnan(M.roic(100, -10))


def test_growth_and_cagr():
    assert M.growth(110, 100) == pytest.approx(0.10)
    assert math.isnan(M.growth(110, -50))       # negative base
    assert M.cagr(133.1, 100, 3) == pytest.approx(0.10)


def _fund_row(fy, **over):
    base = dict(
        cik=1, fiscal_year=fy, period_end=f"{fy}-12-31", available_date=f"{fy + 1}-02-15",
        revenue=1000.0, gross_profit=math.nan, cost_of_revenue=600.0, operating_income=200.0,
        pretax_income=200.0, pretax_domestic=math.nan, pretax_foreign=math.nan,
        interest_expense=20.0, income_tax=42.0, net_income=100.0, eps_diluted=1.0,
        shares_diluted=100.0, cash=200.0, total_assets=1800.0, debt_current=math.nan,
        short_term_borrowings=math.nan, ltd_current=math.nan, ltd_due_next_12m=math.nan,
        long_term_debt=500.0, total_equity=math.nan, stockholders_equity=700.0,
        noncontrolling_interest=math.nan, depreciation_amortization=50.0, cfo=300.0, capex=80.0, capex_leased_equipment=math.nan,
    )
    return {**base, **over}


def test_compute_metrics_two_years_hand_checked():
    fund = pd.DataFrame([
        _fund_row(2022),
        _fund_row(2023, revenue=1100.0, net_income=121.0, total_assets=2200.0,
                  stockholders_equity=900.0),
    ])
    m = M.compute_metrics(fund).set_index("fiscal_year")
    y2 = m.loc[2023]
    # avg assets (1,800 + 2,200)/2 = 2,000; avg equity (700 + 900)/2 = 800
    assert y2["net_margin"] == pytest.approx(0.11)          # 121 / 1,100
    assert y2["asset_turnover"] == pytest.approx(0.55)      # 1,100 / 2,000
    assert y2["equity_multiplier"] == pytest.approx(2.5)    # 2,000 / 800
    assert y2["roe"] == pytest.approx(0.15125)              # 121 / 800
    # NOPAT 200 x (1 - 42/200) = 158; IC 500+700-200 = 1,000 and 500+900-200 = 1,200
    assert y2["roic"] == pytest.approx(158 / 1100)
    assert y2["revenue_growth"] == pytest.approx(0.10)
    assert y2["net_income_growth"] == pytest.approx(0.21)
    assert y2["gross_margin"] == pytest.approx(500 / 1100)  # (1,100 - 600) / 1,100 = 45.45%
    assert y2["ebitda"] == 250                              # 200 + 50
    assert y2["fcf"] == 220 and y2["fcf_margin"] == pytest.approx(0.2)
    assert math.isnan(m.loc[2022, "roe"])                   # no opening balance


def test_compute_metrics_gap_year_has_no_average_or_growth():
    fund = pd.DataFrame([_fund_row(2020), _fund_row(2022, revenue=1200.0)])
    m = M.compute_metrics(fund).set_index("fiscal_year")
    assert math.isnan(m.loc[2022, "roe"]) and math.isnan(m.loc[2022, "revenue_growth"])


def test_roe_empty_when_equity_crosses_zero():
    # Opening equity 700, closing -650: the average (25) is positive but meaningless;
    # NI 121 / 25 would show ROE of 484%.
    fund = pd.DataFrame([_fund_row(2022),
                         _fund_row(2023, net_income=121.0, stockholders_equity=-650.0)])
    m = M.compute_metrics(fund).set_index("fiscal_year")
    assert math.isnan(m.loc[2023, "roe"]) and math.isnan(m.loc[2023, "equity_multiplier"])
    assert m.loc[2023, "net_margin"] == pytest.approx(0.121)  # other DuPont legs still shown
