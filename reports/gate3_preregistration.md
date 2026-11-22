# Gate 3 – Pre-registration

Written before any backtest result was computed. Every parameter below is fixed. Any
run that deviates from it, including reruns after bug fixes, is recorded in
`gate3_variants_log.md` with the reason.

## Question

Does the valuation gap, (implied equity value − market value) / market value, predict
12-month forward returns in a universe of 78 US large caps, using only data that was
public at the time?

## Universe and data

- 78 companies in 8 sectors (`src/edgar_engine/universe.py`); no banks, insurers or utilities.
- Fundamentals: SEC XBRL 10-K (annual) and 10-K + 10-Q (TTM) figures, as first reported.
- Prices: Yahoo Finance via yfinance. Split- and dividend-adjusted closes for returns;
  traded prices x split-consistent share counts for market values.
- Known bias: the universe is today's large caps, so it contains only survivors.

## Point-in-time rule

At rebalance date R, a company's signal uses only rows with `available_date` < R (the
filing date of the last filing that completes the row), and share counts from filings
filed before R. The price used for the gap is the close on the last trading day on or
before R, and the forward return starts from that same close.

## Signal 1 – PRIMARY: DCF-implied valuation gap, annual rebalance

- Rebalance: 1 July each year, 2010–2025 (16 cohorts; the last return window ends 1 July 2026).
- Inputs: the latest fiscal year whose 10-K was public before R, provided its year end is
  no more than 18 months before R.
- Base FCF = mean FCF of that fiscal year and the two before it (all three required; the
  base must be > 0, otherwise the company is excluded from that cohort).
- Growth path: year-1 growth g1 = 3-year revenue CAGR clipped to [−5%, +15%] (required);
  it fades linearly to terminal growth: g_t = g1 + (gT − g1)(t − 1)/4 for t = 1..5.
- WACC = 8% for every company; terminal growth gT = 2.5%; 5-year projection;
  end-of-year discounting (the Gate 2 DCF).
- Implied equity = EV − (total debt − cash) − non-controlling interest, from the same
  10-K. Total debt required.
- Gap = implied equity / market value − 1.

## Signal 2 – SECONDARY: comps-implied gap (EV/EBITDA vs sector peers), annual

- Same dates and point-in-time rule. EBITDA from the latest public 10-K (must be > 0).
- Each company's EV at R = market value + total debt − cash + NCI.
- Implied EV = leave-one-out sector median EV/EBITDA (peers with positive EBITDA and a
  valid EV) x the company's EBITDA; implied equity = implied EV − net debt − NCI.
- Gap = implied equity / market value − 1.

## Robustness 1 – quarterly rebalance on TTM figures (Signal 1 method)

- Rebalance: 1 Jan / 1 Apr / 1 Jul / 1 Oct, from 1 Jul 2010 to 1 Oct 2025 (62 dates).
- Inputs: the latest TTM row public before R, whose period end is no more than 9 months
  before R. Base FCF = mean of the TTM FCF at that row and at the TTM rows ending one
  and two years earlier. g1 from the TTM row's 3-year revenue CAGR. Balance sheet from
  the TTM row's quarter.
- 12-month returns overlap across quarterly cohorts, so t-statistics use Newey-West
  standard errors with 3 lags.

## Robustness 2 – out-of-sample split

Nothing is fitted, so the split tests stability rather than overfitting: the primary
test is reported separately for cohorts 2010–2017 and 2018–2025. The quarterly test is
split at 1 Jan 2018.

## Portfolios and statistics

- Each cohort needs at least 25 companies with a valid gap, otherwise it is skipped.
- Quintiles by gap within each cohort (Q5 = highest gap = most undervalued).
- Benchmark: equal-weight mean 12-month return of all universe companies with prices at
  both ends of the window (whether or not they have a signal).
- Reported: mean 12-month excess return per quintile; top-minus-bottom spread
  (Q5 − Q1) per cohort, its mean and t-statistic; hit rate = share of cohorts with a
  positive spread; also share of Q5 stocks beating the benchmark, and mean Spearman
  rank correlation between gap and forward return.
- Decision rule stated in advance: the signal "works" only if the primary spread is
  positive with t ≥ 2 and holds in both halves of the sample. Anything else is reported
  as a failure.
