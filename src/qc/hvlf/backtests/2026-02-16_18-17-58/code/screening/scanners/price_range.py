"""
HotByPriceRange Scanner

Identifies stocks with expanding price ranges.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class HotByPriceRangeScanner(BaseScanner):
    """
    Scanner for price range expansion.

    Ranks stocks by today's range vs average range.
    High range expansion indicates volatility breakout.
    """

    def __init__(self, algorithm, min_range_expansion: float = 1.5):
        """
        Initialize the scanner.

        Args:
            algorithm: The QCAlgorithm instance
            min_range_expansion: Minimum range expansion ratio
        """
        super().__init__(algorithm)
        self._min_range_expansion = min_range_expansion

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.HOT_BY_PRICE_RANGE

    @property
    def is_short_scanner(self) -> bool:
        return False  # Neutral scanner

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for price range expansion.

        Returns stocks ranked by range expansion (highest first).
        """
        results = []

        for symbol in universe:
            security = self._algorithm.Securities.get(symbol)
            if security is None or not security.HasData:
                continue

            # Calculate today's range
            today_range = security.High - security.Low
            if today_range <= 0 or security.Low <= 0:
                continue

            today_range_pct = today_range / security.Low

            # Get 20-day average range from history
            history = self._algorithm.History(symbol, 20, self._algorithm.Resolution.Daily)
            if history.empty:
                continue

            try:
                avg_range = float((history["high"] - history["low"]).mean())
                avg_low = float(history["low"].mean())
                if avg_low > 0:
                    avg_range_pct = avg_range / avg_low
                else:
                    continue
            except (KeyError, ValueError):
                continue

            if avg_range_pct <= 0:
                continue

            range_expansion = today_range_pct / avg_range_pct

            # Filter by minimum expansion
            if range_expansion < self._min_range_expansion:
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
                "relative_volume": 1.0,
                "range_expansion": range_expansion,
            })

        # Sort by range expansion descending
        results.sort(key=lambda x: x["range_expansion"], reverse=True)

        # Remove range_expansion from results
        for r in results:
            del r["range_expansion"]

        return results


__all__ = ["HotByPriceRangeScanner"]
