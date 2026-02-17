"""
Candidate Model

Represents an HVLF stock candidate identified by the screener.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Set

from AlgorithmImports import Symbol

from models.scanner import ScannerResult, ScannerType


@dataclass
class Candidate:
    """HVLF stock candidate from screening."""

    symbol: Symbol
    price: float
    float_shares: int
    volume: int
    avg_volume: int
    relative_volume: float
    atr: float
    atr_percent: float
    market_cap: float
    screened_at: datetime

    # Scanner tracking
    scanner_sources: List[ScannerResult] = field(default_factory=list)
    percent_change: float = 0.0
    gap_percent: Optional[float] = None

    @property
    def float_rotation(self) -> float:
        """Volume as multiple of float."""
        return self.volume / self.float_shares if self.float_shares > 0 else 0.0

    @property
    def scanner_count(self) -> int:
        """Number of scanners that identified this candidate."""
        return len(self.scanner_sources)

    @property
    def best_scanner_rank(self) -> int:
        """Best rank across all scanners (lower is better)."""
        if not self.scanner_sources:
            return 999
        return min(s.rank for s in self.scanner_sources)

    @property
    def scanner_types(self) -> Set[ScannerType]:
        """Set of scanner types that found this candidate."""
        return {s.scanner_type for s in self.scanner_sources}

    @property
    def is_multi_scanner(self) -> bool:
        """Candidate was found by multiple scanners (higher confidence)."""
        return self.scanner_count >= 2

    @property
    def is_valid(self) -> bool:
        """Meets HVLF criteria."""
        return (
            self.float_shares < 20_000_000
            and self.avg_volume > 500_000
            and self.atr_percent > 0.05
            and 1.0 <= self.price <= 20.0
        )

    @property
    def is_long_candidate(self) -> bool:
        """Check if any scanner source is a long scanner."""
        return any(not s.is_short_candidate for s in self.scanner_sources)

    @property
    def is_short_candidate(self) -> bool:
        """Check if any scanner source is a short scanner."""
        return any(s.is_short_candidate for s in self.scanner_sources)

    @property
    def confidence_boost(self) -> float:
        """
        Calculate confidence boost based on multi-scanner confirmation.

        Returns:
            1.0 for single scanner
            1.1 for 2 scanners
            1.2 for 3+ scanners
        """
        if self.scanner_count >= 3:
            return 1.2
        elif self.scanner_count == 2:
            return 1.1
        return 1.0

    def add_scanner_result(self, result: ScannerResult) -> None:
        """Add a scanner result to this candidate."""
        self.scanner_sources.append(result)

    def __hash__(self) -> int:
        """Allow use in sets/dicts by symbol."""
        return hash(self.symbol)

    def __eq__(self, other: object) -> bool:
        """Compare by symbol."""
        if isinstance(other, Candidate):
            return self.symbol == other.symbol
        return False


__all__ = ["Candidate"]
