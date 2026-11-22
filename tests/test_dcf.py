"""DCF, hand-calculated.

Base FCF 100 growing 10% a year for 5 years: 110, 121, 133.1, 146.41, 161.051.
WACC is also 10%, so every year's present value is exactly 100 -> sum 500.
Terminal value at 2% growth: 161.051 x 1.02 / (0.10 - 0.02) = 2,053.40025;
discounted by 1.1^5 = 1.61051 -> 1,275.
EV = 500 + 1,275 = 1,775. Equity = 1,775 - net debt 50 - NCI 25 = 1,700.
Per share over 10 shares = 170.
"""
import pytest

from edgar_engine.dcf import DCFInputs, run_dcf


def inputs(**over):
    base = dict(base_fcf=100.0, fcf_growth=(0.10,) * 5, wacc=0.10, terminal_growth=0.02,
                net_debt=50.0, minority_interest=25.0, diluted_shares=10.0)
    return DCFInputs(**{**base, **over})


def test_dcf_hand_calculated():
    r = run_dcf(inputs())
    assert r.projected_fcf == pytest.approx((110, 121, 133.1, 146.41, 161.051))
    assert r.pv_fcf == pytest.approx((100,) * 5)
    assert r.terminal_value == pytest.approx(2053.40025)
    assert r.pv_terminal_value == pytest.approx(1275)
    assert r.enterprise_value == pytest.approx(1775)
    assert r.equity_value == pytest.approx(1700)
    assert r.value_per_share == pytest.approx(170)
    assert r.terminal_share_of_ev == pytest.approx(1275 / 1775)


def test_dcf_requires_every_input():
    with pytest.raises(TypeError):
        DCFInputs(base_fcf=100.0, fcf_growth=(0.1,) * 5, wacc=0.1)  # no hidden defaults


@pytest.mark.parametrize("over", [
    dict(fcf_growth=(0.1,) * 4),          # not 5 years
    dict(wacc=0.02, terminal_growth=0.02),  # WACC must exceed terminal growth
    dict(diluted_shares=0.0),
    dict(base_fcf=float("nan")),
])
def test_dcf_rejects_bad_inputs(over):
    with pytest.raises(ValueError):
        inputs(**over)
