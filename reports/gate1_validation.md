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
| PASS | 217 | 64.4% |
| PASS_DERIVED | 120 | 35.6% |
| FAIL | 0 | 0.0% |
| NOT_TESTABLE | 0 | 0.0% |
| **Total** | **337** | |

## By company

| Ticker | Sector | Years | First FY | Last FY | PASS | PASS_DERIVED | FAIL | NOT_TESTABLE |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| AAPL | Information Technology | 18 | 2009 | 2026 | 18 | 0 | 0 | 0 |
| MSFT | Information Technology | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| NVDA | Information Technology | 17 | 2010 | 2026 | 12 | 5 | 0 | 0 |
| ORCL | Information Technology | 17 | 2010 | 2026 | 0 | 17 | 0 | 0 |
| CSCO | Information Technology | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| JNJ | Health Care | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| PFE | Health Care | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| MRK | Health Care | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| ABBV | Health Care | 13 | 2013 | 2025 | 0 | 13 | 0 | 0 |
| LLY | Health Care | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| PG | Consumer Staples | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| KO | Consumer Staples | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| PEP | Consumer Staples | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| WMT | Consumer Staples | 17 | 2010 | 2026 | 0 | 17 | 0 | 0 |
| COST | Consumer Staples | 17 | 2010 | 2026 | 17 | 0 | 0 | 0 |
| CAT | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| HON | Industrials | 17 | 2009 | 2025 | 0 | 17 | 0 | 0 |
| UNP | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| LMT | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |
| DE | Industrials | 17 | 2009 | 2025 | 17 | 0 | 0 | 0 |

## Failures and untestable years

None.

## Line-item coverage (share of fiscal years with a value)

| Ticker | revenue | net_income | total_assets | total_liabilities | stockholders_equity | cfo | capex |
|---|---:|---:|---:|---:|---:|---:|---:|
| AAPL | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| MSFT | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| NVDA | 100% | 100% | 100% | 71% | 100% | 100% | 47% |
| ORCL | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| CSCO | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| JNJ | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| PFE | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| MRK | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| ABBV | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| LLY | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| PG | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| KO | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| PEP | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| WMT | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| COST | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| CAT | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| HON | 100% | 100% | 100% | 0% | 100% | 100% | 100% |
| UNP | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| LMT | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| DE | 100% | 100% | 100% | 100% | 100% | 100% | 100% |

## Fiscal-year labels

Fiscal year is derived from the year-end date. Years where the SEC's `fy` field disagrees:

| Ticker | Period end | Label used | SEC `fy` |
|---|---|---:|---:|
| HON | 2021-12-31 | 2021 | 2020 |
| NVDA | 2011-01-30 | 2011 | 2010 |
| NVDA | 2012-01-29 | 2012 | 2011 |
| NVDA | 2013-01-27 | 2013 | 2012 |
| NVDA | 2014-01-26 | 2014 | 2013 |
| WMT | 2010-01-31 | 2010 | 2009 |
| WMT | 2011-01-31 | 2011 | 2010 |
| WMT | 2012-01-31 | 2012 | 2011 |
| WMT | 2013-01-31 | 2013 | 2012 |
| WMT | 2014-01-31 | 2014 | 2013 |

## Tag fallbacks in use

Line items where more than one XBRL tag supplied values.

| Line item | Tag | Company-years |
|---|---|---:|
| capex | `PaymentsToAcquirePropertyPlantAndEquipment` | 245 |
| capex | `PaymentsToAcquireProductiveAssets` | 66 |
| capex | `PaymentsToAcquireOtherPropertyPlantAndEquipment` | 17 |
| cash | `CashAndCashEquivalentsAtCarryingValue` | 319 |
| cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` | 13 |
| cfo | `NetCashProvidedByUsedInOperatingActivities` | 286 |
| cfo | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` | 51 |
| cost_of_revenue | `CostOfGoodsAndServicesSold` | 161 |
| cost_of_revenue | `CostOfGoodsSold` | 81 |
| cost_of_revenue | `CostOfRevenue` | 55 |
| depreciation_amortization | `DepreciationDepletionAndAmortization` | 216 |
| depreciation_amortization | `derived: Depreciation + AmortizationOfIntangibleAssets` | 56 |
| depreciation_amortization | `DepreciationAndAmortization` | 38 |
| depreciation_amortization | `Depreciation` | 17 |
| depreciation_amortization | `DepreciationAmortizationAndAccretionNet` | 8 |
| dividends_paid | `PaymentsOfDividends` | 168 |
| dividends_paid | `PaymentsOfDividendsCommonStock` | 129 |
| interest_expense | `InterestExpense` | 261 |
| interest_expense | `InterestExpenseNonoperating` | 20 |
| interest_expense | `InterestAndDebtExpense` | 17 |
| interest_expense | `InterestExpenseDebt` | 17 |
| long_term_debt | `LongTermDebtNoncurrent` | 251 |
| long_term_debt | `LongTermDebtAndCapitalLeaseObligations` | 49 |
| long_term_debt | `LongTermNotesPayable` | 17 |
| ltd_current | `LongTermDebtCurrent` | 179 |
| ltd_current | `LongTermDebtAndCapitalLeaseObligationsCurrent` | 49 |
| net_income | `NetIncomeLoss` | 314 |
| net_income | `derived: ProfitLoss - NetIncomeLossAttributableToNoncontrollingInterest` | 18 |
| net_income | `NetIncomeLossAvailableToCommonStockholdersBasic` | 3 |
| net_income | `ProfitLoss` | 2 |
| pretax_income | `IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest` | 208 |
| pretax_income | `IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments` | 107 |
| revenue | `Revenues` | 189 |
| revenue | `SalesRevenueNet` | 62 |
| revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` | 57 |
| revenue | `SalesRevenueGoodsNet` | 29 |
| short_term_borrowings | `CommercialPaper` | 117 |
| short_term_borrowings | `ShortTermBorrowings` | 101 |
| stock_based_comp | `ShareBasedCompensation` | 294 |
| stock_based_comp | `AllocatedShareBasedCompensationExpense` | 42 |
| stockholders_equity | `StockholdersEquity` | 285 |
| stockholders_equity | `derived: total_equity - noncontrolling_interest` | 36 |
| stockholders_equity | `derived: total_equity (no NCI tagged, assumed 0)` | 16 |
| temporary_equity | `RedeemableNoncontrollingInterestEquityCarryingAmount` | 10 |
| temporary_equity | `TemporaryEquityCarryingAmountIncludingPortionAttributableToNoncontrollingInterests` | 8 |
| temporary_equity | `TemporaryEquityRedemptionValue` | 5 |
| temporary_equity | `TemporaryEquityValueExcludingAdditionalPaidInCapital` | 4 |
