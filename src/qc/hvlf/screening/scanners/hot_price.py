"""
HotByPrice Scanner

Identifies stocks with unusual price movement.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class HotByPriceScanner(BaseScanner):
    """
    Scanner for unusual price movement.

    Ranks stocks by absolute price change magnitude.
    Captures both big gainers and big losers.
    """

    def __init__(self, algorithm, min_percent_change: float = 0.05):
        """
        Initialize the scanner.

        Args:
            algorithm: The QCAlgorithm instance
            min_percent_change: Minimum absolute percent change threshold
        """
        super().__init__(algorithm)
        self._min_percent_change = min_percent_change

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.HOT_BY_PRICE

    @property
    def is_short_scanner(self) -> bool:
        return False  # Neutral scanner

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for unusual price movement.

        Returns stocks ranked by absolute percent change (highest first).
        """
        results = []

        for symbol in universe:
            security = self._algorithm.Securities.get(symbol)
            if security is None or not security.HasData:
                continue

            if security.Open <= 0:
                continue

            percent_change = (security.Price - security.Open) / security.Open
            abs_change = abs(percent_change)

            # Filter by minimum absolute change
            if abs_change < self._min_percent_change:
                continue

            results.append({
                "symbol": symbol,
                "price": security.Price,
                "volume": security.Volume,
                "percent_change": percent_change,
                "relative_volume": 1.0,
                "abs_change": abs_change,
            })

        # Sort by absolute change descending
        results.sort(key=lambda x: x["abs_change"], reverse=True)

        # Remove abs_change from results
        for r in results:
            del r["abs_change"]

        return results


__all__ = ["HotByPriceScanner"]
