"""
Regime Detector

Detects market regime (trending, ranging, volatile) and adjusts strategy behavior.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, TYPE_CHECKING

from AlgorithmImports import (
    Symbol,
    Resolution,
    SimpleMovingAverage,
    AverageDirectionalIndex,
)

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm


class MarketRegime(Enum):
    """Market regime classification."""
    TRENDING_UP = "trending_up"
    TRENDING_DOWN = "trending_down"
    RANGING = "ranging"
    HIGH_VOLATILITY = "high_volatility"
    UNKNOWN = "unknown"


@dataclass
class RegimeState:
    """Current market regime state."""

    regime: MarketRegime
    confidence: float  # 0.0 to 1.0
    vix_level: float
    spy_trend: str  # "bullish", "bearish", "neutral"
    adx_strength: float  # ADX value
    timestamp: datetime

    @property
    def is_trending(self) -> bool:
        """True if market is trending (up or down)."""
        return self.regime in (MarketRegime.TRENDING_UP, MarketRegime.TRENDING_DOWN)

    @property
    def is_high_volatility(self) -> bool:
        """True if high volatility environment."""
        return self.regime == MarketRegime.HIGH_VOLATILITY or self.vix_level > 25


class RegimeDetector:
    """
    Detects market regime using SPY trend, ADX, and VIX.

    Regimes:
    - TRENDING_UP: SPY above SMA50, SMA50 above SMA200, ADX > 25
    - TRENDING_DOWN: SPY below SMA50, SMA50 below SMA200, ADX > 25
    - RANGING: ADX < 20, price oscillating between bands
    - HIGH_VOLATILITY: VIX > 30

    Strategy adjustments:
    - Favor longs in uptrend
    - Favor shorts in downtrend
    - Reduce exposure in high volatility
    """

    # Thresholds
    ADX_TRENDING_THRESHOLD = 25.0
    ADX_RANGING_THRESHOLD = 20.0
    VIX_HIGH_THRESHOLD = 30.0
    VIX_ELEVATED_THRESHOLD = 25.0

    # Exposure multipliers
    HIGH_VOL_EXPOSURE_MULT = 0.5
    RANGING_EXPOSURE_MULT = 0.75

    def __init__(self, algorithm: "QCAlgorithm"):
        """
        Initialize regime detector.

        Args:
            algorithm: The QCAlgorithm instance
        """
        self._algorithm = algorithm

        # Market symbols
        self._spy_symbol: Optional[Symbol] = None
        self._vix_symbol: Optional[Symbol] = None

        # Indicators
        self._spy_sma50: Optional[SimpleMovingAverage] = None
        self._spy_sma200: Optional[SimpleMovingAverage] = None
        self._spy_adx: Optional[AverageDirectionalIndex] = None

        # Current state
        self._current_vix = 20.0
        self._current_regime = MarketRegime.UNKNOWN
        self._last_update: Optional[datetime] = None

        # Initialize if SPY is available
        self._initialize_indicators()

    def _initialize_indicators(self) -> None:
        """Initialize SPY and VIX tracking."""
        try:
            # Add SPY for trend analysis
            spy = self._algorithm.AddEquity("SPY", Resolution.Daily)
            self._spy_symbol = spy.Symbol

            # Create indicators
            self._spy_sma50 = self._algorithm.SMA(self._spy_symbol, 50, Resolution.Daily)
            self._spy_sma200 = self._algorithm.SMA(self._spy_symbol, 200, Resolution.Daily)
            self._spy_adx = self._algorithm.ADX(self._spy_symbol, 14, Resolution.Daily)

            # Try to add VIX (may not be available in all environments)
            try:
                vix = self._algorithm.AddIndex("VIX", Resolution.Daily)
                self._vix_symbol = vix.Symbol
            except Exception:
                self._algorithm.Debug("VIX not available - using default volatility")
                self._vix_symbol = None

        except Exception as e:
            self._algorithm.Debug(f"Regime detector init warning: {e}")

    def update(self) -> None:
        """Update regime detection with latest data."""
        # Update VIX
        if self._vix_symbol and self._vix_symbol in self._algorithm.Securities:
            security = self._algorithm.Securities[self._vix_symbol]
            if security.Price > 0:
                self._current_vix = security.Price

        self._last_update = self._algorithm.Time

    def detect(self) -> RegimeState:
        """
        Detect current market regime.

        Returns:
            RegimeState with current regime classification
        """
        self.update()

        # Default values
        vix = self._current_vix
        spy_trend = "neutral"
        adx_value = 0.0
        regime = MarketRegime.UNKNOWN
        confidence = 0.5

        # Check if indicators are ready
        if not self._is_ready():
            return RegimeState(
                regime=MarketRegime.UNKNOWN,
                confidence=0.0,
                vix_level=vix,
                spy_trend=spy_trend,
                adx_strength=adx_value,
                timestamp=self._algorithm.Time,
            )

        # Get current values
        spy_price = self._algorithm.Securities[self._spy_symbol].Price
        sma50 = self._spy_sma50.Current.Value
        sma200 = self._spy_sma200.Current.Value
        adx_value = self._spy_adx.Current.Value

        # Determine SPY trend
        if spy_price > sma50 > sma200:
            spy_trend = "bullish"
        elif spy_price < sma50 < sma200:
            spy_trend = "bearish"
        else:
            spy_trend = "neutral"

        # Check for high volatility first
        if vix > self.VIX_HIGH_THRESHOLD:
            regime = MarketRegime.HIGH_VOLATILITY
            confidence = min(1.0, vix / self.VIX_HIGH_THRESHOLD - 0.5)
        # Check for trending market
        elif adx_value > self.ADX_TRENDING_THRESHOLD:
            if spy_trend == "bullish":
                regime = MarketRegime.TRENDING_UP
                confidence = min(1.0, adx_value / 50.0)
            elif spy_trend == "bearish":
                regime = MarketRegime.TRENDING_DOWN
                confidence = min(1.0, adx_value / 50.0)
            else:
                regime = MarketRegime.RANGING
                confidence = 0.5
        # Check for ranging market
        elif adx_value < self.ADX_RANGING_THRESHOLD:
            regime = MarketRegime.RANGING
            confidence = 1.0 - (adx_value / self.ADX_RANGING_THRESHOLD)
        else:
            regime = MarketRegime.UNKNOWN
            confidence = 0.3

        self._current_regime = regime

        return RegimeState(
            regime=regime,
            confidence=confidence,
            vix_level=vix,
            spy_trend=spy_trend,
            adx_strength=adx_value,
            timestamp=self._algorithm.Time,
        )

    def _is_ready(self) -> bool:
        """Check if all indicators are ready."""
        if self._spy_sma50 is None or self._spy_sma200 is None or self._spy_adx is None:
            return False

        return (
            self._spy_sma50.IsReady
            and self._spy_sma200.IsReady
            and self._spy_adx.IsReady
        )

    def should_reduce_exposure(self) -> bool:
        """
        Check if exposure should be reduced.

        Returns True when:
        - VIX > 25 (elevated volatility)
        - High volatility regime
        """
        return self._current_vix > self.VIX_ELEVATED_THRESHOLD

    def should_favor_longs(self) -> bool:
        """
        Check if market conditions favor long positions.

        Returns True when:
        - SPY in uptrend (above SMA50 > SMA200)
        - ADX > 25 (strong trend)
        - VIX < 25 (normal volatility)
        """
        if not self._is_ready():
            return False

        spy_price = self._algorithm.Securities[self._spy_symbol].Price
        sma50 = self._spy_sma50.Current.Value
        sma200 = self._spy_sma200.Current.Value
        adx = self._spy_adx.Current.Value

        return (
            spy_price > sma50 > sma200
            and adx > self.ADX_TRENDING_THRESHOLD
            and self._current_vix < self.VIX_ELEVATED_THRESHOLD
        )

    def should_favor_shorts(self) -> bool:
        """
        Check if market conditions favor short positions.

        Returns True when:
        - SPY in downtrend (below SMA50 < SMA200)
        - ADX > 25 (strong trend)
        """
        if not self._is_ready():
            return False

        spy_price = self._algorithm.Securities[self._spy_symbol].Price
        sma50 = self._spy_sma50.Current.Value
        sma200 = self._spy_sma200.Current.Value
        adx = self._spy_adx.Current.Value

        return (
            spy_price < sma50 < sma200
            and adx > self.ADX_TRENDING_THRESHOLD
        )

    def get_exposure_multiplier(self) -> float:
        """
        Get position sizing multiplier based on regime.

        Returns:
            Multiplier (0.5 to 1.0)
        """
        state = self.detect()

        if state.regime == MarketRegime.HIGH_VOLATILITY:
            return self.HIGH_VOL_EXPOSURE_MULT
        elif state.regime == MarketRegime.RANGING:
            return self.RANGING_EXPOSURE_MULT
        elif state.is_trending:
            return 1.0
        else:
            return 0.75  # Default reduced for unknown

    def get_direction_bias(self) -> float:
        """
        Get directional bias based on regime.

        Returns:
            -1.0 (favor shorts) to 1.0 (favor longs)
        """
        state = self.detect()

        if state.regime == MarketRegime.TRENDING_UP:
            return 0.7
        elif state.regime == MarketRegime.TRENDING_DOWN:
            return -0.7
        else:
            return 0.0  # No bias


__all__ = ["RegimeDetector", "RegimeState", "MarketRegime"]
