"""Split handling, hand-calculated, plus a check of every split in the local data."""
import sqlite3

import pandas as pd
import pytest

from edgar_engine import config
from edgar_engine.prices import is_share_split, market_value, shares_at, traded_price

SPLITS = pd.DataFrame([
    {"ticker": "NVDA", "date": "2021-07-20", "ratio": 4.0, "kind": "split"},
    {"ticker": "NVDA", "date": "2024-06-10", "ratio": 10.0, "kind": "split"},
    {"ticker": "PFE", "date": "2020-11-17", "ratio": 1.054, "kind": "price_adjustment"},
])


def test_split_classification():
    assert is_share_split(10) and is_share_split(4) and is_share_split(1.5)
    assert is_share_split(0.5)                  # 1-for-2 reverse split
    assert not is_share_split(1.054)            # PFE spin-off price adjustment
    assert not is_share_split(0.9535)


def test_traded_price_undoes_yahoo_adjustments():
    # NVDA closed at 120.888 split-adjusted on 2024-06-07; traded price = x10 = 1,208.88
    assert traded_price(120.888, "NVDA", "2024-06-07", SPLITS) == pytest.approx(1208.88)
    # 2020-01-02 is before both NVDA splits: x4 x10
    assert traded_price(5.0, "NVDA", "2020-01-02", SPLITS) == pytest.approx(200.0)
    # PFE before its spin-off adjustment: 30 x 1.054 = 31.62
    assert traded_price(30.0, "PFE", "2019-01-02", SPLITS) == pytest.approx(31.62)
    assert traded_price(121.79, "NVDA", "2024-06-10", SPLITS) == pytest.approx(121.79)  # ex-date


def test_shares_converted_across_true_splits_only():
    # 2.46bn as of 2024-05-24 -> 24.6bn on the post-split basis of 2024-06-14
    assert shares_at(2.46e9, "2024-05-24", "2024-06-14", "NVDA", SPLITS) == pytest.approx(24.6e9)
    # 24.53bn as of 2024-08-23 -> 2.453bn on the pre-split basis of 2024-06-07
    assert shares_at(24.53e9, "2024-08-23", "2024-06-07", "NVDA", SPLITS) == pytest.approx(2.453e9)
    # a spin-off price adjustment does not change the share count
    assert shares_at(5.6e9, "2020-10-30", "2020-12-31", "PFE", SPLITS) == 5.6e9


def test_market_value_continuous_across_split():
    # Day before: 1,208.88 x 2.46bn = 2,973.84bn. Ex-date: 121.79 x 24.6bn = 2,996.03bn.
    before = market_value(120.888, "2024-06-07", 2.46e9, "2024-05-24", "NVDA", SPLITS)
    after = market_value(121.79, "2024-06-10", 2.46e9, "2024-05-24", "NVDA", SPLITS)
    assert before == pytest.approx(2973.8448e9)
    assert after == pytest.approx(2996.034e9)


def _local_data():
    if not config.DB_PATH.exists():
        pytest.skip("local database not built")
    with sqlite3.connect(config.DB_PATH) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
        if not {"splits", "prices", "cover_shares", "companies"} <= tables:
            pytest.skip("Gate 2 tables not built")
        return (pd.read_sql("SELECT * FROM splits", conn), pd.read_sql("SELECT * FROM prices", conn),
                pd.read_sql("SELECT * FROM cover_shares", conn), pd.read_sql("SELECT * FROM companies", conn))


def test_every_split_in_data_is_consistent():
    """For each true split since 2010: (1) cover-page share counts from filings filed
    either side of the ex-date differ by about the split ratio (counts are on the share
    basis of their filing date); (2) market value is continuous across the ex-date (day
    before vs ex-date within 15%, allowing for one day's price move)."""
    splits, prices, cover, companies = _local_data()
    cik_of = dict(zip(companies["ticker"], companies["cik"]))
    true = splits[(splits["kind"] == "split") & (splits["date"] >= "2010-01-01")]
    true = true[true["ticker"].isin(cik_of)]
    assert len(true) > 0
    for s in true.itertuples():
        c = cover[cover["cik"] == cik_of[s.ticker]].sort_values("filed")
        before, after = c[c["filed"] < s.date], c[c["filed"] >= s.date]
        if len(before) and len(after):
            ratio = after["shares"].iloc[0] / before["shares"].iloc[-1]
            assert ratio == pytest.approx(s.ratio, rel=0.10), f"{s.ticker} {s.date} shares ratio {ratio:.3f}"
        p = prices[prices["ticker"] == s.ticker].sort_values("date")
        pre, post = p[p["date"] < s.date].iloc[-1], p[p["date"] >= s.date].iloc[0]
        ref_shares, ref_date = (before["shares"].iloc[-1], before["filed"].iloc[-1]) if len(before) else (1e9, s.date)
        mv_pre = market_value(pre["close"], pre["date"], ref_shares, ref_date, s.ticker, splits)
        mv_post = market_value(post["close"], post["date"], ref_shares, ref_date, s.ticker, splits)
        assert mv_post / mv_pre == pytest.approx(1.0, abs=0.15), f"{s.ticker} {s.date} market value jump"
