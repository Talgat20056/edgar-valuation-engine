# EDGAR Valuation Engine

Pulls annual (10-K) income statement, balance sheet and cash flow data for US-listed
companies from SEC EDGAR XBRL, stores it in SQLite, and (in later stages) computes DuPont,
free cash flow, comparables and a simple DCF, then tests whether the valuation gap
predicts 12-month forward returns.

**Status:** Gate 2 (metrics, DCF, sector comps, spot check against a public source).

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

Outputs:
- `data/edgar.db` – SQLite database (git-ignored; rebuild it locally): annual statements,
  trailing-twelve-month statements built from 10-Qs (`ttm`), cover-page share counts,
  `metrics` (annual) and `metrics_ttm` (DuPont, ROIC, FCF, margins, growth), `prices`,
  and `comps` (EV/EBITDA, P/E, EV/Sales on TTM figures vs sector peers)
- `reports/gate1_validation.md` and `.csv` – Assets = Liabilities + Equity check
- `reports/gate2_spotcheck.md` – my metrics vs Yahoo Finance for 5 companies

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

## Disclaimer

Independent analysis using public data. Not affiliated with or endorsed by any of the
companies named in this repository. Not investment advice.
