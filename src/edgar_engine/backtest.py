"""Gate 3 backtest: does the valuation gap predict 12-month forward returns?

The design is fixed in reports/gate3_preregistration.md. Every configuration below
spells out all of its parameters (no defaults), and every run is appended to
reports/gate3_runs.jsonl, from which reports/gate3_variants_log.md is rebuilt, so no
variant can be run quietly.

Point-in-time rule: at rebalance date R, only metric rows with available_date < R and
share counts from filings filed before R are used. The gap uses the close on the last
trading day on or before R; the 12-month return starts from that same close and uses
split- and dividend-adjusted prices.

Usage: python -m edgar_engine.backtest --note "why this run"
"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import config
from .dcf import DCFInputs, run_dcf
from .metrics import years_back_index
from .prices import market_value

RUNS_LOG = config.REPORTS_DIR / "gate3_runs.jsonl"


@dataclass(frozen=True)
class BacktestConfig:
    name: str
    signal: str                 # "dcf" | "comps_ev_ebitda"
    basis: str                  # "annual" (10-K metrics) | "ttm" (TTM metrics)
    rebalance_dates: tuple[str, ...]
    max_staleness_days: int     # latest period end must be within this of R
    wacc: float
    terminal_growth: float
    g1_floor: float
    g1_cap: float
    min_companies: int
    nw_lags: int                # 0 = plain t-statistic
    split_date: str             # out-of-sample split
    sector_neutral: bool        # rank on gap minus its sector median (exploratory only)
    preregistered: bool


def annual_dates(first_year: int, last_year: int) -> tuple[str, ...]:
    return tuple(f"{y}-07-01" for y in range(first_year, last_year + 1))


def quarterly_dates(first: str, last: str) -> tuple[str, ...]:
    return tuple(d.strftime("%Y-%m-%d") for d in pd.date_range(first, last, freq="QS"))


# Pre-registered configurations (reports/gate3_preregistration.md)
COMMON = dict(wacc=0.08, terminal_growth=0.025, g1_floor=-0.05, g1_cap=0.15, min_companies=25,
              sector_neutral=False, preregistered=True)
PREREGISTERED: tuple[BacktestConfig, ...] = (
    BacktestConfig(name="primary_dcf_annual", signal="dcf", basis="annual",
                   rebalance_dates=annual_dates(2010, 2025), max_staleness_days=548,
                   nw_lags=0, split_date="2018-01-01", **COMMON),
    BacktestConfig(name="secondary_comps_annual", signal="comps_ev_ebitda", basis="annual",
                   rebalance_dates=annual_dates(2010, 2025), max_staleness_days=548,
                   nw_lags=0, split_date="2018-01-01", **COMMON),
    BacktestConfig(name="robust_dcf_quarterly_ttm", signal="dcf", basis="ttm",
                   rebalance_dates=quarterly_dates("2010-07-01", "2025-10-01"),
                   max_staleness_days=274, nw_lags=3, split_date="2018-01-01", **COMMON),
)

# Added after the first results, NOT pre-registered, never used for the verdict: the
# primary test with quintiles formed within sectors, to show how much of the result is
# a sector bet created by using one discount rate for every company.
EXPLORATORY: tuple[BacktestConfig, ...] = (
    BacktestConfig(name="exploratory_dcf_annual_sector_neutral", signal="dcf", basis="annual",
                   rebalance_dates=annual_dates(2010, 2025), max_staleness_days=548,
                   nw_lags=0, split_date="2018-01-01",
                   **{**COMMON, "sector_neutral": True, "preregistered": False}),
)


# ---------------------------------------------------------------- building blocks

def growth_path(g1: float, terminal_growth: float, years: int = 5) -> tuple[float, ...]:
    """Linear fade from g1 in year 1 to terminal growth in year 5."""
    return tuple(g1 + (terminal_growth - g1) * (t - 1) / (years - 1) for t in range(1, years + 1))


def dcf_equity(base_fcf: float, g1: float, wacc: float, terminal_growth: float,
               net_debt: float, nci: float) -> float:
    inp = DCFInputs(base_fcf=base_fcf, fcf_growth=growth_path(g1, terminal_growth), wacc=wacc,
                    terminal_growth=terminal_growth, net_debt=net_debt,
                    minority_interest=nci, diluted_shares=1.0)
    return run_dcf(inp).equity_value


def valuation_gap(implied_equity: float, mkt_value: float) -> float:
    if not (math.isfinite(implied_equity) and math.isfinite(mkt_value)) or mkt_value <= 0:
        return math.nan
    return implied_equity / mkt_value - 1


def assign_quintiles(values: pd.Series) -> pd.Series:
    """1 = lowest gap ... 5 = highest gap (most undervalued). Ties broken by order."""
    ranks = values.rank(method="first")
    return pd.qcut(ranks, 5, labels=[1, 2, 3, 4, 5]).astype(int)


def t_stat(x) -> float:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 2 or x.std(ddof=1) == 0:
        return math.nan
    return x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))


def newey_west_t(x, lags: int) -> float:
    """Mean / Newey-West standard error with Bartlett weights (for overlapping returns)."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 2:
        return math.nan
    d = x - x.mean()
    var = (d @ d) / n
    for lag in range(1, lags + 1):
        w = 1 - lag / (lags + 1)
        var += 2 * w * (d[lag:] @ d[:-lag]) / n
    return x.mean() / math.sqrt(var / n) if var > 0 else math.nan


def spearman(a: pd.Series, b: pd.Series) -> float:
    ok = a.notna() & b.notna()
    if ok.sum() < 3:
        return math.nan
    ra, rb = a[ok].rank(), b[ok].rank()
    if ra.std() == 0 or rb.std() == 0:
        return math.nan  # no variation: correlation undefined
    return float(np.corrcoef(ra, rb)[0, 1])


class PriceBook:
    """Fast last-trading-day-on-or-before lookups per ticker."""

    def __init__(self, prices: pd.DataFrame) -> None:
        self._d = {}
        for t, g in prices.sort_values("date").groupby("ticker"):
            self._d[t] = (g["date"].to_numpy(dtype=str), g["close"].to_numpy(float),
                          g["adj_close"].to_numpy(float))

    def on_or_before(self, ticker: str, d: str):
        if ticker not in self._d:
            return None
        dates, close, adj = self._d[ticker]
        i = np.searchsorted(dates, d, side="right") - 1
        if i < 0:
            return None
        return dates[i], close[i], adj[i]

    def forward_return(self, ticker: str, start: str, years: int = 1) -> float:
        a = self.on_or_before(ticker, start)
        end = (pd.Timestamp(start) + pd.DateOffset(years=years)).strftime("%Y-%m-%d")
        b = self.on_or_before(ticker, end)
        # the start price must be near R, and the series must reach the end of the window
        if a is None or b is None or (pd.Timestamp(start) - pd.Timestamp(a[0])).days > 7 \
                or (pd.Timestamp(end) - pd.Timestamp(b[0])).days > 7:
            return math.nan
        return b[2] / a[2] - 1


# ---------------------------------------------------------------- signals

def add_history(metrics: pd.DataFrame) -> pd.DataFrame:
    """FCF one and two years earlier (same company, period ending ~1/2 years before)."""
    m = metrics.sort_values(["cik", "period_end"]).reset_index(drop=True)
    for years, col in ((1, "fcf_1y"), (2, "fcf_2y")):
        idx = years_back_index(m, years)
        vals = pd.Series(math.nan, index=m.index)
        ok = idx.dropna()
        vals[ok.index] = m["fcf"].to_numpy()[ok.astype(int).to_numpy()]
        m[col] = vals
    return m


def latest_public(metrics: pd.DataFrame, R: str, max_staleness_days: int) -> pd.DataFrame:
    oldest = (pd.Timestamp(R) - pd.Timedelta(days=max_staleness_days)).strftime("%Y-%m-%d")
    m = metrics[(metrics["available_date"] < R) & (metrics["period_end"] >= oldest)]
    return m.sort_values("period_end").groupby("cik").tail(1)


def market_value_at(row: dict, R: str, book: PriceBook, cover: pd.DataFrame,
                    splits: pd.DataFrame) -> tuple[float, str]:
    p = book.on_or_before(row["ticker"], R)
    if p is None or (pd.Timestamp(R) - pd.Timestamp(p[0])).days > 7:
        return math.nan, "no price near R"
    c = cover[(cover["cik"] == row["cik"]) & (cover["filed"] < R)]
    if len(c):
        last = c.sort_values("filed").iloc[-1]
        shares, basis, src = last["shares"], last["filed"], "cover"
    else:
        shares, basis, src = row["shares_diluted"], row["available_date"], "weighted diluted"
    return market_value(p[1], p[0], shares, basis, row["ticker"], splits), src


def build_cohort(cfg: BacktestConfig, R: str, metrics: pd.DataFrame, companies: pd.DataFrame,
                 book: PriceBook, cover: pd.DataFrame, splits: pd.DataFrame) -> pd.DataFrame:
    rows = []
    latest = latest_public(metrics, R, cfg.max_staleness_days).merge(
        companies[["cik", "ticker", "sector"]], on="cik")
    for r in latest.to_dict("records"):
        mv, src = market_value_at(r, R, book, cover, splits)
        debt, cash = r["total_debt"], r["cash"]
        nci = r["noncontrolling_interest"] if pd.notna(r["noncontrolling_interest"]) else 0.0
        ok_bs = pd.notna(debt) and pd.notna(cash)
        rec = {"cik": r["cik"], "ticker": r["ticker"], "sector": r["sector"], "R": R,
               "period_end": r["period_end"], "available_date": r["available_date"],
               "market_value": mv, "shares_source": src, "implied_equity": math.nan,
               "excluded": ""}
        if not math.isfinite(mv):
            rec["excluded"] = "no market value"
        elif not ok_bs:
            rec["excluded"] = "debt or cash missing"
        rec["ev"] = mv + debt - cash + nci if ok_bs and math.isfinite(mv) else math.nan
        rec["ebitda"], rec["net_debt"], rec["nci"] = r["ebitda"], (debt - cash) if ok_bs else math.nan, nci
        if cfg.signal == "dcf" and not rec["excluded"]:
            fcfs = [r["fcf"], r["fcf_1y"], r["fcf_2y"]]
            g = r["revenue_cagr_3y"]
            if not all(pd.notna(f) for f in fcfs):
                rec["excluded"] = "fewer than 3 years of FCF"
            elif np.mean(fcfs) <= 0:
                rec["excluded"] = "base FCF <= 0"
            elif pd.isna(g):
                rec["excluded"] = "no 3-year revenue CAGR"
            else:
                g1 = min(max(g, cfg.g1_floor), cfg.g1_cap)
                rec["implied_equity"] = dcf_equity(float(np.mean(fcfs)), g1, cfg.wacc,
                                                   cfg.terminal_growth, debt - cash, nci)
        rows.append(rec)
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    if cfg.signal == "comps_ev_ebitda":
        df["multiple"] = np.where((df["ebitda"] > 0) & df["ev"].notna() & (df["excluded"] == ""),
                                  df["ev"] / df["ebitda"], np.nan)
        med = pd.Series(math.nan, index=df.index)
        for _, idx in df.groupby("sector").groups.items():
            for i in idx:
                peers = df.loc[[j for j in idx if j != i], "multiple"].dropna()
                med[i] = peers.median() if len(peers) else math.nan
        df["peer_median"] = med
        ok = df["multiple"].notna() & df["peer_median"].notna()
        df.loc[ok, "implied_equity"] = (df.loc[ok, "peer_median"] * df.loc[ok, "ebitda"]
                                        - df.loc[ok, "net_debt"] - df.loc[ok, "nci"])
        df.loc[(df["excluded"] == "") & ~ok, "excluded"] = "EBITDA <= 0 or no peers"
    df["gap"] = [valuation_gap(e, mv) for e, mv in zip(df["implied_equity"], df["market_value"])]
    return df


# ---------------------------------------------------------------- portfolios

def evaluate_cohort(cohort: pd.DataFrame, universe: list[str], R: str, book: PriceBook,
                    min_companies: int, sector_neutral: bool = False) -> tuple[dict, pd.DataFrame]:
    fwd = {t: book.forward_return(t, R) for t in universe}
    bench_vals = [v for v in fwd.values() if math.isfinite(v)]
    out = {"R": R, "n_universe_returns": len(bench_vals),
           "benchmark": float(np.mean(bench_vals)) if bench_vals else math.nan}
    c = cohort.copy()
    c["fwd_return"] = c["ticker"].map(fwd)
    valid = c[c["gap"].notna() & c["fwd_return"].notna()].copy()
    out["n_valid"] = len(valid)
    if len(valid) < min_companies:
        out["skipped"] = f"only {len(valid)} valid companies (< {min_companies})"
        return out, valid
    rank_on = valid["gap"]
    if sector_neutral:
        rank_on = valid["gap"] - valid.groupby("sector")["gap"].transform("median")
    valid["quintile"] = assign_quintiles(rank_on)
    valid["excess"] = valid["fwd_return"] - out["benchmark"]
    for q in range(1, 6):
        out[f"q{q}_excess"] = float(valid.loc[valid["quintile"] == q, "excess"].mean())
    out["spread"] = out["q5_excess"] - out["q1_excess"]
    out["ic"] = spearman(rank_on, valid["fwd_return"])  # on the quantity actually ranked
    q5 = valid[valid["quintile"] == 5]
    out["q5_beat"], out["q5_n"] = int((q5["excess"] > 0).sum()), len(q5)
    out["skipped"] = ""
    return out, valid


def summarize(per: pd.DataFrame, nw_lags: int) -> dict:
    p = per[per["skipped"] == ""]
    if p.empty:
        return {"n_cohorts": 0}
    tfun = (lambda x: newey_west_t(x, nw_lags)) if nw_lags else t_stat
    return {
        "n_cohorts": int(len(p)),
        "avg_companies": float(p["n_valid"].mean()),
        "mean_spread": float(p["spread"].mean()),
        "t_spread": float(tfun(p["spread"])),
        "hit_rate": float((p["spread"] > 0).mean()),
        "mean_ic": float(p["ic"].mean()),
        "t_ic": float(tfun(p["ic"])),
        "q5_stock_hit_rate": float(p["q5_beat"].sum() / p["q5_n"].sum()),
        **{f"q{q}_mean_excess": float(p[f"q{q}_excess"].mean()) for q in range(1, 6)},
    }


def run_config(cfg: BacktestConfig, data: dict) -> dict:
    metrics = data["metrics_ttm" if cfg.basis == "ttm" else "metrics"]
    per, holdings, exclusions = [], [], []
    for R in cfg.rebalance_dates:
        cohort = build_cohort(cfg, R, metrics, data["companies"], data["book"], data["cover"],
                              data["splits"])
        if not cohort.empty:
            exclusions.append(cohort["excluded"].replace("", "included").value_counts().rename(R))
        res, valid = evaluate_cohort(cohort, data["companies"]["ticker"].tolist(), R,
                                     data["book"], cfg.min_companies, cfg.sector_neutral)
        per.append(res)
        holdings.append(valid)
    per = pd.DataFrame(per)
    early = per[per["R"] < cfg.split_date]
    late = per[per["R"] >= cfg.split_date]
    return {
        "config": cfg, "per_cohort": per,
        "holdings": pd.concat(holdings, ignore_index=True) if holdings else pd.DataFrame(),
        "exclusions": pd.concat(exclusions, axis=1).fillna(0).astype(int).T if exclusions else pd.DataFrame(),
        "summary": summarize(per, cfg.nw_lags),
        "summary_early": summarize(early, cfg.nw_lags),
        "summary_late": summarize(late, cfg.nw_lags),
    }


# ---------------------------------------------------------------- IO

def point_in_time_wide(long: pd.DataFrame) -> pd.DataFrame:
    """Each row as originally reported in the filing that completes it.

    The filing date of a row is the most common `filed` date among its items (the 10-K
    for annual rows, the 10-Q for TTM rows; carried-forward or derived items can carry
    other dates). Item values first filed after that date are dropped (treated as not
    yet reported), and the row is available on that date. Without this, one item first
    tagged in a later filing would hold the whole row back by a year (it affected 438 of
    1,297 annual rows), which silently removes data from the backtest.
    """
    from .line_items import LINE_ITEMS
    key = ["cik", "period_end"]
    base = long.groupby(key)["filed"].agg(lambda s: s.mode().min()).rename("row_filed")
    long = long.join(base, on=key)
    kept = long[long["filed"] <= long["row_filed"]]
    names = [i.name for i in LINE_ITEMS]
    wide = (kept.pivot_table(index=key, columns="item", values="value", aggfunc="first")
            .reindex(columns=names))
    wide.columns.name = None
    meta = long.groupby(key).agg(fiscal_year=("fiscal_year", "first"),
                                 available_date=("row_filed", "first"))
    if "basis" in long.columns:
        meta["basis"] = long.groupby(key)["basis"].first().where(lambda b: b == "FY", "TTM")
    return meta.join(wide).reset_index()


def load_data() -> dict:
    from .metrics import compute_metrics
    from .ttm import fill_stable_flows
    with sqlite3.connect(config.DB_PATH) as conn:
        companies = pd.read_sql("SELECT * FROM companies", conn)
        annual_long = pd.read_sql("SELECT * FROM financials_long", conn)
        ttm_long = pd.read_sql("SELECT * FROM ttm_long", conn)
        cover = pd.read_sql("SELECT * FROM cover_shares", conn)
        splits = pd.read_sql("SELECT * FROM splits", conn)
        prices = pd.read_sql("SELECT * FROM prices", conn)
    metrics = add_history(compute_metrics(point_in_time_wide(annual_long)))
    metrics_ttm = add_history(compute_metrics(fill_stable_flows(point_in_time_wide(ttm_long))))
    return {"companies": companies, "metrics": metrics, "metrics_ttm": metrics_ttm,
            "cover": cover, "splits": splits, "book": PriceBook(prices)}


def _git_head() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, cwd=config.PROJECT_ROOT).stdout.strip()
    except OSError:
        return ""


def log_run(result: dict, note: str) -> None:
    cfg = result["config"]
    entry = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "git_head": _git_head(), "note": note,
             "config": {**asdict(cfg), "rebalance_dates": [cfg.rebalance_dates[0], cfg.rebalance_dates[-1],
                                                           len(cfg.rebalance_dates)]},
             "summary": result["summary"], "summary_early": result["summary_early"],
             "summary_late": result["summary_late"]}
    RUNS_LOG.parent.mkdir(parents=True, exist_ok=True)
    with RUNS_LOG.open("a") as fh:
        fh.write(json.dumps(entry) + "\n")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--note", required=True, help="why this run (recorded in the runs log)")
    a = p.parse_args(argv)
    data = load_data()
    results = [run_config(cfg, data) for cfg in PREREGISTERED + EXPLORATORY]
    for r in results:
        log_run(r, a.note)
    from .backtest_report import write_reports
    write_reports(results)
    for r in results:
        s = r["summary"]
        print(f"{r['config'].name}: cohorts {s.get('n_cohorts')}, spread {s.get('mean_spread', float('nan')):+.2%}, "
              f"t {s.get('t_spread', float('nan')):.2f}, hit {s.get('hit_rate', float('nan')):.0%}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
