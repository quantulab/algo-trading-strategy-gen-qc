"""Scanner implementations for HVLF candidate screening."""

from typing import List, Protocol
from AlgorithmImports import Symbol


class IScanner(Protocol):
    """Interface for market scanners."""

    @property
    def scanner_type(self) -> str:
        """Return the scanner type identifier."""
        ...

    @property
    def is_short_scanner(self) -> bool:
        """Return True if this scanner identifies short candidates."""
        ...

    def scan(self, universe: List[Symbol]) -> List[dict]:
        """
        Scan the universe and return ranked results.

        Returns:
            List of dicts with keys: symbol, rank, percent_change, volume, relative_volume
        """
        ...


__all__ = ["IScanner"]
