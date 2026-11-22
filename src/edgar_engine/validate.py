"""Balance-sheet identity check: Assets = Liabilities + Equity.

Equity includes non-controlling interests (they are part of total equity on the
balance sheet) and redeemable "temporary" equity, which sits between liabilities and
equity. Without those, companies with minority partners or redeemable stock would fail
for presentation reasons, not data errors.

Outcomes:
- PASS          total liabilities is tagged and the identity holds within tolerance.
- PASS_DERIVED  total liabilities is not tagged (common), so the only check possible is
                Assets = "Total liabilities and equity". Weaker: it confirms the totals
                agree but not the split between liabilities and equity.
- FAIL          the identity misses by more than the tolerance.
- NOT_TESTABLE  a required total is missing.
"""
from __future__ import annotations

import math

import pandas as pd

DEFAULT_TOLERANCE = 0.005  # 0.5% of total assets


def _num(x) -> float | None:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    return float(x)


def total_equity(row: dict) -> tuple[float | None, str]:
    """Equity including NCI, plus temporary equity if reported."""
    te = _num(row.get("total_equity"))
    se = _num(row.get("stockholders_equity"))
    nci = _num(row.get("noncontrolling_interest"))
    temp = _num(row.get("temporary_equity")) or 0.0
    if te is not None:
        basis = "equity incl. NCI"
        equity = te
    elif se is not None:
        equity = se + (nci or 0.0)
        basis = "parent equity + NCI" if nci is not None else "parent equity"
    else:
        return None, "no equity tag"
    if temp:
        basis += " + temporary equity"
    return equity + temp, basis


def check_balance_sheet(row: dict, tolerance: float = DEFAULT_TOLERANCE) -> dict:
    assets = _num(row.get("total_assets"))
    liabilities = _num(row.get("total_liabilities"))
    l_and_e = _num(row.get("liabilities_and_equity"))
    equity, basis = total_equity(row)
    result = {"status": None, "method": None, "assets": assets, "liabilities": liabilities,
              "equity": equity, "diff": None, "diff_pct": None, "reason": ""}

    if assets is None:
        return {**result, "status": "NOT_TESTABLE", "reason": "total assets not reported"}

    if liabilities is not None and equity is not None:
        diff = assets - (liabilities + equity)
        pct = abs(diff) / abs(assets) if assets else math.inf
        result.update(method=f"liabilities + {basis}", diff=diff, diff_pct=pct)
        if pct <= tolerance:
            return {**result, "status": "PASS"}
        return {**result, "status": "FAIL", "reason": _explain(diff, row, assets)}

    if l_and_e is not None:
        diff = assets - l_and_e
        pct = abs(diff) / abs(assets) if assets else math.inf
        missing = "total liabilities not tagged" if liabilities is None else basis
        result.update(method="assets vs total liabilities & equity", diff=diff, diff_pct=pct)
        if equity is not None:
            result["liabilities"] = l_and_e - equity  # derived, for reference only
        if pct <= tolerance:
            return {**result, "status": "PASS_DERIVED", "reason": missing}
        return {**result, "status": "FAIL", "reason": f"{missing}; assets differ from L&E total"}

    return {**result, "status": "NOT_TESTABLE",
            "reason": "neither total liabilities nor liabilities & equity reported"
            if liabilities is None else basis}


def _explain(diff: float, row: dict, assets: float) -> str:
    """Name the most likely reason when the identity fails."""
    tol = 0.001 * abs(assets)
    for item, label in (("noncontrolling_interest", "non-controlling interest"),
                        ("temporary_equity", "temporary (redeemable) equity")):
        v = _num(row.get(item))
        if v and abs(abs(diff) - abs(v)) <= tol:
            return f"gap equals {label}"
    direction = "exceed" if diff > 0 else "fall short of"
    return f"assets {direction} liabilities + equity by {abs(diff) / abs(assets):.2%}"


def validate_balance_sheets(balance: pd.DataFrame,
                            tolerance: float = DEFAULT_TOLERANCE) -> pd.DataFrame:
    records = []
    for row in balance.to_dict("records"):
        res = check_balance_sheet(row, tolerance)
        records.append({"cik": row["cik"], "fiscal_year": row["fiscal_year"],
                        "period_end": row["period_end"], **res})
    return pd.DataFrame(records)
