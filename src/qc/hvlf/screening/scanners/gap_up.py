"""
HighOpenGap Scanner

Identifies stocks that gapped up from previous close.
"""

from typing import Dict, List

from AlgorithmImports import Symbol

from models.scanner import ScannerType
from screening.scanners.base import BaseScanner


class HighOpenGapScanner(BaseScanner):
    """
    Scanner for gap up from previous close.

    Ranks stocks by gap percentage (open vs previous close).
    Gap ups indicate overnight catalysts and momentum.
    """

    def __init__(self, algorithm, min_gap_percent: float = 0.05):
        """
        Initialize the scanner.

        Args:
            algorithm: The QCAlgorithm instance
            min_gap_percent: Minimum gap percentage (5% default)
        """
        super().__init__(algorithm)
        self._min_gap_percent = min_gap_percent

    @property
    def scanner_type(self) -> ScannerType:
        return ScannerType.HIGH_OPEN_GAP

    @property
    def is_short_scanner(self) -> bool:
        return False

    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan for gap ups.

        Returns stocks ranked by gap percentage (highest first).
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

            # Only include positive gaps above threshold
            if gap_percent < self._min_gap_percent:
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

        # Sort by gap percentage descending
        results.sort(key=lambda x: x["gap_percent"], reverse=True)

        # Remove gap_percent from results (store in percent_change for reporting)
        for r in results:
            # Keep gap_percent in percent_change field for this scanner
            r["percent_change"] = r["gap_percent"]
            del r["gap_percent"]

        return results


__all__ = ["HighOpenGapScanner"]
