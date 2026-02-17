# Systematic Trading Strategies
#
# Strategies based on quantitative rules and technical analysis
#
# - trend_following_ma: Moving average crossover trend following
# - mean_reversion_bollinger: Bollinger Bands mean reversion
# - regime_detection: Market regime detection and adaptive allocation

from .trend_following_ma import TrendFollowingMAStrategy
from .mean_reversion_bollinger import MeanReversionBollingerStrategy
from .regime_detection import RegimeDetectionStrategy

__all__ = [
    'TrendFollowingMAStrategy',
    'MeanReversionBollingerStrategy',
    'RegimeDetectionStrategy',
]
