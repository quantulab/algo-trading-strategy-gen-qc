"""
Leading Indicators

Detects leading signals for proactive exits: volume/RSI divergence, spread monitoring.
"""

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, TYPE_CHECKING

from AlgorithmImports import Symbol, RollingWindow

from models import DivergenceSignal
from models.indicator import LeadingIndicator

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm


@dataclass
class PriceVolume:
    """Price and volume snapshot for divergence detection."""
    time: datetime
    price: float
    volume: float
    rsi: float


class LeadingIndicators:
    """
    Calculates leading indicators for proactive exit decisions.

    Detects:
    - Volume divergence (price up, volume down = bearish)
    - RSI divergence (price up, RSI down = bearish)
    - Bid-ask spread widening (liquidity deterioration)
    """

    # Window sizes
    DIVERGENCE_LOOKBACK = 10  # Bars to check for divergence
    SPREAD_LOOKBACK = 20  # Bars for spread average

    def __init__(self, algorithm: "QCAlgorithm"):
        """
        Initialize leading indicators.

        Args:
            algorithm: The QCAlgorithm instance
        """
        self._algorithm = algorithm

        # Per-symbol tracking
        self._price_volume_history: Dict[Symbol, deque] = {}
        self._spread_history: Dict[Symbol, deque] = {}
        self._last_update: Dict[Symbol, datetime] = {}

    def update(
        self,
        symbol: Symbol,
        price: float,
        volume: float,
        rsi: float,
        bid: float,
        ask: float,
    ) -> None:
        """
        Update leading indicator data for a symbol.

        Args:
            symbol: Symbol to update
            price: Current price
            volume: Current volume
            rsi: Current RSI value
            bid: Current bid price
            ask: Current ask price
        """
        current_time = self._algorithm.Time

        # Initialize if needed
        if symbol not in self._price_volume_history:
            self._price_volume_history[symbol] = deque(maxlen=self.DIVERGENCE_LOOKBACK)
            self._spread_history[symbol] = deque(maxlen=self.SPREAD_LOOKBACK)

        # Add price/volume snapshot
        snapshot = PriceVolume(
            time=current_time,
            price=price,
            volume=volume,
            rsi=rsi,
        )
        self._price_volume_history[symbol].append(snapshot)

        # Add spread
        spread = ask - bid if bid > 0 else 0.0
        self._spread_history[symbol].append(spread)

        self._last_update[symbol] = current_time

    def get_leading_indicators(self, symbol: Symbol) -> Optional[LeadingIndicator]:
        """
        Calculate leading indicators for a symbol.

        Args:
            symbol: Symbol to analyze

        Returns:
            LeadingIndicator with divergence and spread data
        """
        if symbol not in self._price_volume_history:
            return None

        history = self._price_volume_history[symbol]
        if len(history) < 3:
            return None

        # Detect divergences
        volume_div = self._detect_volume_divergence(history)
        rsi_div = self._detect_rsi_divergence(history)

        # Calculate spread metrics
        spread_history = self._spread_history[symbol]
        current_spread = spread_history[-1] if spread_history else 0.0
        avg_spread = sum(spread_history) / len(spread_history) if spread_history else current_spread
        spread_ratio = current_spread / avg_spread if avg_spread > 0 else 1.0

        # Calculate liquidity score (inverse of spread ratio, capped)
        liquidity_score = min(1.0, 1.0 / spread_ratio) if spread_ratio > 0 else 1.0

        # Calculate composite leading score
        composite_score = self._calculate_composite_score(
            volume_div, rsi_div, spread_ratio
        )

        return LeadingIndicator(
            symbol=symbol,
            timestamp=self._algorithm.Time,
            volume_divergence=volume_div,
            rsi_divergence=rsi_div,
            bid_ask_spread=current_spread,
            spread_ratio=spread_ratio,
            liquidity_score=liquidity_score,
            composite_leading_score=composite_score,
        )

    def _detect_volume_divergence(
        self, history: deque
    ) -> DivergenceSignal:
        """
        Detect volume divergence.

        Bearish: Price making higher highs, volume making lower highs
        Bullish: Price making lower lows, volume making higher lows
        """
        if len(history) < 5:
            return DivergenceSignal.NONE

        # Get recent window
        recent = list(history)[-5:]

        # Check price trend
        first_price = recent[0].price
        last_price = recent[-1].price
        price_up = last_price > first_price * 1.02  # 2% threshold
        price_down = last_price < first_price * 0.98

        # Check volume trend
        first_vol = recent[0].volume
        last_vol = recent[-1].volume
        vol_down = last_vol < first_vol * 0.7  # 30% decline
        vol_up = last_vol > first_vol * 1.3

        # Detect divergence
        if price_up and vol_down:
            return DivergenceSignal.BEARISH
        elif price_down and vol_up:
            return DivergenceSignal.BULLISH

        return DivergenceSignal.NONE

    def _detect_rsi_divergence(
        self, history: deque
    ) -> DivergenceSignal:
        """
        Detect RSI divergence.

        Bearish: Price making higher highs, RSI making lower highs
        Bullish: Price making lower lows, RSI making higher lows
        """
        if len(history) < 5:
            return DivergenceSignal.NONE

        # Get recent window
        recent = list(history)[-5:]

        # Check price trend
        first_price = recent[0].price
        last_price = recent[-1].price
        price_up = last_price > first_price * 1.02
        price_down = last_price < first_price * 0.98

        # Check RSI trend
        first_rsi = recent[0].rsi
        last_rsi = recent[-1].rsi
        rsi_down = last_rsi < first_rsi - 5  # 5 point decline
        rsi_up = last_rsi > first_rsi + 5

        # Detect divergence
        if price_up and rsi_down:
            return DivergenceSignal.BEARISH
        elif price_down and rsi_up:
            return DivergenceSignal.BULLISH

        return DivergenceSignal.NONE

    def _calculate_composite_score(
        self,
        volume_div: DivergenceSignal,
        rsi_div: DivergenceSignal,
        spread_ratio: float,
    ) -> float:
        """
        Calculate composite leading score (-1.0 to 1.0).

        Negative = bearish leading indicators
        Positive = bullish leading indicators
        """
        score = 0.0

        # Volume divergence (40% weight)
        if volume_div == DivergenceSignal.BEARISH:
            score -= 0.4
        elif volume_div == DivergenceSignal.BULLISH:
            score += 0.4

        # RSI divergence (40% weight)
        if rsi_div == DivergenceSignal.BEARISH:
            score -= 0.4
        elif rsi_div == DivergenceSignal.BULLISH:
            score += 0.4

        # Spread widening (20% weight) - always negative signal
        if spread_ratio > 2.0:
            score -= 0.2
        elif spread_ratio > 1.5:
            score -= 0.1

        return max(-1.0, min(1.0, score))

    def has_exit_warning(self, symbol: Symbol, is_long: bool) -> bool:
        """
        Check if leading indicators suggest exit.

        Args:
            symbol: Symbol to check
            is_long: True for long position, False for short

        Returns:
            True if exit warning is triggered
        """
        indicators = self.get_leading_indicators(symbol)
        if indicators is None:
            return False

        if is_long:
            return indicators.has_exit_warning_long
        else:
            return indicators.has_exit_warning_short

    def is_ready(self, symbol: Symbol) -> bool:
        """Check if enough data for divergence detection."""
        if symbol not in self._price_volume_history:
            return False
        return len(self._price_volume_history[symbol]) >= 5

    def clear(self, symbol: Symbol) -> None:
        """Clear data for a symbol (after position exit)."""
        if symbol in self._price_volume_history:
            del self._price_volume_history[symbol]
        if symbol in self._spread_history:
            del self._spread_history[symbol]
        if symbol in self._last_update:
            del self._last_update[symbol]


__all__ = ["LeadingIndicators"]
