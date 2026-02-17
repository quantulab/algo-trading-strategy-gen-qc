"""
MostActive Scanner

Identifies most active stocks by volume.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class MostActiveScanner(BaseScanner):
    """
    Scanner for most active stocks by volume.

    Ranks stocks by absolute trading volume.
    Can indicate both long and short opportunities.
    """

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.MOST_ACTIVE

    @property
    def is_short_scanner(self) -> bool:
        return False  # Neutral scanner

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for most active stocks by volume.

        Returns stocks ranked by volume (highest first).
        """
        results = []

        for symbol in universe:
            security = self._algorithm.Securities.get(symbol)
            if security is None or not security.HasData:
                continue

            if security.Volume <= 0:
                continue

            # Calculate percent change for reference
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
            })

        # Sort by volume descending
        results.sort(key=lambda x: x["volume"], reverse=True)

        return results


__all__ = ["MostActiveScanner"]
