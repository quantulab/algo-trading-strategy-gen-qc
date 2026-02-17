"""
GainSinceOpen Scanner

Identifies top gainers since market open.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class GainSinceOpenScanner(BaseScanner):
    """
    Scanner for gainers since market open.

    Ranks stocks by percent gain from today's open.
    More responsive than close-to-close for intraday momentum.
    """

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.GAIN_SINCE_OPEN

    @property
    def is_short_scanner(self) -> bool:
        return False

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for gainers since open.

        Returns stocks ranked by gain from open (highest first).
        """
        results = []

        for symbol in universe:
            security = self._algorithm.Securities.get(symbol)
            if security is None or not security.HasData:
                continue

            if security.Open <= 0:
                continue

            percent_change = (security.Price - security.Open) / security.Open

            # Only include gainers
            if percent_change <= 0:
                continue

            results.append({
                "symbol": symbol,
                "price": security.Price,
                "volume": security.Volume,
                "percent_change": percent_change,
                "relative_volume": 1.0,
            })

        # Sort by percent change descending
        results.sort(key=lambda x: x["percent_change"], reverse=True)

        return results


__all__ = ["GainSinceOpenScanner"]
