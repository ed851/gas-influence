"""
Gas Influence Pipeline — central configuration.
All tunable constants live here so nothing is buried in logic files.
"""

import os

# ── API ──────────────────────────────────────────────────────────────────────
MODO_API_KEY = os.environ.get("MODO_API_KEY", "")
MODO_BASE_URL = "https://api.modoenergy.com/pub/v1"

# ── SRMC physics ─────────────────────────────────────────────────────────────
CCGT_EFFICIENCY = 0.58          # best-in-class thermal efficiency (NCV basis)
CO2_INTENSITY_GAS = 0.202       # tCO₂ per MWh thermal (industry standard, NCV)
MARKET_PRICE_CAP = 500.0        # £/MWh — GB market price cap

# Carbon Price Support: UK Treasury levy on gas used for power generation.
# Separate from UK ETS; frozen at £18/tonne CO₂ since 2015 budget.
# Total carbon cost for GB gas generators = UK ETS price + CPS.
CARBON_PRICE_SUPPORT = 18.0     # £/tonne CO₂

# Variable O&M cost added to SRMC (€2/MWh converted at ~0.845 EUR/GBP).
OM_COST_GBP_PER_MWH = 1.69     # £/MWh

# Ramp discount: CCGTs sometimes bid below SRMC when ramping up (start-up costs,
# forward contracts, minimum stable generation). Subtract from SRMC threshold
# to capture hours where gas is physically setting the price despite bidding below
# its full short-run cost.
RAMP_DISCOUNT_GBP_PER_MWH = 15.0  # £/MWh

# ── Carbon price (UK ETS) ─────────────────────────────────────────────────────
# Fallback only — used for dates not covered by fetch_carbon.py.
# fetch_carbon.py uses ICAP auction data (2021–Dec 2025) + Ember anchor
# points (Jan–Mar 2026), linearly interpolated to daily resolution.
# Update EMBER_2026_ANCHORS in fetch/fetch_carbon.py monthly for 2026+.
CARBON_ANNUAL_AVERAGES = {
    2023: 55.0,
    2024: 40.0,
    2025: 38.0,
    2026: 36.0,   # fallback for dates after last Ember anchor point
}

# ── Data validation ───────────────────────────────────────────────────────────
GAS_SAP_MIN_VALID = 0.0         # p/kWh — filter out zeros / negatives
GAS_SAP_MAX_VALID = 30.0        # p/kWh — anything above is a data error
GAS_INTERP_MAX_GAP = 5          # interpolate if gap ≤ this many days

# ── Fetch windows ─────────────────────────────────────────────────────────────
N2EX_FETCH_LIMIT = 5000
GAS_FETCH_LIMIT = 5000

# ── Chart colours (Modo palette) ──────────────────────────────────────────────
YEAR_COLOURS = {
    2023: "#e85f37",   # orange
    2024: "#a074fb",   # purple
    2025: "#467ee4",   # blue
    2026: "#4db8a4",   # teal
}
YEAR_LINE_WIDTHS = {
    2023: 2,
    2024: 2,
    2025: 2,
    2026: 3,   # current year slightly thicker
}
