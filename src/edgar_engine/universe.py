"""Starting universe: 20 large caps, 5 in each of 4 sectors.

Banks and insurers are left out on purpose: their balance sheets have no meaningful
free cash flow or EV multiples, which later gates rely on.
"""

UNIVERSE: dict[str, str] = {
    # Information Technology
    "AAPL": "Information Technology",
    "MSFT": "Information Technology",
    "NVDA": "Information Technology",
    "ORCL": "Information Technology",
    "CSCO": "Information Technology",
    # Health Care
    "JNJ": "Health Care",
    "PFE": "Health Care",
    "MRK": "Health Care",
    "ABBV": "Health Care",
    "LLY": "Health Care",
    # Consumer Staples
    "PG": "Consumer Staples",
    "KO": "Consumer Staples",
    "PEP": "Consumer Staples",
    "WMT": "Consumer Staples",
    "COST": "Consumer Staples",
    # Industrials
    "CAT": "Industrials",
    "HON": "Industrials",
    "UNP": "Industrials",
    "LMT": "Industrials",
    "DE": "Industrials",
}
