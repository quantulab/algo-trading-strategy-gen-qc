# Large Cap Trading Strategies
#
# Institutional-grade strategies for stocks $10B+ market cap
#
# - pairs_cointegration: Statistical arbitrage with cointegrated pairs
# - multi_factor: Multi-factor portfolio (value, momentum, quality, low-vol)

from .pairs_cointegration import PairsCointegrationStrategy
from .multi_factor import MultiFactorStrategy

__all__ = [
    'PairsCointegrationStrategy',
    'MultiFactorStrategy',
]
