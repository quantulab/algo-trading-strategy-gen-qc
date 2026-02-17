"""
TopVolumeRate Scanner

Identifies stocks with highest volume rate of change.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class TopVolumeRateScanner(BaseScanner):
    """
    Scanner for highest volume rate of change.

    Ranks stocks by volume acceleration (current rate vs recent rate).
    High volume rate indicates surging interest.
    """

    def __init__(self, algorithm, min_volume_rate: float = 2.0):
        """
        Initialize the scanner.

        Args:
            algorithm: The QCAlgorithm instance
            min_volume_rate: Minimum volume rate multiplier
        """
        super().__init__(algorithm)
        self._min_volume_rate = min_volume_rate

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.TOP_VOLUME_RATE

    @property
    def is_short_scanner(self) -> bool:
        return False  # Neutral scanner

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for highest volume rate of change.

        Returns stocks ranked by volume rate (highest first).
        """
        results = []
        algo = self._algorithm

        # Get current time info
        current_time = algo.Time
        minutes_since_open = (current_time.hour - 9) * 60 + (current_time.minute - 30)
        if minutes_since_open <= 0:
            minutes_since_open = 1

        for symbol in universe:
            security = algo.Securities.get(symbol)
            if security is None or not security.HasData:
                continue

            if security.Volume <= 0:
                continue

            # Get 5-day average volume from history
            history = algo.History(symbol, 5, algo.Resolution.Daily)
            if history.empty:
                continue

            try:
                avg_daily_volume = float(history["volume"].mean())
            except (KeyError, ValueError):
                continue

            if avg_daily_volume <= 0:
                continue

            # Calculate expected volume by this time of day
            # Assume 6.5 hours = 390 minutes in trading day
            expected_volume = avg_daily_volume * (minutes_since_open / 390)

            if expected_volume <= 0:
                continue

            volume_rate = security.Volume / expected_volume

            # Filter by minimum volume rate
            if volume_rate < self._min_volume_rate:
                continue

            # Calculate percent change
            if security.Open > 0:
                percent_change = (security.Price - security.Open) / security.Open
            else:
                percent_change = 0.0

            results.append({
                "symbol": symbol,
                "price": security.Price,
                "volume": security.Volume,
                "percent_change": percent_change,
                "relative_volume": volume_rate,
            })

        # Sort by volume rate descending
        results.sort(key=lambda x: x["relative_volume"], reverse=True)

        return results


__all__ = ["TopVolumeRateScanner"]
