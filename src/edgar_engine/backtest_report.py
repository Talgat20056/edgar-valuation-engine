"""Markdown reports for the Gate 3 backtest and the log of every run."""
from __future__ import annotations

import json
import math

import pandas as pd

from . import config

REPORT = config.REPORTS_DIR / "gate3_backtest.md"
VARIANTS = config.REPORTS_DIR / "gate3_variants_log.md"


def _pct(x, signed=True) -> str:
    if x is None or not math.isfinite(x):
        return "n/a"
    return f"{x:+.1%}" if signed else f"{x:.0%}"


def _num(x, fmt="{:.2f}") -> str:
    return "n/a" if x is None or not math.isfinite(x) else fmt.format(x)


def verdict(s: dict, early: dict, late: dict) -> tuple[bool, str]:
    """Pre-registered rule: works only if the spread is positive with t >= 2 and holds
    (positive) in both halves."""
    if not s.get("n_cohorts"):
        return False, "no valid cohorts"
    ok = (s["mean_spread"] > 0 and s["t_spread"] >= 2
          and early.get("mean_spread", -1) > 0 and late.get("mean_spread", -1) > 0)
    why = (f"mean spread {_pct(s['mean_spread'])}, t = {_num(s['t_spread'])}; "
           f"2010–2017 {_pct(early.get('mean_spread'))}, 2018–2025 {_pct(late.get('mean_spread'))}")
    return ok, why


def _summary_row(name: str, s: dict) -> str:
    if not s.get("n_cohorts"):
        return f"| {name} | 0 | | | | | | |"
    return (f"| {name} | {s['n_cohorts']} | {s['avg_companies']:.0f} | {_pct(s['mean_spread'])} | "
            f"{_num(s['t_spread'])} | {_pct(s['hit_rate'], False)} | {_num(s['mean_ic'])} "
            f"(t {_num(s['t_ic'])}) | {_pct(s['q5_stock_hit_rate'], False)} |")


def write_reports(results: list[dict]) -> None:
    primary = results[0]
    ok, why = verdict(primary["summary"], primary["summary_early"], primary["summary_late"])
    s = primary["summary"]
    L = ["# Gate 3 – Does the valuation gap predict 12-month returns?", "",
         "Design fixed in advance: [gate3_preregistration.md](gate3_preregistration.md). "
         "Every run: [gate3_variants_log.md](gate3_variants_log.md).", "",
         "## Answer", ""]
    L += [f"**{'The signal passes' if ok else 'The signal fails'} the pre-registered test** "
          f"(needs a positive top-minus-bottom spread with t ≥ 2 that holds in both halves): {why}.", "",
          "Primary test (DCF-implied gap, annual rebalance, 1 July 2010–2025):", "",
          f"- Top-minus-bottom quintile spread: **{_pct(s.get('mean_spread'))} a year** "
          f"(12-month excess return of the most undervalued fifth minus the most overvalued fifth)",
          f"- t-statistic: **{_num(s.get('t_spread'))}** over {s.get('n_cohorts')} annual cohorts",
          f"- Hit rate: **{_pct(s.get('hit_rate'), False)}** of years had a positive spread", ""]

    L += ["## All pre-registered tests", "",
          "| Test | Cohorts | Avg companies | Q5 − Q1 spread | t | Hit rate | Rank IC | Q5 stocks beating benchmark |",
          "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in results:
        n = r["config"].name + ("" if r["config"].preregistered else " (exploratory, not pre-registered)")
        L.append(_summary_row(n, r["summary"]))
        L.append(_summary_row(f"{n}, 2010–2017", r["summary_early"]))
        L.append(_summary_row(f"{n}, 2018–2025", r["summary_late"]))
    L += ["", "t-statistics: plain for annual tests; Newey-West (3 lags) for the quarterly test, "
          "whose 12-month returns overlap.", ""]

    L += ["## Mean 12-month excess return by quintile", "",
          "Excess over the equal-weight universe. Q1 = most overvalued, Q5 = most undervalued.", "",
          "| Test | Q1 | Q2 | Q3 | Q4 | Q5 |", "|---|---:|---:|---:|---:|---:|"]
    for r in results:
        s2 = r["summary"]
        L.append(f"| {r['config'].name} | " + " | ".join(_pct(s2.get(f"q{q}_mean_excess")) for q in range(1, 6)) + " |")
    L.append("")

    per = primary["per_cohort"]
    L += ["## Primary test by cohort", "",
          "| Rebalance | Companies | Universe return | Q1 | Q2 | Q3 | Q4 | Q5 | Q5 − Q1 | Rank IC |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in per.to_dict("records"):
        if r.get("skipped"):
            L.append(f"| {r['R']} | {r['n_valid']} | {_pct(r['benchmark'])} | skipped: {r['skipped']} |||||||")
            continue
        L.append(f"| {r['R']} | {r['n_valid']} | {_pct(r['benchmark'])} | "
                 + " | ".join(_pct(r[f"q{q}_excess"]) for q in range(1, 6))
                 + f" | {_pct(r['spread'])} | {_num(r['ic'])} |")
    L.append("")

    ex = primary["exclusions"]
    if not ex.empty:
        tot = ex.sum().sort_values(ascending=False)
        L += ["## Primary test: why companies were left out (company-cohorts)", "",
              "| Reason | Count |", "|---|---:|"]
        L += [f"| {k} | {int(v)} |" for k, v in tot.items()]
        L.append("")

    L += ["## Caveats", "",
          "- **Survivorship bias.** The universe is today's large caps. Companies that shrank, "
          "were acquired or failed after 2010 are missing, and every company in the sample "
          "survived to 2026. This inflates returns for all quintiles; its effect on the spread "
          "is not known in sign.",
          f"- **Small sample.** {s.get('n_cohorts')} annual cohorts with results (out of "
          f"{len(primary['config'].rebalance_dates)} dates; the early ones lack 3 years of XBRL "
          f"history) of about {s.get('avg_companies', 0):.0f} companies; quintiles hold roughly "
          "10–15 names, so single stocks move quintile averages.",
          "- **One discount rate for all.** WACC is 8% for every company; no beta or credit "
          "spread. The DCF gap is therefore close to a growth-adjusted free-cash-flow yield.",
          "- **No costs.** Equal-weight, no transaction costs, taxes or shorting costs.",
          "- **Prices** come from Yahoo Finance (split- and dividend-adjusted closes for returns).",
          "", "Independent analysis using public data. Not affiliated with or endorsed by the "
          "companies named. Not investment advice.", ""]
    REPORT.write_text("\n".join(L))
    write_variants_log()


def write_variants_log() -> None:
    runs = [json.loads(line) for line in config.REPORTS_DIR.joinpath("gate3_runs.jsonl").read_text().splitlines() if line.strip()]
    L = ["# Gate 3 – Log of every backtest run", "",
         "Every configuration that was run, in order, including reruns after fixes. Built "
         "from `gate3_runs.jsonl`. No parameter was changed to improve a result. Three "
         "configurations are pre-registered; one sector-neutral variant was added after "
         "the first results as an explicitly exploratory check and is never used for the verdict.", "",
         "| # | Time (UTC) | Commit | Test | Note | Cohorts | Spread | t | Hit rate | 2010–17 spread | 2018–25 spread |",
         "|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for i, r in enumerate(runs, 1):
        s, e, l = r["summary"], r["summary_early"], r["summary_late"]
        L.append(f"| {i} | {r['timestamp']} | {r['git_head']} | {r['config']['name']} | {r['note']} | "
                 f"{s.get('n_cohorts', 0)} | {_pct(s.get('mean_spread'))} | {_num(s.get('t_spread'))} | "
                 f"{_pct(s.get('hit_rate'), False)} | {_pct(e.get('mean_spread'))} | {_pct(l.get('mean_spread'))} |")
    L += ["", "Parameters of each configuration are stored in full in `gate3_runs.jsonl`.", ""]
    VARIANTS.write_text("\n".join(L))
