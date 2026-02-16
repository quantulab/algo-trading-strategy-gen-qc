# QuantConnect Lean Trading Strategies
#
# Complete collection of algorithmic trading strategies
# Generated from strategy specifications in src/knowledge/strategies/
#
# Categories:
# - systematic: Trend following, mean reversion, regime detection
# - tt2: Tim Grittani's Trading Tickers 2 strategies
# - options: Iron condor, VRP harvesting, gamma scalping
# - low_cap: Low market cap momentum strategies
# - mid_cap: Relative weakness, momentum factor
# - large_cap: Pairs trading, multi-factor
# - ml_based: LSTM price prediction, XGBoost factor timing
#
# Each strategy includes:
# - Entry/exit rules based on YAML specifications
# - Position sizing (ATR-based, risk-based, or equal-weight)
# - Risk management (stop-loss, trailing stops, time stops)
# - QuantConnect framework integration

__version__ = "1.0.0"

# Import all strategy modules
from . import systematic
from . import tt2
from . import options
from . import low_cap
from . import mid_cap
from . import large_cap
from . import ml_based

__all__ = [
    'systematic',
    'tt2',
    'options',
    'low_cap',
    'mid_cap',
    'large_cap',
    'ml_based',
]
