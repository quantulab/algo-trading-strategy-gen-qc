"""
Indicator Models

Technical indicator and leading indicator values.
"""

from dataclasses import dataclass
from datetime import datetime

from AlgorithmImports import Symbol

from models import DivergenceSignal


@dataclass
class Indicator:
    """Technical indicator snapshot."""

    symbol: Symbol
    timestamp: datetime

    # Momentum
    rsi_14: float = 0.0
    macd_value: float = 0.0
    macd_signal: float = 0.0
    macd_histogram: float = 0.0

    # Trend
    ema_9: float = 0.0
    ema_21: float = 0.0
    vwap: float = 0.0
    atr_14: float = 0.0

    # Volatility - Bollinger Bands
    bb_upper: float = 0.0
    bb_middle: float = 0.0
    bb_lower: float = 0.0
    bb_percent_b: float = 0.0

    # Volume
    relative_volume: float = 0.0

    @property
    def is_rsi_oversold(self) -> bool:
        """RSI below 30."""
        return self.rsi_14 < 30

    @property
    def is_rsi_overbought(self) -> bool:
        """RSI above 70."""
        return self.rsi_14 > 70

    @property
    def is_macd_bullish(self) -> bool:
        """MACD histogram is positive."""
        return self.macd_histogram > 0

    @property
    def is_macd_bearish(self) -> bool:
        """MACD histogram is negative."""
        return self.macd_histogram < 0

    @property
    def is_above_vwap(self) -> bool:
        """Price implied to be above VWAP (needs current price check)."""
        return self.bb_middle > self.vwap

    @property
    def bb_width(self) -> float:
        """Bollinger Band width as percentage."""
        if self.bb_middle == 0:
            return 0.0
        return (self.bb_upper - self.bb_lower) / self.bb_middle


@dataclass
class LeadingIndicator:
    """Leading indicator values for proactive exit."""

    symbol: Symbol
    timestamp: datetime

    # Divergences
    volume_divergence: DivergenceSignal = DivergenceSignal.NONE
    rsi_divergence: DivergenceSignal = DivergenceSignal.NONE

    # Liquidity
    bid_ask_spread: float = 0.0
    spread_ratio: float = 1.0  # Current spread / avg spread (20-bar)
    liquidity_score: float = 1.0  # 0.0 (illiquid) to 1.0 (liquid)

    # Composite
    composite_leading_score: float = 0.0  # -1.0 (bearish) to 1.0 (bullish)

    @property
    def has_exit_warning_long(self) -> bool:
        """Leading indicators suggest exit for long position (bearish divergence)."""
        return (
            self.volume_divergence == DivergenceSignal.BEARISH
            or self.rsi_divergence == DivergenceSignal.BEARISH
            or self.spread_ratio > 2.0
            or self.composite_leading_score < -0.5
        )

    @property
    def has_exit_warning_short(self) -> bool:
        """Leading indicators suggest exit for short position (bullish divergence)."""
        return (
            self.volume_divergence == DivergenceSignal.BULLISH
            or self.rsi_divergence == DivergenceSignal.BULLISH
            or self.spread_ratio > 2.0
            or self.composite_leading_score > 0.5
        )

    @property
    def has_liquidity_warning(self) -> bool:
        """Spread has widened significantly (>2x 20-bar average)."""
        return self.spread_ratio > 2.0


__all__ = ["Indicator", "LeadingIndicator"]
