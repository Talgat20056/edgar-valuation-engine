"""Backtest building blocks, hand-calculated."""
import math

import pandas as pd
import pytest

from edgar_engine import backtest as B


def test_growth_path_fades_linearly():
    # 10% fading to 2.5% over 5 years: step (2.5 - 10) / 4 = -1.875 pp
    assert B.growth_path(0.10, 0.025) == pytest.approx((0.10, 0.08125, 0.0625, 0.04375, 0.025))


def test_dcf_equity_constant_growth_equals_gordon():
    # g1 = gT = 2%: constant growth, so EV = 100 x 1.02 / (0.10 - 0.02) = 1,275;
    # equity = 1,275 - net debt 50 - NCI 25 = 1,200
    assert B.dcf_equity(100, 0.02, 0.10, 0.02, 50, 25) == pytest.approx(1200)


def test_valuation_gap():
    assert B.valuation_gap(1200, 1000) == pytest.approx(0.20)   # 20% undervalued
    assert B.valuation_gap(-100, 1000) == pytest.approx(-1.10)  # negative implied equity
    assert math.isnan(B.valuation_gap(1200, 0))


def test_quintiles():
    q = B.assign_quintiles(pd.Series([5, 1, 9, 3, 7, 2, 10, 4, 8, 6]))
    # ranks 1..10 -> two per quintile; value 10 is most undervalued (Q5)
    assert list(q) == [3, 1, 5, 2, 4, 1, 5, 2, 4, 3]


def test_t_stats():
    x = [1, 2, 3, 4]
    # plain: mean 2.5, sd 1.29099, se 0.645497 -> t = 3.873
    assert B.t_stat(x) == pytest.approx(3.872983, abs=1e-5)
    # Newey-West, 0 lags: var = mean((x - 2.5)^2) = 1.25, se = sqrt(1.25/4) -> t = 4.472
    assert B.newey_west_t(x, 0) == pytest.approx(4.472136, abs=1e-5)
    # 1 lag: gamma1 = (0.75 - 0.25 + 0.75)/4 = 0.3125, weight 0.5
    # var = (1.25 + 2 x 0.5 x 0.3125)/4 = 0.390625, se = 0.625 -> t = 4.0
    assert B.newey_west_t(x, 1) == pytest.approx(4.0)


def _book():
    prices = pd.DataFrame({
        "ticker": ["A"] * 4 + ["B"] * 2,
        "date": ["2020-06-30", "2020-07-01", "2021-06-30", "2021-07-02",
                 "2020-07-01", "2021-07-01"],
        "close": [99, 100, 109, 120, 50, 40],
        "adj_close": [99, 100, 110, 120, 50, 40],
    })
    return B.PriceBook(prices)


def test_forward_return_uses_adjusted_close_and_last_trading_day():
    book = _book()
    # A: 2020-07-01 adj 100 -> 2021-07-01 is not a trading day for A; last on/before is
    # 2021-06-30 adj 110 -> +10%
    assert book.forward_return("A", "2020-07-01") == pytest.approx(0.10)
    assert book.forward_return("B", "2020-07-01") == pytest.approx(-0.20)
    assert math.isnan(book.forward_return("C", "2020-07-01"))   # no data


def test_latest_public_excludes_rows_available_on_or_after_R():
    m = pd.DataFrame({"cik": [1, 1, 2], "period_end": ["2019-12-31", "2020-12-31", "2017-12-31"],
                      "available_date": ["2020-02-15", "2021-07-01", "2018-02-15"]})
    out = B.latest_public(m, "2021-07-01", max_staleness_days=548)
    # cik 1: FY2020 became public ON R, so FY2019 is used; cik 2: too stale (>18 months)
    assert out[["cik", "period_end"]].values.tolist() == [[1, "2019-12-31"]]


def test_evaluate_cohort_hand_checked():
    # 10 companies; forward returns rise with the gap, so Q5 - Q1 is positive.
    tickers = [f"T{i}" for i in range(10)]
    gaps = [-0.5, -0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4]
    rets = [-0.10, -0.06, 0.00, 0.02, 0.04, 0.06, 0.08, 0.10, 0.14, 0.18]
    prices = pd.DataFrame(
        [{"ticker": t, "date": "2020-07-01", "close": 1.0, "adj_close": 1.0} for t in tickers]
        + [{"ticker": t, "date": "2021-07-01", "close": 1 + r, "adj_close": 1 + r}
           for t, r in zip(tickers, rets)])
    cohort = pd.DataFrame({"ticker": tickers, "gap": gaps})
    out, valid = B.evaluate_cohort(cohort, tickers, "2020-07-01", B.PriceBook(prices), 10)
    # benchmark = mean of all returns = 0.046
    assert out["benchmark"] == pytest.approx(0.046)
    # Q1 = T0, T1: mean -0.08 -> excess -0.126; Q5 = T8, T9: mean 0.16 -> excess 0.114
    assert out["q1_excess"] == pytest.approx(-0.126)
    assert out["q5_excess"] == pytest.approx(0.114)
    assert out["spread"] == pytest.approx(0.24)
    assert out["ic"] == pytest.approx(1.0)
    assert (out["q5_beat"], out["q5_n"]) == (2, 2)


def test_cohort_with_too_few_companies_is_skipped():
    prices = pd.DataFrame({"ticker": ["A", "A"], "date": ["2020-07-01", "2021-07-01"],
                           "close": [1, 1.1], "adj_close": [1, 1.1]})
    out, _ = B.evaluate_cohort(pd.DataFrame({"ticker": ["A"], "gap": [0.1]}), ["A"],
                               "2020-07-01", B.PriceBook(prices), 25)
    assert out["skipped"].startswith("only 1 valid")


def test_preregistered_configs_match_document():
    names = [c.name for c in B.PREREGISTERED]
    assert names == ["primary_dcf_annual", "secondary_comps_annual", "robust_dcf_quarterly_ttm"]
    p = B.PREREGISTERED[0]
    assert (p.wacc, p.terminal_growth, p.g1_floor, p.g1_cap) == (0.08, 0.025, -0.05, 0.15)
    assert p.rebalance_dates[0] == "2010-07-01" and p.rebalance_dates[-1] == "2025-07-01"
    q = B.PREREGISTERED[2]
    assert len(q.rebalance_dates) == 62 and q.nw_lags == 3


def test_point_in_time_row_drops_items_first_filed_later():
    # FY2014 10-K filed 2014-10-27 reports revenue and assets; long-term debt for FY2014
    # first appears in the FY2015 10-K (filed 2015-10-28). As originally reported, the
    # FY2014 row has no long-term debt and is available on 2014-10-27, not 2015-10-28.
    long = pd.DataFrame([
        dict(cik=1, period_end="2014-09-27", fiscal_year=2014, item="revenue", value=182.8, filed="2014-10-27"),
        dict(cik=1, period_end="2014-09-27", fiscal_year=2014, item="total_assets", value=231.8, filed="2014-10-27"),
        dict(cik=1, period_end="2014-09-27", fiscal_year=2014, item="long_term_debt", value=29.0, filed="2015-10-28"),
    ])
    w = B.point_in_time_wide(long).iloc[0]
    assert w["available_date"] == "2014-10-27"
    assert w["revenue"] == 182.8 and math.isnan(w["long_term_debt"])


def test_sector_neutral_ranks_within_sector():
    # Sector A gaps are all high, sector B all low; within-sector ranking mixes them.
    tickers = [f"T{i}" for i in range(10)]
    prices = pd.DataFrame(
        [{"ticker": t, "date": d, "close": 1.0, "adj_close": 1.0}
         for t in tickers for d in ("2020-07-01", "2021-07-01")])
    cohort = pd.DataFrame({"ticker": tickers, "sector": ["A"] * 5 + ["B"] * 5,
                           "gap": [1.0, 1.1, 1.2, 1.3, 1.4, -1.4, -1.3, -1.2, -1.1, -1.0]})
    _, plain = B.evaluate_cohort(cohort, tickers, "2020-07-01", B.PriceBook(prices), 10)
    _, neutral = B.evaluate_cohort(cohort, tickers, "2020-07-01", B.PriceBook(prices), 10, True)
    assert set(plain.loc[plain["quintile"] == 5, "sector"]) == {"A"}
    # within-sector: each sector's top names (gap - sector median = +0.2) land in Q5
    assert set(neutral.loc[neutral["quintile"] == 5, "sector"]) == {"A", "B"}
