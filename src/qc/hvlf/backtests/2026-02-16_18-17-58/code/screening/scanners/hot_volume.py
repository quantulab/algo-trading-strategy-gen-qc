"""
HotByVolume Scanner

Identifies stocks with unusual volume activity.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class HotByVolumeScanner(BaseScanner):
    """
    Scanner for unusual volume activity.

    Ranks stocks by relative volume (current vs average).
    High relative volume indicates institutional interest.
    """

    def __init__(self, algorithm, min_relative_volume: float = 2.0):
        """
        Initialize the scanner.

        Args:
            algorithm: The QCAlgorithm instance
            min_relative_volume: Minimum relative volume threshold
        """
        super().__init__(algorithm)
        self._min_relative_volume = min_relative_volume

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.HOT_BY_VOLUME

    @property
    def is_short_scanner(self) -> bool:
        return False  # Neutral scanner

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for unusual volume activity.

        Returns stocks ranked by relative volume (highest first).
        """
        results = []

        for symbol in universe:
            security = self._algorithm.Securities.get(symbol)
            if security is None or not security.HasData:
                continue

            if security.Volume <= 0:
                continue

            # Get 20-day average volume from history
            history = self._algorithm.History(symbol, 20, self._algorithm.Resolution.Daily)
            if history.empty:
                continue

            try:
                avg_volume = float(history["volume"].mean())
            except (KeyError, ValueError):
                continue

            if avg_volume <= 0:
                continue

            relative_volume = security.Volume / avg_volume

            # Filter by minimum relative volume
            if relative_volume < self._min_relative_volume:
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
                "relative_volume": relative_volume,
            })

        # Sort by relative volume descending
        results.sort(key=lambda x: x["relative_volume"], reverse=True)

        return results


__all__ = ["HotByVolumeScanner"]
