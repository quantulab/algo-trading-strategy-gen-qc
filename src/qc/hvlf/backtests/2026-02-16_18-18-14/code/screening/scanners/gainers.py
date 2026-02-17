"""
TopGainers Scanner

Identifies top percent gainers for long candidates.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class TopGainersScanner(BaseScanner):
    """
    Scanner for top percent gainers.

    Ranks stocks by percent gain from previous close.
    Used for identifying long momentum candidates.
    """

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.TOP_GAINERS

    @property
    def is_short_scanner(self) -> bool:
        return False

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for top percent gainers.

        Returns stocks ranked by percent change (highest first).
        """
        results = []

        for symbol in universe:
            security = self._algorithm.Securities.get(symbol)
            if security is None or not security.HasData:
                continue

            # Get previous close from history if available
            history = self._algorithm.History(symbol, 2, self._algorithm.Resolution.Daily)
            if history.empty:
                continue

            try:
                previous_close = float(history["close"].iloc[-2]) if len(history) >= 2 else security.Open
            except (IndexError, KeyError):
                previous_close = security.Open

            if previous_close <= 0:
                continue

            current_price = security.Price
            percent_change = (current_price - previous_close) / previous_close

            # Only include gainers (positive change)
            if percent_change <= 0:
                continue

            results.append({
                "symbol": symbol,
                "price": current_price,
                "volume": security.Volume,
                "percent_change": percent_change,
                "relative_volume": 1.0,  # Will be calculated by screener
            })

        # Sort by percent change descending
        results.sort(key=lambda x: x["percent_change"], reverse=True)

        return results


__all__ = ["TopGainersScanner"]
