"""
HVLF Screening Criteria

Constants and thresholds for HVLF candidate screening.
"""

# Float constraints
MAX_FLOAT_SHARES = 20_000_000  # 20M shares maximum float

# Volume constraints
MIN_AVG_VOLUME = 500_000  # 500K minimum average daily volume
MIN_RELATIVE_VOLUME = 1.5  # Minimum relative volume for interest

# Price constraints
MIN_PRICE = 1.0  # Minimum price $1
MAX_PRICE = 20.0  # Maximum price $20

# Volatility constraints
MIN_ATR_PERCENT = 0.05  # 5% minimum ATR as % of price

# Screening limits
MAX_CANDIDATES = 20  # Maximum candidates per screening cycle
MAX_SCANNER_RESULTS = 50  # Maximum results per scanner

# Scanner ranking thresholds
TOP_RESULT_RANK = 10  # Considered a "top" result

# Multi-scanner boost thresholds
MULTI_SCANNER_THRESHOLD = 2  # Minimum scanners for confidence boost
MULTI_SCANNER_BOOST_2 = 1.1  # Boost for 2 scanners
MULTI_SCANNER_BOOST_3 = 1.2  # Boost for 3+ scanners

# Gap thresholds for gap scanners
MIN_GAP_PERCENT = 0.05  # 5% minimum gap

# Volume rate change threshold
MIN_VOLUME_RATE_CHANGE = 2.0  # 2x normal volume rate


def is_valid_hvlf_candidate(
    float_shares: int,
    avg_volume: int,
    atr_percent: float,
    price: float,
) -> bool:
    """
    Check if a stock meets HVLF criteria.

    Args:
        float_shares: Estimated float shares
        avg_volume: Average daily volume
        atr_percent: ATR as percentage of price
        price: Current stock price

    Returns:
        True if meets all HVLF criteria
    """
    return (
        float_shares < MAX_FLOAT_SHARES
        and avg_volume > MIN_AVG_VOLUME
        and atr_percent > MIN_ATR_PERCENT
        and MIN_PRICE <= price <= MAX_PRICE
    )


__all__ = [
    "MAX_FLOAT_SHARES",
    "MIN_AVG_VOLUME",
    "MIN_RELATIVE_VOLUME",
    "MIN_PRICE",
    "MAX_PRICE",
    "MIN_ATR_PERCENT",
    "MAX_CANDIDATES",
    "MAX_SCANNER_RESULTS",
    "TOP_RESULT_RANK",
    "MULTI_SCANNER_THRESHOLD",
    "MULTI_SCANNER_BOOST_2",
    "MULTI_SCANNER_BOOST_3",
    "MIN_GAP_PERCENT",
    "MIN_VOLUME_RATE_CHANGE",
    "is_valid_hvlf_candidate",
]
