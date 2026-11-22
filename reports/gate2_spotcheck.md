# Gate 2 – Spot check against Yahoo Finance

Comparison with Yahoo Finance (via yfinance) annual statements and quote data, prices as of 2026-11-20. My figures come from the companies' SEC XBRL filings.
Ratios: gap in percentage points (mine − public). Amounts and multiples: relative gap.
Match = within 0.2 pp or 1%. **36 of 55 rows match.**

Yahoo's own figures are not reproduced here: each row shows my figure, the gap and the reason in words. The full side-by-side table is kept locally.

| Ticker | Period | Metric | Mine | Gap vs Yahoo | Likely reason |
|---|---|---|---:|---:|---|
| AAPL | FY2026 | Revenue growth | 15.1% | +0.0 pp | Match: same filed figures |
| AAPL | FY2026 | Gross margin | 48.8% | +0.0 pp | Match: same filed figures |
| AAPL | FY2026 | Operating (EBIT) margin | 33.0% | +0.0 pp | Match: same filed figures |
| AAPL | FY2026 | Net margin | 27.6% | +0.0 pp | Match: same filed figures |
| AAPL | FY2026 | ROE (avg equity) | 142.3% | +0.0 pp | Match: same filed figures |
| AAPL | FY2026 | ROIC | 89.8% | +17.8 pp | Invested capital: Yahoo's is debt + equity with cash not netted; mine is net of cash |
| AAPL | FY2026 | Free cash flow | $136.1bn | +0.0% | Match: same filed figures |
| AAPL | FY2026 | EBITDA | $171.5bn | +0.0% | Match: same filed figures |
| AAPL | TTM to 2026-09-26 | P/E | 37.7x | -1.3% | same TTM period: Yahoo divides price by TTM diluted EPS (weighted-average diluted shares over the year), I divide market value (current shares outstanding) by TTM net income; same share count as Yahoo |
| AAPL | TTM to 2026-09-26 | EV/EBITDA | 29.3x | +0.1% | Match: same filed figures |
| AAPL | TTM to 2026-09-26 | EV/Sales | 10.5x | +0.1% | Match: same filed figures |
| MSFT | FY2026 | Revenue growth | 17.8% | +0.0 pp | Match: same filed figures |
| MSFT | FY2026 | Gross margin | 67.9% | +0.0 pp | Match: same filed figures |
| MSFT | FY2026 | Operating (EBIT) margin | 46.8% | +0.0 pp | Match: same filed figures |
| MSFT | FY2026 | Net margin | 40.3% | +0.0 pp | Match: same filed figures |
| MSFT | FY2026 | ROE (avg equity) | 34.0% | +0.0 pp | Match: same filed figures |
| MSFT | FY2026 | ROIC | 30.6% | -0.7 pp | Invested capital: Yahoo's is debt + equity with cash not netted; mine is net of cash; NOPAT also differs (Yahoo EBIT = pretax + interest, which includes non-operating items; mine is operating income) |
| MSFT | FY2026 | Free cash flow | $67.0bn | +0.0% | Match: same filed figures |
| MSFT | FY2026 | EBITDA | $194.2bn | -6.4% | Yahoo EBIT = pretax + interest, which includes non-operating items; mine is operating income; D&A also differs |
| MSFT | TTM to 2026-09-30 | P/E | 25.2x | -0.2% | Match: same filed figures |
| MSFT | TTM to 2026-09-30 | EV/EBITDA | 17.6x | -1.5% | same TTM period: same EBITDA; EV: same share count as Yahoo; debt net of cash differs: Yahoo's total debt includes finance leases, which I exclude (the rest of the gap is not reconciled) |
| MSFT | TTM to 2026-09-30 | EV/Sales | 10.4x | -1.5% | same TTM period: same TTM revenue; EV: same share count as Yahoo; debt net of cash differs: Yahoo's total debt includes finance leases, which I exclude (the rest of the gap is not reconciled) |
| JNJ | FY2025 | Revenue growth | 6.0% | +0.0 pp | Match: same filed figures |
| JNJ | FY2025 | Gross margin | 67.9% | +0.0 pp | Match: same filed figures |
| JNJ | FY2025 | Operating (EBIT) margin | 35.6% | +8.4 pp | No operating-income line in the 10-K; mine = pretax + interest (includes non-operating items), Yahoo uses its own operating-income estimate |
| JNJ | FY2025 | Net margin | 28.5% | +0.0 pp | Match: same filed figures |
| JNJ | FY2025 | ROE (avg equity) | 35.0% | +0.0 pp | Match: same filed figures |
| JNJ | FY2025 | ROIC | 28.5% | +5.2 pp | Invested capital: Yahoo's is debt + equity with cash not netted; mine is net of cash |
| JNJ | FY2025 | Free cash flow | $19.7bn | +2.0% | Same CFO; Yahoo's capex adds intangible-asset purchases to PP&E; mine is PP&E only |
| JNJ | FY2025 | EBITDA | $41.1bn | +0.0% | Match: same filed figures |
| JNJ | TTM to 2026-09-27 | P/E | 40.5x | -1.4% | same TTM period: Yahoo divides price by TTM diluted EPS (weighted-average diluted shares over the year), I divide market value (current shares outstanding) by TTM net income; same share count as Yahoo |
| JNJ | TTM to 2026-09-27 | EV/EBITDA | 25.3x | +28.7% | same TTM period: Yahoo's quote uses normalized EBITDA (excludes unusual items) rather than its reported EBITDA for the same 4 quarters, which equals mine; EV: same share count as Yahoo; similar debt net of cash (within the match tolerance) |
| JNJ | TTM to 2026-09-27 | EV/Sales | 6.8x | +0.0% | Match: same filed figures |
| KO | FY2025 | Revenue growth | 1.9% | +0.0 pp | Match: same filed figures |
| KO | FY2025 | Gross margin | 61.6% | +0.0 pp | Match: same filed figures |
| KO | FY2025 | Operating (EBIT) margin | 28.7% | -2.4 pp | Yahoo's operating income adds back special charges; its as-reported figure matches mine |
| KO | FY2025 | Net margin | 27.3% | +0.0 pp | Match: same filed figures |
| KO | FY2025 | ROE (avg equity) | 46.0% | +0.0 pp | Match: same filed figures |
| KO | FY2025 | ROIC | 17.5% | -2.2 pp | Invested capital: Yahoo's is debt + equity with cash not netted; mine is net of cash; NOPAT also differs (Yahoo EBIT = pretax + interest, which includes non-operating items; mine is operating income) |
| KO | FY2025 | Free cash flow | $5.3bn | +0.0% | Match: same filed figures |
| KO | FY2025 | EBITDA | $14.8bn | -20.8% | Yahoo EBIT = pretax + interest, which includes non-operating items; mine is operating income |
| KO | TTM to 2026-10-02 | P/E | 28.5x | -0.3% | Match: same filed figures |
| KO | TTM to 2026-10-02 | EV/EBITDA | 27.4x | +7.2% | same TTM period: EBITDA defined differently; Yahoo's EBIT includes non-operating items, see the EBITDA row; EV: same share count as Yahoo; debt net of cash differs by my non-controlling interest, which Yahoo does not add |
| KO | TTM to 2026-10-02 | EV/Sales | 8.8x | +0.5% | Match: same filed figures |
| CAT | FY2025 | Revenue growth | 4.3% | +0.0 pp | Match: same filed figures |
| CAT | FY2025 | Gross margin | 33.8% | +2.0 pp | Yahoo's cost of revenue differs from the 10-K's tagged cost of revenue; the difference does not match any single tagged line, so its source is not confirmed |
| CAT | FY2025 | Operating (EBIT) margin | 16.5% | +0.0 pp | Match: same filed figures |
| CAT | FY2025 | Net margin | 13.1% | +0.0 pp | Match: same filed figures |
| CAT | FY2025 | ROE (avg equity) | 43.5% | +0.0 pp | Match: same filed figures |
| CAT | FY2025 | ROIC | 16.0% | +1.1 pp | Invested capital: Yahoo's is debt + equity with cash not netted; mine is net of cash; NOPAT also differs (Yahoo EBIT = pretax + interest, which includes non-operating items; mine is operating income) |
| CAT | FY2025 | Free cash flow | $7.5bn | +0.0% | Match: same filed figures |
| CAT | FY2025 | EBITDA | $13.4bn | -6.2% | Yahoo EBIT = pretax + interest, which includes non-operating items; mine is operating income |
| CAT | TTM to 2026-09-30 | P/E | 19.7x | -1.4% | same TTM period: Yahoo divides price by TTM diluted EPS (weighted-average diluted shares over the year), I divide market value (current shares outstanding) by TTM net income; same share count as Yahoo |
| CAT | TTM to 2026-09-30 | EV/EBITDA | 16.1x | +0.6% | Match: same filed figures |
| CAT | TTM to 2026-09-30 | EV/Sales | 3.5x | -1.0% | Match: same filed figures |

Independent analysis using public data. Not affiliated with or endorsed by the companies named. Not investment advice.
