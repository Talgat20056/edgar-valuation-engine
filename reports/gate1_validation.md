# Gate 1 – Balance-sheet validation

Check: Assets = Liabilities + Equity, tolerance 0.5% of total assets.
Equity includes non-controlling interests and redeemable (temporary) equity.
Values are as first reported in each fiscal year's original 10-K.

- **PASS**: total liabilities is tagged and the identity holds.
- **PASS_DERIVED**: total liabilities is not tagged, so only Assets = "Total liabilities and equity" can be checked (weaker test).
- **FAIL**: identity misses by more than the tolerance.
- **NOT_TESTABLE**: a required total is missing.

## Overall

| Status | Company-years | Share |
|---|---:|---:|
| PASS | 761 | 58.7% |
| PASS_DERIVED | 532 | 41.0% |
| FAIL | 4 | 0.3% |
| NOT_TESTABLE | 0 | 0.0% |
| **Total** | **1297** | |

## By company

| Ticker | Sector | Years | First FY | Last FY | PASS | PASS_DERIVED | FAIL | NOT_TESTABLE |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| AAPL | Information Technology | 18 | 2009 | 2026 | 18 | 0 | 0 | 0 |
| MSFT | Information Technology | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| NVDA | Information Technology | 17 | 2010 | 2026 | 12 | 5 | 0 | 0 |
| ORCL | Information Technology | 17 | 2010 | 2026 | 0 | 17 | 0 | 0 |
| CSCO | Information Technology | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| ADBE | Information Technology | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| CRM | Information Technology | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| INTC | Information Technology | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| TXN | Information Technology | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| QCOM | Information Technology | 18 | 2009 | 2026 | 18 | 0 | 0 | 0 |
| IBM | Information Technology | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| AMD | Information Technology | 16 | 2010 | 2025 | 0 | 16 | 0 | 0 |
| JNJ | Health Care | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| PFE | Health Care | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| MRK | Health Care | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| ABBV | Health Care | 13 | 2013 | 2025 | 0 | 13 | 0 | 0 |
| LLY | Health Care | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| AMGN | Health Care | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| BMY | Health Care | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| GILD | Health Care | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| TMO | Health Care | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| ABT | Health Care | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| MDT | Health Care | 12 | 2015 | 2026 | 12 | 0 | 0 | 0 |
| DHR | Health Care | 17 | 2009 | 2025 | 2 | 15 | 0 | 0 |
| PG | Consumer Staples | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| KO | Consumer Staples | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| PEP | Consumer Staples | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| WMT | Consumer Staples | 17 | 2010 | 2026 | 0 | 17 | 0 | 0 |
| COST | Consumer Staples | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| MO | Consumer Staples | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| PM | Consumer Staples | 17 | 2009 | 2025 | 16 | 0 | 1 | 0 |
| CL | Consumer Staples | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| KMB | Consumer Staples | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| GIS | Consumer Staples | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| MDLZ | Consumer Staples | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| HSY | Consumer Staples | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| CAT | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| HON | Industrials | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| UNP | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| LMT | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| DE | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| MMM | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| UPS | Industrials | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| GD | Industrials | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| NOC | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| EMR | Industrials | 18 | 2009 | 2026 | 0 | 18 | 0 | 0 |
| ITW | Industrials | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| CSX | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| AMZN | Consumer Discretionary | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| HD | Consumer Discretionary | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| MCD | Consumer Discretionary | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| NKE | Consumer Discretionary | 17 | 2010 | 2026 | 0 | 17 | 0 | 0 |
| LOW | Consumer Discretionary | 16 | 2011 | 2026 | 16 | 0 | 0 | 0 |
| SBUX | Consumer Discretionary | 18 | 2009 | 2026 | 18 | 0 | 0 | 0 |
| TGT | Consumer Discretionary | 17 | 2010 | 2026 | 0 | 17 | 0 | 0 |
| TJX | Consumer Discretionary | 17 | 2010 | 2026 | 0 | 17 | 0 | 0 |
| BKNG | Consumer Discretionary | 16 | 2010 | 2025 | 13 | 0 | 3 | 0 |
| ORLY | Consumer Discretionary | 16 | 2010 | 2025 | 0 | 16 | 0 | 0 |
| GOOGL | Communication Services | 11 | 2015 | 2025 | 11 | 0 | 0 | 0 |
| META | Communication Services | 14 | 2012 | 2025 | 14 | 0 | 0 | 0 |
| VZ | Communication Services | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| T | Communication Services | 17 | 2009 | 2025 | 3 | 14 | 0 | 0 |
| CMCSA | Communication Services | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| DIS | Communication Services | 8 | 2019 | 2026 | 0 | 8 | 0 | 0 |
| NFLX | Communication Services | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| XOM | Energy | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| CVX | Energy | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| COP | Energy | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| EOG | Energy | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| SLB | Energy | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| PSX | Energy | 14 | 2012 | 2025 | 14 | 0 | 0 | 0 |
| VLO | Energy | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| APD | Materials | 18 | 2009 | 2026 | 18 | 0 | 0 | 0 |
| SHW | Materials | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| ECL | Materials | 17 | 2009 | 2025 | 15 | 2 | 0 | 0 |
| NEM | Materials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| FCX | Materials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| NUE | Materials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |

## Failures and untestable years

| Ticker | FY | Period end | Status | Assets ($bn) | Liabilities ($bn) | Equity ($bn) | Gap ($bn) | Gap % | Reason |
|---|---:|---|---|---:|---:|---:|---:|---:|---|
| BKNG | 2010 | 2010-12-31 | FAIL | 2.91 | 1.05 | 1.81 | 0.05 | 1.58% | assets exceed liabilities + equity by 1.58% |
| BKNG | 2011 | 2011-12-31 | FAIL | 3.97 | 1.19 | 2.57 | 0.20 | 5.15% | assets exceed liabilities + equity by 5.15% |
| BKNG | 2012 | 2012-12-31 | FAIL | 6.57 | 2.46 | 3.90 | 0.21 | 3.27% | assets exceed liabilities + equity by 3.27% |
| PM | 2012 | 2012-12-31 | FAIL | 37.67 | 39.52 | -3.15 | 1.30 | 3.45% | assets exceed liabilities + equity by 3.45% |

## Line-item coverage (share of fiscal years with a value)

| Ticker | revenue | net_income | total_assets | total_liabilities | stockholders_equity | cfo | capex |
|---|---:|---:|---:|---:|---:|---:|---:|
| AAPL | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| MSFT | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| NVDA | 100% | 100% | 100% | 71% | 100% | 100% | 47% |
| ORCL | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| CSCO | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| ADBE | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| CRM | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| INTC | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| TXN | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| QCOM | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| IBM | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| AMD | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| JNJ | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| PFE | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| MRK | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| ABBV | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| LLY | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| AMGN | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| BMY | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| GILD | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| TMO | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| ABT | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| MDT | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| DHR | 100% | 100% | 100% | 12% | 100% | 100% | 100% |
| PG | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| KO | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| PEP | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| WMT | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| COST | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| MO | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| PM | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| CL | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| KMB | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| GIS | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| MDLZ | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| HSY | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| CAT | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| HON | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| UNP | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| LMT | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| DE | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| MMM | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| UPS | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| GD | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| NOC | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| EMR | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| ITW | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| CSX | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| AMZN | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| HD | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| MCD | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| NKE | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| LOW | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| SBUX | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| TGT | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| TJX | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| BKNG | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| ORLY | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| GOOGL | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| META | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| VZ | 100% | 100% | 100% | 0% | 100% | 100% | 59% |
| T | 100% | 100% | 100% | 18% | 100% | 100% | 100% |
| CMCSA | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| DIS | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| NFLX | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| XOM | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| CVX | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| COP | 100% | 100% | 100% | 100% | 100% | 100% | 65% |
| EOG | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| SLB | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| PSX | 100% | 100% | 100% | 100% | 100% | 100% | 0% |
| VLO | 59% | 100% | 100% | 0% | 100% | 100% | 94% |
| APD | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| SHW | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| ECL | 100% | 100% | 100% | 88% | 100% | 100% | 100% |
| NEM | 82% | 100% | 100% | 100% | 100% | 100% | 100% |
| FCX | 88% | 100% | 100% | 100% | 100% | 100% | 88% |
| NUE | 100% | 100% | 100% | 100% | 100% | 100% | 100% |

## Fiscal-year labels

Fiscal year is derived from the year-end date. Years where the SEC's `fy` field disagrees:

| Ticker | Period end | Label used | SEC `fy` |
|---|---|---:|---:|
| CRM | 2010-01-31 | 2010 | 2009 |
| CRM | 2011-01-31 | 2011 | 2010 |
| CRM | 2012-01-31 | 2012 | 2011 |
| CRM | 2013-01-31 | 2013 | 2012 |
| CRM | 2014-01-31 | 2014 | 2013 |
| CRM | 2021-01-31 | 2021 | 2020 |
| CRM | 2026-01-31 | 2026 | 2025 |
| FCX | 2024-12-31 | 2024 | 2023 |
| HD | 2010-01-31 | 2010 | 2009 |
| HD | 2011-01-30 | 2011 | 2010 |
| HD | 2012-01-29 | 2012 | 2011 |
| HD | 2013-02-03 | 2013 | 2012 |
| HD | 2014-02-02 | 2014 | 2013 |
| HD | 2015-02-01 | 2015 | 2014 |
| HD | 2016-01-31 | 2016 | 2015 |
| HD | 2017-01-29 | 2017 | 2016 |
| HD | 2018-01-28 | 2018 | 2017 |
| HD | 2019-02-03 | 2019 | 2018 |
| HD | 2020-02-02 | 2020 | 2019 |
| HD | 2021-01-31 | 2021 | 2020 |
| HD | 2022-01-30 | 2022 | 2021 |
| HD | 2023-01-29 | 2023 | 2022 |
| HD | 2024-01-28 | 2024 | 2023 |
| HD | 2025-02-02 | 2025 | 2024 |
| HD | 2026-02-01 | 2026 | 2025 |
| HON | 2021-12-31 | 2021 | 2020 |
| LOW | 2011-01-28 | 2011 | 2010 |
| LOW | 2012-02-03 | 2012 | 2011 |
| LOW | 2013-02-01 | 2013 | 2012 |
| LOW | 2014-01-31 | 2014 | 2013 |
| LOW | 2015-01-30 | 2015 | 2014 |
| LOW | 2016-01-29 | 2016 | 2015 |
| LOW | 2017-02-03 | 2017 | 2016 |
| LOW | 2018-02-02 | 2018 | 2017 |
| LOW | 2019-02-01 | 2019 | 2018 |
| LOW | 2020-01-31 | 2020 | 2019 |
| LOW | 2021-01-29 | 2021 | 2020 |
| LOW | 2022-01-28 | 2022 | 2021 |
| LOW | 2023-02-03 | 2023 | 2022 |
| LOW | 2024-02-02 | 2024 | 2023 |
| LOW | 2025-01-31 | 2025 | 2024 |
| LOW | 2026-01-30 | 2026 | 2025 |
| NVDA | 2011-01-30 | 2011 | 2010 |
| NVDA | 2012-01-29 | 2012 | 2011 |
| NVDA | 2013-01-27 | 2013 | 2012 |
| NVDA | 2014-01-26 | 2014 | 2013 |
| TGT | 2010-01-30 | 2010 | 2009 |
| TGT | 2011-01-29 | 2011 | 2010 |
| TGT | 2012-01-28 | 2012 | 2011 |
| TGT | 2013-02-02 | 2013 | 2012 |
| TGT | 2014-02-01 | 2014 | 2013 |
| TGT | 2015-01-31 | 2015 | 2014 |
| TGT | 2016-01-30 | 2016 | 2015 |
| TGT | 2017-01-28 | 2017 | 2016 |
| TGT | 2018-02-03 | 2018 | 2017 |
| TGT | 2019-02-02 | 2019 | 2018 |
| TGT | 2020-02-01 | 2020 | 2019 |
| TGT | 2021-01-30 | 2021 | 2020 |
| TGT | 2022-01-29 | 2022 | 2021 |
| TGT | 2023-01-28 | 2023 | 2022 |
| TGT | 2024-02-03 | 2024 | 2023 |
| TGT | 2025-02-01 | 2025 | 2024 |
| TGT | 2026-01-31 | 2026 | 2025 |
| TJX | 2010-01-30 | 2010 | 2009 |
| TJX | 2011-01-29 | 2011 | 2010 |
| TJX | 2012-01-28 | 2012 | 2011 |
| TJX | 2013-02-02 | 2013 | 2012 |
| TJX | 2014-02-01 | 2014 | 2013 |
| TJX | 2015-01-31 | 2015 | 2014 |
| TJX | 2016-01-30 | 2016 | 2015 |
| TJX | 2017-01-28 | 2017 | 2016 |
| TJX | 2018-02-03 | 2018 | 2017 |
| TJX | 2019-02-02 | 2019 | 2018 |
| TJX | 2020-02-01 | 2020 | 2019 |
| TJX | 2021-01-30 | 2021 | 2020 |
| WMT | 2010-01-31 | 2010 | 2009 |
| WMT | 2011-01-31 | 2011 | 2010 |
| WMT | 2012-01-31 | 2012 | 2011 |
| WMT | 2013-01-31 | 2013 | 2012 |
| WMT | 2014-01-31 | 2014 | 2013 |

## Tag fallbacks in use

Line items where more than one XBRL tag supplied values.

| Line item | Tag | Company-years |
|---|---|---:|
| capex | `PaymentsToAcquirePropertyPlantAndEquipment` | 971 |
| capex | `PaymentsToAcquireProductiveAssets` | 253 |
| capex | `PaymentsToAcquireOtherPropertyPlantAndEquipment` | 34 |
| cash | `CashAndCashEquivalentsAtCarryingValue` | 1188 |
| cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` | 82 |
| cfo | `NetCashProvidedByUsedInOperatingActivities` | 1142 |
| cfo | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` | 155 |
| cost_of_revenue | `CostOfGoodsAndServicesSold` | 533 |
| cost_of_revenue | `CostOfRevenue` | 261 |
| cost_of_revenue | `CostOfGoodsSold` | 237 |
| depreciation_amortization | `DepreciationDepletionAndAmortization` | 778 |
| depreciation_amortization | `DepreciationAndAmortization` | 219 |
| depreciation_amortization | `derived: Depreciation + AmortizationOfIntangibleAssets` | 207 |
| depreciation_amortization | `Depreciation` | 69 |
| depreciation_amortization | `DepreciationAmortizationAndAccretionNet` | 11 |
| dividends_paid | `PaymentsOfDividendsCommonStock` | 611 |
| dividends_paid | `PaymentsOfDividends` | 469 |
| interest_expense | `InterestExpense` | 911 |
| interest_expense | `InterestExpenseDebt` | 132 |
| interest_expense | `InterestExpenseNonoperating` | 77 |
| interest_expense | `InterestAndDebtExpense` | 70 |
| long_term_debt | `LongTermDebtNoncurrent` | 831 |
| long_term_debt | `LongTermDebtAndCapitalLeaseObligations` | 378 |
| long_term_debt | `LongTermNotesPayable` | 22 |
| ltd_current | `LongTermDebtCurrent` | 678 |
| ltd_current | `LongTermDebtAndCapitalLeaseObligationsCurrent` | 234 |
| net_income | `NetIncomeLoss` | 1162 |
| net_income | `derived: ProfitLoss - NetIncomeLossAttributableToNoncontrollingInterest` | 60 |
| net_income | `ProfitLoss` | 43 |
| net_income | `NetIncomeLossAvailableToCommonStockholdersBasic` | 32 |
| pretax_income | `IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest` | 755 |
| pretax_income | `IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments` | 484 |
| revenue | `Revenues` | 605 |
| revenue | `SalesRevenueNet` | 307 |
| revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` | 305 |
| revenue | `SalesRevenueGoodsNet` | 45 |
| revenue | `RevenueFromContractWithCustomerIncludingAssessedTax` | 23 |
| short_term_borrowings | `ShortTermBorrowings` | 376 |
| short_term_borrowings | `CommercialPaper` | 277 |
| stock_based_comp | `ShareBasedCompensation` | 1069 |
| stock_based_comp | `AllocatedShareBasedCompensationExpense` | 152 |
| stockholders_equity | `StockholdersEquity` | 1156 |
| stockholders_equity | `derived: total_equity - noncontrolling_interest` | 104 |
| stockholders_equity | `derived: total_equity (no NCI tagged, assumed 0)` | 37 |
| temporary_equity | `RedeemableNoncontrollingInterestEquityCarryingAmount` | 61 |
| temporary_equity | `TemporaryEquityCarryingAmountAttributableToParent` | 31 |
| temporary_equity | `TemporaryEquityCarryingAmountIncludingPortionAttributableToNoncontrollingInterests` | 19 |
| temporary_equity | `RedeemableNoncontrollingInterestEquityOtherFairValue` | 12 |
| temporary_equity | `TemporaryEquityRedemptionValue` | 10 |
| temporary_equity | `TemporaryEquityCarryingAmount` | 7 |
| temporary_equity | `TemporaryEquityValueExcludingAdditionalPaidInCapital` | 7 |
