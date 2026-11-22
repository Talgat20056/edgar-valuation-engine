# EDGAR Valuation Engine

Pulls annual (10-K) and quarterly (10-Q) statements for 78 US large caps from SEC
EDGAR XBRL, stores them in SQLite, computes DuPont, ROIC, free cash flow, sector comps
and a simple DCF, and tests whether the valuation gap predicts 12-month forward returns.

**Status:** Gate 3 (backtest) done.

## Result

**No. The valuation gap did not predict 12-month returns in this universe, and the
pre-registered test fails.** Buying the most "undervalued" fifth of companies and avoiding
the most "overvalued" fifth would have lost money relative to the reverse:

| Test (pre-registered) | Q5 − Q1 spread per year | t-stat | Years with positive spread |
|---|---:|---:|---:|
| DCF-implied gap, annual, 2013–2025 (primary) | −3.3% | −1.63 | 38% |
| EV/EBITDA vs sector peers, annual, 2010–2025 | −12.0% | −2.55 | 31% |
| DCF-implied gap, quarterly on TTM, 2010–2025 | −4.3% | −2.28 (Newey-West) | 32% |

The negative sign holds in both halves of the sample and within sectors (an exploratory,
not pre-registered, check). Full results: [reports/gate3_backtest.md](reports/gate3_backtest.md);
design fixed in advance: [reports/gate3_preregistration.md](reports/gate3_preregistration.md);
every run, including reruns after fixes: [reports/gate3_variants_log.md](reports/gate3_variants_log.md).

**Business conclusion.** For US large caps in 2010–2026, a mechanical valuation gap
(a simple FCF DCF with one discount rate, or "cheap versus sector peers") was not a
buy signal; looking cheap was, if anything, a warning that the market expected weaker
growth or higher risk than the model assumed. The engine is useful for screening and
for explaining what a price implies, not as a standalone stock-selection rule. Before
trusting any valuation signal, it should be conditioned on growth, quality and
company-specific risk (discount rate), and tested on a survivorship-free universe.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install -e .
cp .env.example .env   # then put your own name and contact email in SEC_USER_AGENT
```

## Run

```bash
.venv/bin/python -m edgar_engine.build      # fetch (cached), normalize, validate
.venv/bin/pytest
```

If `import edgar_engine` fails after the editable install (on macOS, Python 3.13+
skips `.pth` files that carry the "hidden" file flag), prefix the command with
`PYTHONPATH=src`.

Gate 2:

```bash
.venv/bin/python -m edgar_engine.build_gate2   # metrics, prices, comps -> SQLite
.venv/bin/python -m edgar_engine.spotcheck     # compare 5 companies with Yahoo Finance
.venv/bin/python -m edgar_engine.dcf --ticker KO --growth 0.04,0.04,0.04,0.03,0.03 \
    --wacc 0.08 --terminal-growth 0.025        # every DCF input is required
```

Gate 3:

```bash
.venv/bin/python -m edgar_engine.backtest --note "why this run"   # every run is logged
```

Outputs:
- `data/edgar.db` – SQLite database (git-ignored; rebuild it locally): annual statements,
  trailing-twelve-month statements built from 10-Qs (`ttm`), cover-page share counts,
  `metrics` (annual) and `metrics_ttm` (DuPont, ROIC, FCF, margins, growth), `prices`,
  and `comps` (EV/EBITDA, P/E, EV/Sales on TTM figures vs sector peers)
- `reports/gate1_validation.md` and `.csv` – Assets = Liabilities + Equity check
- `reports/gate2_spotcheck.md` – my metrics vs Yahoo Finance for 5 companies (my figures
  and the gaps only; Yahoo's figures are not redistributed)
- `reports/gate3_*.md` – pre-registration, backtest results, log of every run

## Data

- Source: [SEC EDGAR XBRL APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
  (`company_tickers.json`, `companyfacts`). SEC filings are public information; see the
  SEC's [website policies](https://www.sec.gov/privacy) and
  [fair access guidance](https://www.sec.gov/os/accessing-edgar-data).
- Requests are limited to 8 per second (SEC cap: 10) and every raw response is cached
  under `data/raw/`, which is not committed.
- Prices and the spot-check comparison come from Yahoo Finance via the unofficial
  [yfinance](https://github.com/ranaroussi/yfinance) library (Apache-2.0). Yahoo's terms
  restrict redistribution of its data, so prices are cached under `data/cache/`
  (git-ignored) and not committed.
- Trailing-twelve-month figures: last fiscal year + current year-to-date − prior-year
  year-to-date, all from filings; each TTM row is dated by the 10-Q that completes it.
  This is deliberate: a TTM row exists only once its 10-Q is public, so there is no
  look-ahead. For example, NVDA's TTM in the November 2026 comps stops at the quarter
  ending July 2026, because its October-quarter 10-Q had not been filed by the
  valuation date (data vendors already include those earnings from the press release).
- Market values and per-share figures: Yahoo's `close` is split-adjusted to today's
  share basis. Market value at any date = the price actually traded that day x the
  as-reported share count converted across true splits; spin-off price adjustments in
  Yahoo's split list are undone for prices but never applied to share counts. All
  multiples are built from totals (P/E = market value / net income), so splits and
  share-count changes cannot mix per-share bases. `tests/test_splits.py` checks every
  split in the data.
- Known gap: DE reports long-term debt only under a company-specific XBRL tag in
  FY2016 and FY2022 onward, which the companyfacts API does not include. Its EV and EV
  multiples are N/A in those periods (with the reason in `comps.ev_note`).
- Each value keeps the `filed` date of the filing it came from, so later analysis can use
  only information that was public on a given date.

## Universe and survivorship bias

78 large caps in 8 sectors (`src/edgar_engine/universe.py`); banks, insurers and
utilities are excluded because free cash flow and EV are not meaningful for them.
The list was chosen in 2026 from companies that are large today. That is
**survivorship bias**: companies that shrank, were acquired or failed after 2010 are
absent, and every company in the sample survived and stayed large. It raises the
returns of all quintiles, and its effect on the spread between them is unknown in
sign. Some histories are shorter because of corporate changes (GOOGL from 2015, MDT
from 2015, DIS from 2019, ABBV from 2013); XOM uses its predecessor registrant
(CIK 34088) because its ticker moved to a new holding company in 2026.

Balance-sheet check across all 1,297 company-years: 4 failures (BKNG 2010–2012,
PM 2012), where the gap is in a line tagged with a company-specific XBRL tag.

## Disclaimer

Independent analysis using public data. Not affiliated with or endorsed by any of the
companies named in this repository. Not investment advice.
