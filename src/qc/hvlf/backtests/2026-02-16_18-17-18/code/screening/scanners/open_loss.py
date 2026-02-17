"""
LossSinceOpen Scanner

Identifies top losers since market open for short candidates.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class LossSinceOpenScanner(BaseScanner):
    """
    Scanner for losers since market open.

    Ranks stocks by percent loss from today's open.
    Used for identifying short momentum candidates.
    """

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.LOSS_SINCE_OPEN

    @property
    def is_short_scanner(self) -> bool:
        return True

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for losers since open.

        Returns stocks ranked by loss from open (most negative first).
        """
        results = []

        for symbol in universe:
            security = self._algorithm.Securities.get(symbol)
            if security is None or not security.HasData:
                continue

            if security.Open <= 0:
                continue

            percent_change = (security.Price - security.Open) / security.Open

            # Only include losers
            if percent_change >= 0:
                continue

            results.append({
                "symbol": symbol,
                "price": security.Price,
                "volume": security.Volume,
                "percent_change": percent_change,
                "relative_volume": 1.0,
            })

        # Sort by percent change ascending (most negative first)
        results.sort(key=lambda x: x["percent_change"])

        return results


__all__ = ["LossSinceOpenScanner"]
