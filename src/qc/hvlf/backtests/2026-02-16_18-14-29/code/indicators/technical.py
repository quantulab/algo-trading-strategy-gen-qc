"""
Technical Indicators

Implements technical indicator calculations for HVLF strategy.
"""

from datetime import datetime
from typing import Dict, Optional

from AlgorithmImports import (
    AverageTrueRange,
    BollingerBands,
    ExponentialMovingAverage,
    MovingAverageConvergenceDivergence,
    RelativeStrengthIndex,
    Resolution,
    RollingWindow,
    Symbol,
    VolumeWeightedAveragePriceIndicator,
)

from models.indicator import Indicator


class TechnicalIndicators:
    """
    Manages technical indicators for HVLF candidates.

    Indicators:
    - RSI(14)
    - MACD(12, 26, 9)
    - Bollinger Bands(20, 2)
    - EMA(9), EMA(21)
    - VWAP
    - ATR(14)
    """

    def __init__(self, algorithm):
        """
        Initialize technical indicators manager.

        Args:
            algorithm: The QCAlgorithm instance
        """
        self._algorithm = algorithm
        self._indicators: Dict[Symbol, dict] = {}
        self._volume_windows: Dict[Symbol, RollingWindow] = {}

    def register_symbol(self, symbol: Symbol) -> None:
        """
        Register indicators for a symbol.

        Args:
            symbol: The symbol to register
        """
        if symbol in self._indicators:
            return

        algo = self._algorithm

        # Create indicators
        rsi = algo.RSI(symbol, 14, Resolution.Minute)
        macd = algo.MACD(symbol, 12, 26, 9, Resolution.Minute)
        bb = algo.BB(symbol, 20, 2, Resolution.Minute)
        ema_9 = algo.EMA(symbol, 9, Resolution.Minute)
        ema_21 = algo.EMA(symbol, 21, Resolution.Minute)
        atr = algo.ATR(symbol, 14, Resolution.Minute)
        vwap = VolumeWeightedAveragePriceIndicator(symbol)

        # Register VWAP with consolidator
        algo.RegisterIndicator(symbol, vwap, Resolution.Minute)

        # Volume rolling window for relative volume
        volume_window = RollingWindow[float](20)

        self._indicators[symbol] = {
            "rsi": rsi,
            "macd": macd,
            "bb": bb,
            "ema_9": ema_9,
            "ema_21": ema_21,
            "atr": atr,
            "vwap": vwap,
        }
        self._volume_windows[symbol] = volume_window

    def unregister_symbol(self, symbol: Symbol) -> None:
        """
        Remove indicators for a symbol.

        Args:
            symbol: The symbol to unregister
        """
        if symbol in self._indicators:
            del self._indicators[symbol]
        if symbol in self._volume_windows:
            del self._volume_windows[symbol]

    def is_ready(self, symbol: Symbol) -> bool:
        """
        Check if all indicators are warmed up for a symbol.

        Args:
            symbol: The symbol to check

        Returns:
            True if all indicators are ready
        """
        if symbol not in self._indicators:
            return False

        indicators = self._indicators[symbol]
        return all(ind.IsReady for ind in indicators.values() if hasattr(ind, "IsReady"))

    def update_volume(self, symbol: Symbol, volume: float) -> None:
        """
        Update volume rolling window.

        Args:
            symbol: The symbol
            volume: Current period volume
        """
        if symbol in self._volume_windows:
            self._volume_windows[symbol].Add(volume)

    def get_relative_volume(self, symbol: Symbol, current_volume: float) -> float:
        """
        Calculate relative volume vs 20-period average.

        Args:
            symbol: The symbol
            current_volume: Current period volume

        Returns:
            Relative volume ratio (current / average)
        """
        if symbol not in self._volume_windows:
            return 1.0

        window = self._volume_windows[symbol]
        if not window.IsReady:
            return 1.0

        avg_volume = sum(window) / window.Count
        if avg_volume == 0:
            return 1.0

        return current_volume / avg_volume

    def get_indicators(self, symbol: Symbol, current_price: float = 0.0) -> Optional[Indicator]:
        """
        Get current indicator values for a symbol.

        Args:
            symbol: The symbol
            current_price: Current price for calculations

        Returns:
            Indicator dataclass or None if not ready
        """
        if symbol not in self._indicators:
            return None

        if not self.is_ready(symbol):
            return None

        ind = self._indicators[symbol]
        timestamp = self._algorithm.Time

        # Get BB percent B
        bb = ind["bb"]
        bb_percent_b = 0.0
        if bb.UpperBand.Current.Value != bb.LowerBand.Current.Value:
            bb_range = bb.UpperBand.Current.Value - bb.LowerBand.Current.Value
            bb_percent_b = (current_price - bb.LowerBand.Current.Value) / bb_range

        return Indicator(
            symbol=symbol,
            timestamp=timestamp,
            rsi_14=ind["rsi"].Current.Value,
            macd_value=ind["macd"].Current.Value,
            macd_signal=ind["macd"].Signal.Current.Value,
            macd_histogram=ind["macd"].Histogram.Current.Value,
            ema_9=ind["ema_9"].Current.Value,
            ema_21=ind["ema_21"].Current.Value,
            vwap=ind["vwap"].Current.Value if ind["vwap"].IsReady else 0.0,
            atr_14=ind["atr"].Current.Value,
            bb_upper=bb.UpperBand.Current.Value,
            bb_middle=bb.MiddleBand.Current.Value,
            bb_lower=bb.LowerBand.Current.Value,
            bb_percent_b=bb_percent_b,
            relative_volume=1.0,  # Updated separately
        )

    def get_atr(self, symbol: Symbol) -> float:
        """
        Get ATR value for a symbol.

        Args:
            symbol: The symbol

        Returns:
            ATR value or 0 if not ready
        """
        if symbol not in self._indicators:
            return 0.0

        atr = self._indicators[symbol]["atr"]
        if not atr.IsReady:
            return 0.0

        return atr.Current.Value

    def get_atr_percent(self, symbol: Symbol, price: float) -> float:
        """
        Get ATR as percentage of price.

        Args:
            symbol: The symbol
            price: Current price

        Returns:
            ATR percent or 0 if not ready
        """
        if price <= 0:
            return 0.0

        atr = self.get_atr(symbol)
        return atr / price


__all__ = ["TechnicalIndicators"]
