# EDGAR Valuation Engine

Does a stock that looks cheap on its own filings go on to beat the market? This
project builds the numbers from scratch, from SEC filings, for 78 US large caps and
tests that question with a backtest designed in advance.

**Answer: no.** In portfolios formed each July from 2013 to 2025, the most
"undervalued" fifth of these companies did *worse* than the most "overvalued" fifth,
by 3.3% a year.

## Problem

Valuation screens ("trades below its DCF value", "cheap versus peers") are a common
starting point for stock selection. The question is whether the gap between a simple
model value and the market price carries information about the next 12 months'
return, once three common mistakes are avoided:

- **Look-ahead:** only figures that were public on each date may be used.
- **Restated data:** values must be as first reported, not as later revised.
- **Tuning after the fact:** parameters are fixed before any result is seen.

## Data

| Source | Used for | Licence and handling |
|---|---|---|
| [SEC EDGAR XBRL APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) (`companyfacts`, `company_tickers.json`) | Income statement, balance sheet and cash flow from every 10-K and 10-Q, 2009–2026 | Public information ([SEC website policies](https://www.sec.gov/privacy)). Requests capped at 8/s, below the SEC's [fair-access limit](https://www.sec.gov/os/accessing-edgar-data) of 10/s; raw JSON cached in `data/raw/` and not committed. |
| Yahoo Finance via [yfinance](https://github.com/ranaroussi/yfinance) (Apache-2.0 library) | Daily prices, splits, and a 5-company spot check | Yahoo's terms restrict redistribution, so prices are cached in `data/cache/` (git-ignored) and no Yahoo figures are committed. |

The SEC asks for a contact in the User-Agent. It is read only from the
`SEC_USER_AGENT` environment variable (a local `.env` file) and never logged.

## Method

```mermaid
flowchart TD
    subgraph SRC["Public data"]
        SEC["SEC EDGAR XBRL<br/>companyfacts · company_tickers"]
        YF["Yahoo Finance via yfinance<br/>prices · splits"]
    end

    subgraph G1["Gate 1: ingest and normalize"]
        CL["sec_client.py<br/>rate-limited, cached"]
        NORM["normalize.py + ttm.py<br/>XBRL tags → line items, as first reported"]
        VAL["validate.py<br/>assets = liabilities + equity"]
    end

    DB[("SQLite<br/>data/edgar.db")]

    subgraph G2["Gate 2: metrics"]
        MET["metrics.py<br/>DuPont · ROIC · FCF · TTM"]
        COMPS["comps.py<br/>EV/EBITDA · P/E vs sector"]
        SPOT["spotcheck.py<br/>vs Yahoo, 5 companies"]
    end

    subgraph G3["Gate 3: pre-registered backtest"]
        DCF["dcf.py<br/>5-year FCF DCF"]
        BT["backtest.py<br/>point-in-time quintiles"]
        LOG[("gate3_runs.jsonl<br/>every run logged")]
    end

    subgraph OUT["Outputs"]
        REP["reports/<br/>validation · spot check · backtest"]
        APP["Streamlit app"]
        FIG["README chart"]
    end

    SEC --> CL --> NORM --> DB
    NORM --> VAL --> REP
    YF --> COMPS
    YF --> BT
    DB --> MET --> COMPS --> DB
    MET --> SPOT --> REP
    DB --> BT
    DCF --> BT --> LOG --> REP
    LOG --> FIG
    DB --> APP
    LOG --> APP
```

1. **Ingest and normalize (Gate 1).** Each line item is mapped from a priority list of
   XBRL tags with fallbacks (for example, parent equity = total equity − NCI where only
   the total is tagged). Every value keeps the `filed` date of the filing it came from,
   and values are kept **as first reported**. Check: assets = liabilities + equity
   within 0.5% for 1,293 of 1,297 company-years.
2. **Metrics (Gate 2).** DuPont (net margin × asset turnover × equity multiplier),
   ROIC, free cash flow (cash from operations − capex), margins and growth, both
   annual and trailing twelve months (TTM) built from 10-Qs. Comps (EV/EBITDA, P/E,
   EV/Sales vs the sector median, excluding the company itself) use market values from
   traded prices × share counts adjusted for true splits only. Every metric has a
   hand-checked unit test. Spot check: 36 of 55 figures for 5 companies match Yahoo
   Finance exactly; every gap is traced to a definition difference
   ([reports/gate2_spotcheck.md](reports/gate2_spotcheck.md)).
3. **Backtest (Gate 3).** The design was
   [pre-registered](reports/gate3_preregistration.md) before any result was computed:
   - **Signal:** valuation gap = DCF-implied equity / market value − 1. The DCF uses a
     3-year average FCF, growth from the 3-year revenue CAGR (clipped to −5%…+15%)
     fading to 2.5%, and an 8% WACC for every company.
   - **Point in time:** at each rebalance date, only rows public *before* that date
     are used.
   - **Portfolios:** quintiles formed every 1 July, with 12-month returns
     (dividend-adjusted) measured against the equal-weight universe. Dates are
     scheduled from 2010, but the DCF signal needs 3 years of XBRL history, so the DCF
     tests have results for 2013–2025; the comps test for 2010–2025. The last cohort's
     returns run to June 2026. All year ranges below are portfolio-formation years.
   - **Robustness:** comps-based gap, quarterly rebalancing on TTM figures, and the
     sample split into cohorts before 2018 and from 2018 on.
   - **Run log:** every run, including reruns after bug fixes, is in
     [reports/gate3_variants_log.md](reports/gate3_variants_log.md).

## Results

| Test (pre-registered) | Q5 − Q1 spread per year | t-stat | Years with positive spread |
|---|---:|---:|---:|
| **DCF-implied gap, annual, 2013–2025 (primary)** | **−3.3%** | **−1.63** | **38%** |
| EV/EBITDA vs sector peers, annual, 2010–2025 | −12.0% | −2.55 | 31% |
| DCF-implied gap, quarterly on TTM, 2013–2025 | −4.3% | −2.28 (Newey-West) | 32% |

![Bar chart of the primary backtest's top-minus-bottom quintile spread for each annual cohort from 2013 to 2025: 5 of 13 years positive, mean −3.3% a year](reports/figures/gate3_spread_by_year.svg)

Three key results:

1. **The signal fails the pre-registered test.** It needed a positive spread with
   t ≥ 2 in both halves of the sample. Instead, the spread is negative: −3.3% a year
   (t −1.63), positive in only 5 of 13 years.
2. **No version of the signal rescues it.** All three pre-registered tests are
   negative, as are both halves of the sample (2013–2017 −2.5%, 2018–2025 −3.9%) and
   an exploratory within-sector version (−3.7%).
3. **The comps result is negative too, but only suggestive.** Companies at the
   biggest EV/EBITDA discount to their sector lagged those at the biggest premium by
   12.0% a year, 2010–2025. That is statistically significant at t −2.55, but it is
   one of several tests run, on a survivorship-biased sample, so it should be read as
   suggestive, not as a finding.

**Business conclusion.** For US large caps in portfolios formed 2010–2025 (2013–2025
for the DCF tests), a mechanical valuation gap was not a buy signal. Looking cheap on
a simple DCF, or against sector peers, was if anything a warning, consistent with the
market pricing in weaker growth or higher risk than the model assumed. That is an
interpretation; the backtest did not test it. A tool like this is useful for
screening and for explaining what a price implies, not as a stand-alone stock-selection rule. Before acting on any
valuation gap, it should be conditioned on growth, quality and a company-specific
discount rate, and tested on a universe without survivorship bias.

Full tables: [reports/gate3_backtest.md](reports/gate3_backtest.md).

## Limitations

- **Survivorship bias.** The 78 companies were chosen in 2026 from today's large
  caps (`src/edgar_engine/universe.py`; no banks, insurers or utilities). Companies
  that shrank, were acquired or failed after 2010 are missing. This raises returns
  for every quintile; its effect on the spread is unknown in sign. A fix needs
  historical index membership, which SEC data does not provide.
- **One discount rate.** An 8% WACC for every company makes the DCF gap close to a
  growth-adjusted FCF yield and tilts the quintiles by sector. The within-sector check
  is also negative, but company-specific risk is not modelled.
- **Low statistical power.** 13 annual cohorts for the primary test, 2013–2025 (the
  2010–2012 dates lack the 3 years of XBRL history the design requires), and about
  13 companies per quintile.
- **Strict point-in-time rule drops some data.** "As first reported" excludes items
  first tagged in a later filing. About 2–6 companies per cohort are left out for
  missing debt or cash.
- **Data gaps.** DE reports long-term debt under a company-specific tag in FY2016 and
  FY2022+, so its EV is N/A then (reason in `comps.ev_note`). BKNG 2010–2012 and PM
  2012 fail the balance-sheet check by 1.6–5%. XOM uses its predecessor registrant
  (CIK 34088), whose data stops at Q1 2026. HON's cover-page share count halved in
  Q2 2026, so the app flags a share-count mismatch for it.
- **TTM timing.** A TTM row exists only once its 10-Q is filed, so it can lag data
  vendors that use earnings press releases. For example, NVDA's TTM stops at the
  quarter ending July 2026.
- **No trading costs, taxes or shorting costs**; equal-weight portfolios.

## How to run

Requires Python 3.11+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # then put your own name and contact email in SEC_USER_AGENT
```

Build the database (`data/edgar.db`, git-ignored; first run downloads and caches about
80 SEC files and Yahoo prices):

```bash
PYTHONPATH=src .venv/bin/python -m edgar_engine.build         # Gate 1: fetch, normalize, validate
```

```bash
PYTHONPATH=src .venv/bin/python -m edgar_engine.build_gate2   # Gate 2: metrics, TTM, prices, comps
```

Run the app (company selector, 3-statement view, DCF with adjustable inputs, comps
table, backtest charts):

```bash
PYTHONPATH=src .venv/bin/streamlit run app/streamlit_app.py --server.address 127.0.0.1
```

Other commands:

```bash
PYTHONPATH=src .venv/bin/pytest                                              # 86 tests
```

```bash
PYTHONPATH=src .venv/bin/python -m edgar_engine.backtest --note "why this run"   # logged to reports/
```

```bash
PYTHONPATH=src .venv/bin/python -m edgar_engine.readme_chart                 # redraws the chart above
```

```bash
PYTHONPATH=src .venv/bin/python -m edgar_engine.dcf --ticker KO --growth 0.04,0.04,0.04,0.03,0.03 --wacc 0.08 --terminal-growth 0.025
```

`PYTHONPATH=src` is used instead of `pip install -e .` because, on macOS, Python 3.13+
skips `.pth` files that carry the "hidden" file flag, which breaks editable installs
in some setups. The app and the README chart recompute the logged backtest
configurations and refuse to show or write a result that differs from the last
logged run.

## Repository layout

```
src/edgar_engine/   ingestion (sec_client, normalize, ttm), metrics, dcf, comps,
                    backtest, app_data (app queries), readme_chart
app/                Streamlit app
tests/              unit tests with hand-checked examples
reports/            validation, spot check, pre-registration, backtest results, run log
```

## Disclaimer

Independent analysis using public data. Not affiliated with or endorsed by any of the
companies named in this repository, the SEC or Yahoo. Not investment advice.
