"""Comps, hand-calculated."""
import math

import pandas as pd
import pytest

from edgar_engine import comps as C
from edgar_engine.prices import close_on


def test_market_cap_ev_and_multiples():
    mc = C.market_cap(50.0, 10.0)                       # $50 x 10 shares = 500
    ev = C.enterprise_value(mc, 200.0, 100.0, 20.0)     # 500 + 200 - 100 + 20 = 620
    assert (mc, ev) == (500, 620)
    assert C.multiple(ev, 62.0) == pytest.approx(10.0)  # EV/EBITDA
    assert C.multiple(50.0, 2.5) == pytest.approx(20.0)  # P/E
    assert C.multiple(ev, 310.0) == pytest.approx(2.0)  # EV/Sales
    assert math.isnan(C.multiple(ev, -5.0))              # negative EBITDA: not meaningful


def test_peer_median_excludes_self():
    vals = pd.Series([10.0, 12.0, 14.0, 9.0])
    groups = pd.Series(["A", "A", "A", "B"])
    med = C.peer_median(vals, groups)
    assert list(med[:3]) == [13.0, 12.0, 11.0]  # median of the other two
    assert math.isnan(med[3])                    # no peers


def test_close_on_uses_last_trading_day():
    prices = pd.DataFrame({"ticker": ["X", "X"], "date": ["2026-11-19", "2026-11-20"],
                           "close": [10.0, 11.0], "adj_close": [10.0, 11.0]})
    assert close_on(prices, "X", "2026-11-22") == (11.0, "2026-11-20")  # Sunday -> Friday


def test_build_comps_uses_latest_public_fiscal_year():
    metrics = pd.DataFrame([
        dict(cik=1, fiscal_year=2024, period_end="2024-12-31", available_date="2025-02-10",
             shares_diluted=10.0, total_debt=200.0, cash=100.0, noncontrolling_interest=20.0,
             revenue=310.0, ebitda=62.0, eps_diluted=2.5, net_income=25.0),
        dict(cik=1, fiscal_year=2025, period_end="2025-12-31", available_date="2026-02-10",
             shares_diluted=10.0, total_debt=200.0, cash=100.0, noncontrolling_interest=20.0,
             revenue=999.0, ebitda=999.0, eps_diluted=9.0, net_income=99.0),
    ])
    companies = pd.DataFrame({"cik": [1], "ticker": ["X"], "sector": ["A"]})
    prices = pd.DataFrame({"ticker": ["X"], "date": ["2025-06-30"], "close": [50.0],
                           "adj_close": [50.0]})
    no_cover = pd.DataFrame(columns=["cik", "as_of", "shares", "filed"])
    no_splits = pd.DataFrame(columns=["ticker", "date", "ratio", "kind"])
    row = C.build_comps(metrics, companies, prices, no_cover, no_splits, "2025-06-30").iloc[0]
    assert row["fiscal_year"] == 2024  # FY2025 10-K was not public yet
    assert row["shares_source"].startswith("weighted diluted")  # no cover-page count
    # market value 50 x 10 = 500; P/E = 500 / net income 25 = 20 (from totals, not per share)
    assert row["ev_ebitda"] == pytest.approx(10.0) and row["pe"] == pytest.approx(20.0)
