"""Research universe: 78 US large caps in 8 sectors.

Selection: well-known large caps that file 10-Ks, chosen from today's market. That
creates survivorship bias (companies that shrank, were acquired or went bankrupt since
2010 are missing), which the README discusses.

Excluded on purpose:
- Banks and insurers: free cash flow and EV multiples are not meaningful for them.
- Utilities: heavy, regulated capex makes free cash flow structurally negative, so an
  FCF-based DCF cannot value them.
"""

IT, HC, STAPLES, INDUSTRIALS = ("Information Technology", "Health Care", "Consumer Staples",
                                "Industrials")
DISCRETIONARY, COMMS, ENERGY, MATERIALS = ("Consumer Discretionary", "Communication Services",
                                           "Energy", "Materials")

_SECTORS: dict[str, list[str]] = {
    IT: ["AAPL", "MSFT", "NVDA", "ORCL", "CSCO", "ADBE", "CRM", "INTC", "TXN", "QCOM", "IBM", "AMD"],
    HC: ["JNJ", "PFE", "MRK", "ABBV", "LLY", "AMGN", "BMY", "GILD", "TMO", "ABT", "MDT", "DHR"],
    STAPLES: ["PG", "KO", "PEP", "WMT", "COST", "MO", "PM", "CL", "KMB", "GIS", "MDLZ", "HSY"],
    INDUSTRIALS: ["CAT", "HON", "UNP", "LMT", "DE", "MMM", "UPS", "GD", "NOC", "EMR", "ITW", "CSX"],
    DISCRETIONARY: ["AMZN", "HD", "MCD", "NKE", "LOW", "SBUX", "TGT", "TJX", "BKNG", "ORLY"],
    COMMS: ["GOOGL", "META", "VZ", "T", "CMCSA", "DIS", "NFLX"],
    ENERGY: ["XOM", "CVX", "COP", "EOG", "SLB", "PSX", "VLO"],
    MATERIALS: ["APD", "SHW", "ECL", "NEM", "FCX", "NUE"],
}

UNIVERSE: dict[str, str] = {t: sector for sector, ts in _SECTORS.items() for t in ts}

# Ticker -> CIK overrides where the ticker now maps to a new registrant without the
# filing history. XOM: in 2026 the ticker moved to "ExxonMobil Holdings Corp" (new CIK,
# no 10-K yet); the operating company Exxon Mobil Corporation (CIK 34088) holds the
# history through its Q1 2026 10-Q. Using it means XOM's latest data stops at Q1 2026.
CIK_OVERRIDES: dict[str, int] = {"XOM": 34088}
