"""
LowOpenGap Scanner

Identifies stocks that gapped down from previous close for short candidates.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class LowOpenGapScanner(BaseScanner):
    """
    Scanner for gap down from previous close.

    Ranks stocks by gap percentage (open vs previous close).
    Gap downs indicate overnight negative catalysts - short opportunities.
    """

    def __init__(self, algorithm, min_gap_percent: float = 0.05):
        """
        Initialize the scanner.

        Args:
            algorithm: The QCAlgorithm instance
            min_gap_percent: Minimum gap percentage (5% default, absolute)
        """
        super().__init__(algorithm)
        self._min_gap_percent = min_gap_percent

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.LOW_OPEN_GAP

    @property
    def is_short_scanner(self) -> bool:
        return True

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for gap downs.

        Returns stocks ranked by gap percentage (most negative first).
        """
        results = []

        for symbol in universe:
            security = self._algorithm.Securities.get(symbol)
            if security is None or not security.HasData:
                continue

            # Get previous close from history
            history = self._algorithm.History(symbol, 2, self._algorithm.Resolution.Daily)
            if history.empty or len(history) < 2:
                continue

            try:
                previous_close = float(history["close"].iloc[-2])
            except (IndexError, KeyError):
                continue

            if previous_close <= 0:
                continue

            gap_percent = (security.Open - previous_close) / previous_close

            # Only include negative gaps below threshold (e.g., < -5%)
            if gap_percent > -self._min_gap_percent:
                continue

            # Calculate current percent change from open
            if security.Open > 0:
                change_from_open = (security.Price - security.Open) / security.Open
            else:
                change_from_open = 0.0

            results.append({
                "symbol": symbol,
                "price": security.Price,
                "volume": security.Volume,
                "percent_change": change_from_open,
                "relative_volume": 1.0,
                "gap_percent": gap_percent,
            })

        # Sort by gap percentage ascending (most negative first)
        results.sort(key=lambda x: x["gap_percent"])

        # Keep gap_percent in percent_change field for this scanner
        for r in results:
            r["percent_change"] = r["gap_percent"]
            del r["gap_percent"]

        return results


__all__ = ["LowOpenGapScanner"]
