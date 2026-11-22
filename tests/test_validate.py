"""Balance-sheet identity, hand-checked examples (figures in $m)."""
import pytest

from edgar_engine.validate import check_balance_sheet, total_equity


def test_exact_identity_passes():
    # 1,000 = 600 + 400
    r = check_balance_sheet({"total_assets": 1000, "total_liabilities": 600,
                             "stockholders_equity": 400})
    assert r["status"] == "PASS" and r["diff"] == 0


def test_within_tolerance_passes_and_outside_fails():
    # 1,000 vs 600 + 396 = 996 -> gap 4 = 0.4% <= 0.5%
    ok = check_balance_sheet({"total_assets": 1000, "total_liabilities": 600,
                              "stockholders_equity": 396})
    assert ok["status"] == "PASS" and ok["diff_pct"] == pytest.approx(0.004)
    # 1,000 vs 600 + 390 = 990 -> gap 10 = 1.0% > 0.5%
    bad = check_balance_sheet({"total_assets": 1000, "total_liabilities": 600,
                               "stockholders_equity": 390})
    assert bad["status"] == "FAIL" and bad["diff"] == 10
    assert "1.00%" in bad["reason"]


def test_noncontrolling_interest_counts_as_equity():
    # Parent equity 380 + NCI 20 = 400; 600 + 400 = 1,000
    row = {"total_assets": 1000, "total_liabilities": 600,
           "stockholders_equity": 380, "noncontrolling_interest": 20}
    assert total_equity(row) == (400, "parent equity + NCI")
    assert check_balance_sheet(row)["status"] == "PASS"


def test_temporary_equity_counts():
    # 600 liabilities + 50 redeemable + 350 equity = 1,000
    row = {"total_assets": 1000, "total_liabilities": 600, "temporary_equity": 50,
           "total_equity": 350}
    assert check_balance_sheet(row)["status"] == "PASS"


def test_missing_total_liabilities_uses_derived_check():
    row = {"total_assets": 1000, "liabilities_and_equity": 1000, "stockholders_equity": 400}
    r = check_balance_sheet(row)
    assert r["status"] == "PASS_DERIVED"
    assert r["liabilities"] == 600  # derived 1,000 - 400, for reference


def test_missing_assets_not_testable():
    assert check_balance_sheet({"total_liabilities": 600})["status"] == "NOT_TESTABLE"


def test_gap_equal_to_nci_is_explained():
    # The "total equity" figure leaves out NCI: 600 + 380 = 980, gap 20 = NCI of 20.
    row = {"total_assets": 1000, "total_liabilities": 600, "total_equity": 380,
           "noncontrolling_interest": 20}
    r = check_balance_sheet(row)
    assert r["status"] == "FAIL" and r["reason"] == "gap equals non-controlling interest"
