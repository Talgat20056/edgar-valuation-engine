"""App data layer, hand-checked on a tiny database; plus a smoke test of the real app."""
import math
import sqlite3

import pandas as pd
import pytest

from edgar_engine import app_data as D
from edgar_engine import config


@pytest.fixture
def conn(tmp_path):
    c = sqlite3.connect(tmp_path / "t.db")
    pd.DataFrame({"cik": [1], "ticker": ["AAA"], "name": ["A Co"], "sector": ["X"]}).to_sql("companies", c)
    pd.DataFrame({"cik": [1, 1], "fiscal_year": [2023, 2024], "period_end": ["2023-12-31", "2024-12-31"],
                  "revenue": [1000e6, 1100e6], "eps_diluted": [2.5, 2.75],
                  "shares_diluted": [400e6, 400e6]}).to_sql("income_statement", c)
    # Three years of FCF; FY2024 shares as reported (pre-split), 10-K filed 2025-02-01
    pd.DataFrame({"cik": [1, 1, 1], "fiscal_year": [2022, 2023, 2024],
                  "period_end": ["2022-12-31", "2023-12-31", "2024-12-31"],
                  "available_date": ["2023-02-01", "2024-02-01", "2025-02-01"],
                  "fcf": [80e6, 90e6, 100e6], "total_debt": [0, 0, 300e6], "cash": [0, 0, 100e6],
                  "noncontrolling_interest": [None, None, 20e6], "shares_diluted": [100e6] * 3,
                  "revenue_cagr_3y": [None, None, 0.20]}).to_sql("metrics", c)
    pd.DataFrame({"ticker": ["AAA"], "date": ["2025-06-02"], "ratio": [2.0],
                  "kind": ["split"]}).to_sql("splits", c)
    pd.DataFrame({"ticker": ["AAA"], "as_of": ["2025-07-01"], "price_date": ["2025-07-01"],
                  "price": [5.0], "market_cap": [1000e6], "shares": [200e6]}).to_sql("comps", c)
    yield c
    c.close()


def test_statement_pivot_in_millions(conn):
    df = D.statement(conn, 1, "Income statement", years=2)
    assert list(df.columns) == ["FY2023", "FY2024"]
    assert df.loc["Revenue", "FY2024"] == pytest.approx(1100)              # $m
    assert df.loc["Diluted EPS ($, as reported)", "FY2024"] == pytest.approx(2.75)   # not scaled
    assert df.loc["Diluted shares (m, as reported)", "FY2023"] == pytest.approx(400)
    assert math.isnan(df.loc["Gross profit", "FY2024"])                    # missing column -> empty


def test_dcf_base_converts_shares_across_split_and_averages_fcf(conn):
    b = D.dcf_base(conn, "AAA")
    assert b["fiscal_year"] == 2024 and b["fcf_latest"] == 100e6
    assert b["fcf_avg3"] == pytest.approx(90e6)          # (80 + 90 + 100) / 3
    assert b["net_debt"] == pytest.approx(200e6)         # 300 - 100
    assert b["nci"] == pytest.approx(20e6)
    # 2-for-1 split on 2025-06-02, after the 10-K was filed: 100m -> 200m shares today
    assert b["diluted_shares"] == pytest.approx(200e6)
    assert b["market_cap"] == 1000e6
    assert math.isnan(D.share_mismatch(b))               # 200m vs 200m: consistent


def test_share_mismatch_flags_large_gaps():
    assert D.share_mismatch({"diluted_shares": 300.0, "market_shares": 200.0}) == pytest.approx(0.5)
    assert math.isnan(D.share_mismatch({"diluted_shares": 210.0, "market_shares": 200.0}))  # 5%
    assert math.isnan(D.share_mismatch({"diluted_shares": 210.0, "market_shares": math.nan}))


def test_starting_growth_clips_and_fades():
    # CAGR 20% is capped at 15%, fading to 2.5%: step (2.5 - 15) / 4 = -3.125 pp
    assert D.starting_growth(0.20, 0.025) == pytest.approx((0.15, 0.11875, 0.0875, 0.05625, 0.025))
    assert D.starting_growth(math.nan, 0.02)[0] == 0.0


def test_implied_upside():
    assert D.implied_upside(1200, 1000) == pytest.approx(0.20)
    assert math.isnan(D.implied_upside(1200, 0))


def test_sensitivity_hand_checked(conn):
    b = D.dcf_base(conn, "AAA")
    # Zero growth, WACC 10%, gT 0: EV = PV of 5 x 100 + TV 1,000 discounted = 100/0.1 = 1,000;
    # equity = 1,000 - 200 - 20 = 780 ($m) / 200m shares = $3.90
    s = D.sensitivity(b, 100e6, (0.0,) * 5, [0.10, 0.0], [0.0])
    assert s.loc["10.0%", "0.0%"] == pytest.approx(3.90)
    assert math.isnan(s.loc["0.0%", "0.0%"])             # WACC <= g: not defined


def test_matches_log():
    s = {"n_cohorts": 13, "mean_spread": -0.033, "t_spread": -1.63, "hit_rate": 0.38}
    assert D.matches_log(s, dict(s))
    assert not D.matches_log(s, {**s, "mean_spread": -0.02})
    assert not D.matches_log(s, {})


@pytest.mark.skipif(not config.DB_PATH.exists(), reason="needs the local database")
def test_app_runs_without_errors():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(config.PROJECT_ROOT / "app" / "streamlit_app.py"), default_timeout=120)
    at.run()
    assert not at.exception, at.exception
    assert at.title[0].value.startswith("Apple")
    assert any("Reproduces the last logged run" in c.value for c in at.caption)


def test_readme_chart_svg():
    from edgar_engine.readme_chart import render
    svg = render(["2020", "2021", "2022"], [0.10, -0.05, 0.02], 0.0233, 0.81, 2 / 3)
    assert svg.count('class="pos"') == 2 and svg.count('class="neg"') == 1
    assert ">0%</text>" in svg and "-0%" not in svg
    assert "mean +2.3% a year" in svg and "positive in 67% of years" in svg
