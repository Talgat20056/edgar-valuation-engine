"""The public spot-check report must never carry a Yahoo figure."""
import pandas as pd
import pytest

from edgar_engine.spotcheck import to_markdown


def _df(words: str) -> pd.DataFrame:
    return pd.DataFrame([{"ticker": "AAA", "period": "FY2025", "metric": "EBITDA", "kind": "amt",
                          "mine": 10.0e9, "public": 12.5e9, "gap": 10 / 12.5 - 1, "match": False,
                          "likely_reason": "EBIT mine $10.0bn vs Yahoo $12.5bn",
                          "reason_words": words}])


def test_public_report_has_my_figure_gap_and_words_only():
    md = to_markdown(_df("EBIT defined differently"), "2026-01-01", public=True)
    row = next(line for line in md.splitlines() if line.startswith("| AAA"))
    assert row == "| AAA | FY2025 | EBITDA | $10.0bn | -20.0% | EBIT defined differently |"
    assert "12.5" not in md


def test_private_report_keeps_the_side_by_side():
    md = to_markdown(_df("EBIT defined differently"), "2026-01-01", public=False)
    assert "$12.5bn" in md and "EBIT mine $10.0bn vs Yahoo $12.5bn" in md


@pytest.mark.parametrize("words", ["Yahoo $12.5bn", "Yahoo uses 1.2x", "gap of 3%"])
def test_public_report_refuses_figures_in_reasons(words):
    with pytest.raises(ValueError):
        to_markdown(_df(words), "2026-01-01", public=True)
