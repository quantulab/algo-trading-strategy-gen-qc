"""
TopLosers Scanner

Identifies top percent losers for short candidates.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class TopLosersScanner(BaseScanner):
    """
    Scanner for top percent losers.

    Ranks stocks by percent loss from previous close.
    Used for identifying short momentum candidates.
    """

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.TOP_LOSERS

    @property
    def is_short_scanner(self) -> bool:
        return True

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for top percent losers.

        Returns stocks ranked by percent change (most negative first).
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

            # Only include losers (negative change)
            if percent_change >= 0:
                continue

            results.append({
                "symbol": symbol,
                "price": current_price,
                "volume": security.Volume,
                "percent_change": percent_change,
                "relative_volume": 1.0,
            })

        # Sort by percent change ascending (most negative first)
        results.sort(key=lambda x: x["percent_change"])

        return results


__all__ = ["TopLosersScanner"]
