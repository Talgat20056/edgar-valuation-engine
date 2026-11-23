# Gate 3 – Does the valuation gap predict 12-month returns?

Design fixed in advance: [gate3_preregistration.md](gate3_preregistration.md). Every run: [gate3_variants_log.md](gate3_variants_log.md).

## Answer

**The signal fails the pre-registered test** (needs a positive top-minus-bottom spread with t ≥ 2 that holds in both halves): mean spread -3.3%, t = -1.63; 2013–2017 -2.5%, 2018–2025 -3.9%.

Primary test (DCF-implied gap, rebalanced each 1 July; cohorts with results 2013–2025, out of dates scheduled 2010–2025; each held 12 months):

- Top-minus-bottom quintile spread: **-3.3% a year** (12-month excess return of the most undervalued fifth minus the most overvalued fifth)
- t-statistic: **-1.63** over 13 annual cohorts
- Hit rate: **38%** of years had a positive spread

## All pre-registered tests

Year ranges are portfolio-formation years of the cohorts that have a result.

| Test | Cohorts | Avg companies | Q5 − Q1 spread | t | Hit rate | Rank IC | Q5 stocks beating benchmark |
|---|---:|---:|---:|---:|---:|---:|---:|
| primary_dcf_annual, 2013–2025 | 13 | 64 | -3.3% | -1.63 | 38% | 0.01 (t 0.31) | 44% |
| primary_dcf_annual, 2013–2017 | 5 | 58 | -2.5% | -1.08 | 40% | 0.04 (t 1.37) | 47% |
| primary_dcf_annual, 2018–2025 | 8 | 67 | -3.9% | -1.24 | 38% | -0.01 (t -0.14) | 43% |
| secondary_comps_annual, 2010–2025 | 16 | 64 | -12.0% | -2.55 | 31% | -0.08 (t -1.86) | 41% |
| secondary_comps_annual, 2010–2017 | 8 | 60 | -13.9% | -2.25 | 25% | -0.09 (t -1.48) | 44% |
| secondary_comps_annual, 2018–2025 | 8 | 69 | -10.1% | -1.35 | 38% | -0.07 (t -1.07) | 38% |
| robust_dcf_quarterly_ttm, 2013–2025 | 50 | 53 | -4.3% | -2.28 | 32% | -0.01 (t -0.44) | 41% |
| robust_dcf_quarterly_ttm, 2013–2017 | 19 | 48 | -5.2% | -1.53 | 32% | -0.01 (t -0.19) | 38% |
| robust_dcf_quarterly_ttm, 2018–2025 | 31 | 55 | -3.8% | -1.69 | 32% | -0.01 (t -0.43) | 43% |
| exploratory_dcf_annual_sector_neutral (exploratory, not pre-registered), 2013–2025 | 13 | 64 | -3.7% | -1.54 | 23% | -0.04 (t -1.07) | 47% |
| exploratory_dcf_annual_sector_neutral (exploratory, not pre-registered), 2013–2017 | 5 | 58 | -2.8% | -1.45 | 20% | -0.04 (t -1.32) | 53% |
| exploratory_dcf_annual_sector_neutral (exploratory, not pre-registered), 2018–2025 | 8 | 67 | -4.4% | -1.12 | 25% | -0.04 (t -0.68) | 43% |

t-statistics: plain for annual tests; Newey-West (3 lags) for the quarterly test, whose 12-month returns overlap.

## Mean 12-month excess return by quintile

Excess over the equal-weight universe. Q1 = most overvalued, Q5 = most undervalued.

| Test | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---:|---:|---:|---:|---:|
| primary_dcf_annual | +3.4% | -6.8% | -1.5% | -2.0% | +0.1% |
| secondary_comps_annual | +10.3% | -5.5% | -0.3% | -2.4% | -1.7% |
| robust_dcf_quarterly_ttm | +1.9% | -5.5% | +0.0% | -0.2% | -2.4% |
| exploratory_dcf_annual_sector_neutral | +3.4% | -2.7% | -4.4% | -2.9% | -0.3% |

## Primary test by cohort

| Rebalance | Companies | Universe return | Q1 | Q2 | Q3 | Q4 | Q5 | Q5 − Q1 | Rank IC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2010-07-01 | 0 | +38.8% | skipped: only 0 valid companies (< 25) |||||||
| 2011-07-01 | 0 | +9.2% | skipped: only 0 valid companies (< 25) |||||||
| 2012-07-01 | 0 | +25.3% | skipped: only 0 valid companies (< 25) |||||||
| 2013-07-01 | 50 | +29.4% | +7.5% | -6.4% | -6.9% | -10.9% | +10.4% | +2.9% | 0.08 |
| 2014-07-01 | 60 | +10.1% | +7.2% | -4.9% | +4.8% | +4.4% | -0.5% | -7.7% | -0.04 |
| 2015-07-01 | 61 | +13.4% | -2.4% | +4.9% | -4.8% | +2.9% | -4.1% | -1.7% | -0.00 |
| 2016-07-01 | 60 | +19.3% | +4.4% | -13.6% | +3.0% | -5.5% | -3.4% | -7.9% | 0.04 |
| 2017-07-01 | 61 | +18.7% | -0.4% | -9.0% | -13.0% | -3.7% | +1.6% | +2.0% | 0.14 |
| 2018-07-01 | 61 | +15.9% | +1.1% | +9.3% | +0.1% | -2.0% | +0.4% | -0.7% | -0.10 |
| 2019-07-01 | 64 | +8.7% | +0.5% | -3.8% | +0.4% | -5.5% | +1.7% | +1.3% | -0.07 |
| 2020-07-01 | 67 | +41.9% | +10.3% | -14.1% | -7.4% | -1.6% | +0.8% | -9.4% | 0.06 |
| 2021-07-01 | 67 | -2.4% | -0.8% | -9.6% | +8.1% | +2.2% | +10.0% | +10.8% | 0.24 |
| 2022-07-01 | 70 | +19.5% | +4.7% | -4.8% | +0.7% | -3.6% | -11.3% | -16.0% | -0.28 |
| 2023-07-01 | 69 | +16.5% | -3.3% | -2.8% | -4.3% | +2.4% | -10.3% | -7.0% | -0.03 |
| 2024-07-01 | 68 | +12.4% | +13.2% | -15.5% | +8.8% | +0.9% | +1.3% | -11.9% | -0.08 |
| 2025-07-01 | 69 | +23.6% | +2.4% | -18.2% | -9.6% | -5.4% | +4.5% | +2.1% | 0.20 |

## Primary test: why companies were left out (company-cohorts)

| Reason | Count |
|---|---:|
| included | 827 |
| fewer than 3 years of FCF | 190 |
| no 3-year revenue CAGR | 83 |
| debt or cash missing | 68 |
| base FCF <= 0 | 29 |
| no market value | 9 |

## Caveats

- **Survivorship bias.** The universe is today's large caps. Companies that shrank, were acquired or failed after 2010 are missing, and every company in the sample survived to 2026. This inflates returns for all quintiles; its effect on the spread is not known in sign.
- **Small sample.** 13 annual cohorts with results (out of 16 dates; the early ones lack 3 years of XBRL history) of about 64 companies; quintiles hold roughly 10–15 names, so single stocks move quintile averages.
- **One discount rate for all.** WACC is 8% for every company; no beta or credit spread. The DCF gap is therefore close to a growth-adjusted free-cash-flow yield.
- **No costs.** Equal-weight, no transaction costs, taxes or shorting costs.
- **Prices** come from Yahoo Finance (split- and dividend-adjusted closes for returns).

Independent analysis using public data. Not affiliated with or endorsed by the companies named. Not investment advice.
