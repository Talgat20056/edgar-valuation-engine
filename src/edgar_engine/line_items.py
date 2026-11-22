"""Standard line items and the us-gaap XBRL tags that can supply each one.

Tags are listed in priority order. When one filing reports several of them for the
same period, the earliest-listed tag wins (see normalize.select_first_reported).
Only consolidated (non-dimensional) facts exist in the companyfacts API, so a tag
value here is always the company-wide total.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LineItem:
    name: str
    statement: str  # "income" | "balance" | "cashflow"
    period: str  # "duration" (flow over the fiscal year) | "instant" (balance at year end)
    tags: tuple[str, ...]
    unit: str = "USD"
    # When one filing reports several of the tags for the same period, take the largest
    # value instead of the first-listed tag (see revenue).
    prefer_largest: bool = False


LINE_ITEMS: tuple[LineItem, ...] = (
    # ---------------- Income statement ----------------
    # Revenues is the broadest total. ASC 606 (2018+) moved most filers to
    # RevenueFromContractWithCustomer*, which can exclude non-contract revenue
    # (e.g. leases), so it ranks second. SalesRevenue* are pre-2018 tags.
    # Filers sometimes tag a partial amount with a broader tag (PG's FY2014 10-K tags
    # Revenues = $29.4bn next to SalesRevenueNet = $83.1bn). A component is never
    # larger than total revenue, so within one filing the largest candidate wins.
    LineItem("revenue", "income", "duration", (
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "SalesRevenueNet",
        "SalesRevenueGoodsNet",
    ), prefer_largest=True),
    LineItem("cost_of_revenue", "income", "duration", (
        "CostOfRevenue",
        "CostOfGoodsAndServicesSold",
        "CostOfGoodsSold",
    )),
    LineItem("gross_profit", "income", "duration", ("GrossProfit",)),
    LineItem("operating_income", "income", "duration", ("OperatingIncomeLoss",)),
    # InterestExpenseNonoperating replaced InterestExpense in the 2024 taxonomy.
    LineItem("interest_expense", "income", "duration", (
        "InterestExpense",
        "InterestExpenseNonoperating",
        "InterestExpenseDebt",
        "InterestAndDebtExpense",
    )),
    LineItem("pretax_income", "income", "duration", (
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
    )),
    # Some filers (e.g. in some years) tag pretax income only split by geography;
    # metrics.pretax_income adds the two when the total is missing.
    LineItem("pretax_domestic", "income", "duration",
             ("IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic",)),
    LineItem("pretax_foreign", "income", "duration",
             ("IncomeLossFromContinuingOperationsBeforeIncomeTaxesForeign",)),
    LineItem("income_tax", "income", "duration", ("IncomeTaxExpenseBenefit",)),
    # NetIncomeLoss is attributable to the parent. ProfitLoss includes non-controlling
    # interests and is only a fallback; when it is used, the NCI share is subtracted if
    # tagged (normalize.adjust_profit_loss_for_nci). Last resort: income available to
    # common holders (after preferred dividends and participating-security allocations).
    LineItem("net_income", "income", "duration", (
        "NetIncomeLoss",
        "ProfitLoss",
        "NetIncomeLossAvailableToCommonStockholdersBasic",
    )),
    LineItem("net_income_nci", "income", "duration",
             ("NetIncomeLossAttributableToNoncontrollingInterest",)),
    LineItem("eps_diluted", "income", "duration", ("EarningsPerShareDiluted",), unit="USD/shares"),
    LineItem("shares_diluted", "income", "duration",
             ("WeightedAverageNumberOfDilutedSharesOutstanding",), unit="shares"),

    # ---------------- Balance sheet ----------------
    # Fallback includes restricted cash, which slightly overstates cash.
    LineItem("cash", "balance", "instant", (
        "CashAndCashEquivalentsAtCarryingValue",
        "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
    )),
    LineItem("current_assets", "balance", "instant", ("AssetsCurrent",)),
    LineItem("total_assets", "balance", "instant", ("Assets",)),
    LineItem("current_liabilities", "balance", "instant", ("LiabilitiesCurrent",)),
    # Many filers never tag a total-liabilities line; validation handles that case.
    LineItem("total_liabilities", "balance", "instant", ("Liabilities",)),
    # Debt pieces. metrics.total_debt combines them; see the rules there.
    LineItem("long_term_debt", "balance", "instant", (
        "LongTermDebtNoncurrent",
        "LongTermDebtAndCapitalLeaseObligations",
        "LongTermNotesPayable",
    )),
    # Total current debt (short-term borrowings + current portion of long-term debt).
    LineItem("debt_current", "balance", "instant", ("DebtCurrent",)),
    LineItem("short_term_borrowings", "balance", "instant",
             ("ShortTermBorrowings", "CommercialPaper")),
    LineItem("ltd_current", "balance", "instant", (
        "LongTermDebtCurrent",
        "LongTermDebtAndCapitalLeaseObligationsCurrent",
    )),
    # From the debt maturity note; a proxy for the current portion when a filer tags
    # that line with a company-specific tag.
    LineItem("ltd_due_next_12m", "balance", "instant",
             ("LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths",)),
    # Redeemable ("mezzanine") equity sits between liabilities and equity.
    # The last two are fallbacks seen in practice: redeemable NCI tagged at its
    # redemption value, and the conversion obligation of convertible notes
    # presented as temporary equity.
    LineItem("temporary_equity", "balance", "instant", (
        "TemporaryEquityCarryingAmountIncludingPortionAttributableToNoncontrollingInterests",
        "TemporaryEquityCarryingAmountAttributableToParent",
        "RedeemableNoncontrollingInterestEquityCarryingAmount",
        "TemporaryEquityRedemptionValue",
        "TemporaryEquityValueExcludingAdditionalPaidInCapital",
        "TemporaryEquityCarryingAmount",  # older (pre-2014 taxonomy) total, e.g. PM
        "RedeemableNoncontrollingInterestEquityOtherFairValue",  # e.g. GIS redeemable interest
    )),
    # Parent-only equity. If a filer tags only total equity incl. NCI, it is derived
    # as total_equity - noncontrolling_interest (see normalize.derive_parent_equity).
    LineItem("stockholders_equity", "balance", "instant", ("StockholdersEquity",)),
    LineItem("noncontrolling_interest", "balance", "instant", ("MinorityInterest",)),
    LineItem("total_equity", "balance", "instant",
             ("StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",)),
    LineItem("liabilities_and_equity", "balance", "instant", ("LiabilitiesAndStockholdersEquity",)),

    # ---------------- Cash flow statement ----------------
    LineItem("cfo", "cashflow", "duration", (
        "NetCashProvidedByUsedInOperatingActivities",
        "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
    )),
    # Some filers use a company-specific capex tag, which the companyfacts API does
    # not include; those years stay empty rather than being estimated.
    LineItem("capex", "cashflow", "duration", (
        "PaymentsToAcquirePropertyPlantAndEquipment",
        "PaymentsToAcquireProductiveAssets",
        "PaymentsToAcquireOtherPropertyPlantAndEquipment",
    )),
    # Purchases of equipment leased to customers (captive-finance filers). Added to
    # capex in metrics.free_cash_flow, as Yahoo Finance and most data vendors do.
    LineItem("capex_leased_equipment", "cashflow", "duration", ("PaymentsToAcquireEquipmentOnLease",)),
    # If only bare `Depreciation` is tagged, intangible amortization is added
    # (normalize.adjust_depreciation_for_amortization) so D&A covers both.
    LineItem("depreciation_amortization", "cashflow", "duration", (
        "DepreciationDepletionAndAmortization",
        "DepreciationAndAmortization",
        "DepreciationAmortizationAndAccretionNet",
        "Depreciation",
    )),
    LineItem("amortization_intangibles", "cashflow", "duration", ("AmortizationOfIntangibleAssets",)),
    LineItem("stock_based_comp", "cashflow", "duration", (
        "ShareBasedCompensation",
        "AllocatedShareBasedCompensationExpense",
    )),
    LineItem("dividends_paid", "cashflow", "duration", (
        "PaymentsOfDividends",
        "PaymentsOfDividendsCommonStock",
    )),
    LineItem("share_repurchases", "cashflow", "duration", ("PaymentsForRepurchaseOfCommonStock",)),
)

ITEMS_BY_NAME = {item.name: item for item in LINE_ITEMS}


def items_for(statement: str) -> list[str]:
    return [item.name for item in LINE_ITEMS if item.statement == statement]
