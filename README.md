# EDGAR Valuation Engine

Pulls annual (10-K) income statement, balance sheet and cash flow data for US-listed
companies from SEC EDGAR XBRL, stores it in SQLite, and (in later stages) computes DuPont,
free cash flow, comparables and a simple DCF, then tests whether the valuation gap
predicts 12-month forward returns.

**Status:** Gate 1 (data ingestion, normalization, balance-sheet validation).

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

Outputs:
- `data/edgar.db` – SQLite database (git-ignored; rebuild it locally)
- `reports/gate1_validation.md` and `.csv` – Assets = Liabilities + Equity check

## Data

- Source: [SEC EDGAR XBRL APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
  (`company_tickers.json`, `companyfacts`). SEC filings are public information; see the
  SEC's [website policies](https://www.sec.gov/privacy) and
  [fair access guidance](https://www.sec.gov/os/accessing-edgar-data).
- Requests are limited to 8 per second (SEC cap: 10) and every raw response is cached
  under `data/raw/`, which is not committed.
- Each value keeps the `filed` date of the filing it came from, so later analysis can use
  only information that was public on a given date.

## Disclaimer

Independent analysis using public data. Not affiliated with or endorsed by any of the
companies named in this repository. Not investment advice.
