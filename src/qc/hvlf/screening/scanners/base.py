"""
Base Scanner

Abstract base class for all scanner implementations.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, TYPE_CHECKING

from AlgorithmImports import Symbol

from models.scanner import ScannerType

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm


class BaseScanner(ABC):
    """
    Abstract base class for market scanners.

    Subclasses must implement:
    - scanner_type property
    - is_short_scanner property
    - scan() method
    """

    def __init__(self, algorithm: "QCAlgorithm"):
        """
        Initialize the scanner.

        Args:
            algorithm: The QCAlgorithm instance
        """
        self._algorithm = algorithm

    @property
    @abstractmethod
    def scanner_type(self) -> ScannerType:
        """Return the scanner type identifier."""
        ...

    @property
    @abstractmethod
    def is_short_scanner(self) -> bool:
        """Return True if this scanner identifies short candidates."""
        ...

    @abstractmethod
    def scan(self, universe: List[Symbol]) -> List[Dict]:
        """
        Scan the universe and return ranked results.

        Args:
            universe: List of symbols to scan

        Returns:
            List of dicts with keys: symbol, rank, percent_change, volume, relative_volume, price
        """
        ...

    def _get_security_data(self, symbol: Symbol) -> Dict:
        """
        Get basic security data for a symbol.

        Args:
            symbol: The symbol to get data for

        Returns:
            Dict with price, volume, previous_close data
        """
        security = self._algorithm.Securities.get(symbol)
        if security is None or not security.HasData:
            return {}

        return {
            "symbol": symbol,
            "price": security.Price,
            "volume": security.Volume,
            "open": security.Open,
            "high": security.High,
            "low": security.Low,
            "close": security.Close,
        }


__all__ = ["BaseScanner"]
