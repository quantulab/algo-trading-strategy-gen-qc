# TT2 (Trading Tickers 2) Strategies
#
# Tim Grittani's small-cap momentum and short strategies
#
# Shorts:
# - frontside_short: Day 2+ multi-day runner shorts
# - doji_day_one: 40%+ gapper closing below open (84% gap down rate)
# - bounce_short: Failed bounce into resistance
# - overextended_gap_down: Gap down after extended run with previous close as stop
# - daily_resistance_short: Swing short at daily chart resistance levels
#
# Longs:
# - reversal_long: 300%+ runner first red day reversal
# - afternoon_breakout: 60-min consolidation breakout
# - multi_day_breakout: 3+ day base breakout

from .frontside_short import FrontsideShortStrategy
from .doji_day_one import DojiDayOneStrategy
from .bounce_short import BounceShortStrategy
from .overextended_gap_down import TT2OverextendedGapDownStrategy
from .daily_resistance_short import TT2DailyResistanceShortStrategy
from .reversal_long import ReversalLongStrategy
from .afternoon_breakout import AfternoonBreakoutStrategy
from .multi_day_breakout import MultiDayBreakoutStrategy

__all__ = [
    'FrontsideShortStrategy',
    'DojiDayOneStrategy',
    'BounceShortStrategy',
    'TT2OverextendedGapDownStrategy',
    'TT2DailyResistanceShortStrategy',
    'ReversalLongStrategy',
    'AfternoonBreakoutStrategy',
    'MultiDayBreakoutStrategy',
]
