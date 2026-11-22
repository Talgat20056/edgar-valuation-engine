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


LINE_ITEMS: tuple[LineItem, ...] = (
    # ---------------- Income statement ----------------
    # Revenues is the broadest total. ASC 606 (2018+) moved most filers to
    # RevenueFromContractWithCustomer*, which can exclude non-contract revenue
    # (e.g. leases), so it ranks second. SalesRevenue* are pre-2018 tags.
    LineItem("revenue", "income", "duration", (
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "SalesRevenueNet",
        "SalesRevenueGoodsNet",
    )),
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
    )),
    LineItem("pretax_income", "income", "duration", (
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
    )),
    LineItem("income_tax", "income", "duration", ("IncomeTaxExpenseBenefit",)),
    # NetIncomeLoss is attributable to the parent. ProfitLoss includes
    # non-controlling interests and is only a fallback.
    # When ProfitLoss is used, the NCI share is subtracted if tagged
    # (normalize.adjust_profit_loss_for_nci). Last resort: income available to common
    # holders (after preferred dividends and participating-security allocations).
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
    LineItem("long_term_debt", "balance", "instant", (
        "LongTermDebtNoncurrent",
        "LongTermDebtAndCapitalLeaseObligations",
    )),
    LineItem("debt_current", "balance", "instant", ("DebtCurrent", "LongTermDebtCurrent")),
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
    LineItem("depreciation_amortization", "cashflow", "duration", (
        "DepreciationDepletionAndAmortization",
        "DepreciationAndAmortization",
        "DepreciationAmortizationAndAccretionNet",
        "Depreciation",
    )),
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
