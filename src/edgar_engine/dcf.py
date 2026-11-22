"""Simple 5-year free-cash-flow DCF. Every input is explicit; nothing has a default.

Method (each step is an assumption worth stating):
- FCF_t = FCF_{t-1} x (1 + g_t) for t = 1..5, starting from the latest fiscal year's FCF.
- Cash flows are discounted at end of year: PV_t = FCF_t / (1 + WACC)^t (no mid-year convention).
- Terminal value (Gordon growth) at year 5: TV = FCF_5 x (1 + g_T) / (WACC - g_T).
- Enterprise value = sum of PV_t + PV(TV).
- Equity value = EV - net debt - non-controlling interest; per share uses the latest
  fiscal year's weighted diluted share count.

CLI example (all arguments required):
  python -m edgar_engine.dcf --ticker AAPL --growth 0.06,0.06,0.05,0.04,0.03 \
      --wacc 0.09 --terminal-growth 0.025
"""
from __future__ import annotations

import argparse
import math
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

from . import config

PROJECTION_YEARS = 5


@dataclass(frozen=True)
class DCFInputs:
    base_fcf: float
    fcf_growth: tuple[float, ...]  # one rate per projection year, exactly 5
    wacc: float
    terminal_growth: float
    net_debt: float  # total debt - cash
    minority_interest: float
    diluted_shares: float

    def __post_init__(self) -> None:
        if len(self.fcf_growth) != PROJECTION_YEARS:
            raise ValueError(f"fcf_growth needs exactly {PROJECTION_YEARS} rates")
        if self.wacc <= self.terminal_growth:
            raise ValueError("WACC must exceed terminal growth (Gordon model diverges)")
        if self.wacc <= -1:
            raise ValueError("WACC must be greater than -100%")
        if not self.diluted_shares > 0:
            raise ValueError("diluted_shares must be positive")
        for name in ("base_fcf", "net_debt", "minority_interest"):
            if not math.isfinite(getattr(self, name)):
                raise ValueError(f"{name} must be a finite number")


@dataclass(frozen=True)
class DCFResult:
    projected_fcf: tuple[float, ...]
    discount_factors: tuple[float, ...]
    pv_fcf: tuple[float, ...]
    terminal_value: float
    pv_terminal_value: float
    enterprise_value: float
    equity_value: float
    value_per_share: float

    @property
    def terminal_share_of_ev(self) -> float:
        return self.pv_terminal_value / self.enterprise_value if self.enterprise_value else math.nan


def run_dcf(inp: DCFInputs) -> DCFResult:
    fcf, projected = inp.base_fcf, []
    for g in inp.fcf_growth:
        fcf *= 1 + g
        projected.append(fcf)
    factors = [1 / (1 + inp.wacc) ** t for t in range(1, PROJECTION_YEARS + 1)]
    pv = [f * d for f, d in zip(projected, factors)]
    tv = projected[-1] * (1 + inp.terminal_growth) / (inp.wacc - inp.terminal_growth)
    pv_tv = tv * factors[-1]
    ev = sum(pv) + pv_tv
    equity = ev - inp.net_debt - inp.minority_interest
    return DCFResult(tuple(projected), tuple(factors), tuple(pv), tv, pv_tv, ev, equity,
                     equity / inp.diluted_shares)


def inputs_from_db(ticker: str, fcf_growth: tuple[float, ...], wacc: float,
                   terminal_growth: float, db_path: Path = config.DB_PATH) -> tuple[DCFInputs, dict]:
    """Base FCF, net debt, NCI and shares from the latest fiscal year in the metrics table."""
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            """SELECT m.fiscal_year, m.period_end, m.fcf, m.total_debt, m.cash,
                      m.noncontrolling_interest, m.shares_diluted
               FROM metrics m JOIN companies c USING (cik)
               WHERE c.ticker = ? AND m.fcf IS NOT NULL
               ORDER BY m.period_end DESC LIMIT 1""", (ticker.upper(),)).fetchone()
    if row is None:
        raise KeyError(f"No fiscal year with FCF for {ticker}")
    fy, end, fcf, debt, cash, nci, shares = row
    if debt is None or cash is None or shares is None:
        raise ValueError(f"{ticker} FY{fy}: missing debt, cash or shares; cannot value equity")
    # Per-share value on today's share basis: convert across any split after year end.
    with sqlite3.connect(db_path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
        if {"splits", "prices"} <= tables:
            import pandas as pd
            from .prices import shares_at
            splits = pd.read_sql("SELECT * FROM splits WHERE ticker = ?", conn, params=(ticker.upper(),))
            today = conn.execute("SELECT MAX(date) FROM prices").fetchone()[0]
            shares = shares_at(shares, end, today, ticker.upper(), splits)
    inp = DCFInputs(base_fcf=fcf, fcf_growth=tuple(fcf_growth), wacc=wacc,
                    terminal_growth=terminal_growth, net_debt=debt - cash,
                    minority_interest=nci or 0.0, diluted_shares=shares)
    return inp, {"fiscal_year": fy, "period_end": end}


def _rates(text: str) -> tuple[float, ...]:
    return tuple(float(x) for x in text.split(","))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="5-year FCF DCF with explicit inputs")
    p.add_argument("--ticker", required=True)
    p.add_argument("--growth", required=True, type=_rates,
                   help="five comma-separated FCF growth rates, e.g. 0.06,0.05,0.05,0.04,0.03")
    p.add_argument("--wacc", required=True, type=float)
    p.add_argument("--terminal-growth", required=True, type=float)
    a = p.parse_args(argv)
    inp, meta = inputs_from_db(a.ticker, a.growth, a.wacc, a.terminal_growth)
    res = run_dcf(inp)
    bn = lambda x: f"{x / 1e9:,.1f}"
    print(f"{a.ticker.upper()} DCF  base FY{meta['fiscal_year']} (period end {meta['period_end']})")
    print(f"  inputs: base FCF ${bn(inp.base_fcf)}bn, growth {list(inp.fcf_growth)}, "
          f"WACC {inp.wacc:.2%}, terminal growth {inp.terminal_growth:.2%}")
    for t, (f, pv) in enumerate(zip(res.projected_fcf, res.pv_fcf), 1):
        print(f"  year {t}: FCF ${bn(f)}bn  PV ${bn(pv)}bn")
    print(f"  terminal value ${bn(res.terminal_value)}bn, PV ${bn(res.pv_terminal_value)}bn "
          f"({res.terminal_share_of_ev:.0%} of EV)")
    print(f"  EV ${bn(res.enterprise_value)}bn - net debt ${bn(inp.net_debt)}bn - NCI "
          f"${bn(inp.minority_interest)}bn = equity ${bn(res.equity_value)}bn")
    print(f"  / {inp.diluted_shares / 1e9:,.3f}bn diluted shares = ${res.value_per_share:,.2f} per share")
    return 0


if __name__ == "__main__":
    sys.exit(main())
