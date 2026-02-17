"""
Scanner Manager

Orchestrates multiple scanners for HVLF candidate screening.
"""

from datetime import datetime
from typing import Dict, List, Optional, TYPE_CHECKING

from AlgorithmImports import Symbol

from models.scanner import (
    ScannerDefinition,
    ScannerResult,
    ScannerType,
)

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from scanners import IScanner


class ScannerManager:
    """
    Manages and orchestrates multiple market scanners.

    Responsibilities:
    - Register and manage scanner instances
    - Execute all scanners and collect results
    - Deduplicate and rank candidates across scanners
    """

    def __init__(self, algorithm: "QCAlgorithm"):
        """
        Initialize the scanner manager.

        Args:
            algorithm: The QCAlgorithm instance
        """
        self._algorithm = algorithm
        self._scanners: Dict[str, "IScanner"] = {}
        self._definitions: Dict[str, ScannerDefinition] = {}

    def register_scanner(self, definition: ScannerDefinition, scanner: "IScanner") -> None:
        """
        Register a scanner with its definition.

        Args:
            definition: Scanner configuration
            scanner: Scanner implementation
        """
        self._scanners[definition.name] = scanner
        self._definitions[definition.name] = definition

    def unregister_scanner(self, name: str) -> None:
        """Remove a scanner by name."""
        if name in self._scanners:
            del self._scanners[name]
        if name in self._definitions:
            del self._definitions[name]

    def get_scanner(self, name: str) -> Optional["IScanner"]:
        """Get a scanner by name."""
        return self._scanners.get(name)

    def get_enabled_scanners(self) -> List[str]:
        """Get list of enabled scanner names."""
        return [
            name for name, defn in self._definitions.items()
            if defn.enabled
        ]

    def scan_all(self, universe: List[Symbol]) -> List[ScannerResult]:
        """
        Run all enabled scanners and collect results.

        Args:
            universe: List of symbols to scan

        Returns:
            Combined list of scanner results
        """
        all_results: List[ScannerResult] = []
        scan_time = self._algorithm.Time

        for name, scanner in self._scanners.items():
            definition = self._definitions[name]
            if not definition.enabled:
                continue

            try:
                # Run the scanner
                raw_results = scanner.scan(universe)

                # Convert to ScannerResult objects
                for i, result in enumerate(raw_results[:definition.max_results]):
                    scanner_result = ScannerResult(
                        symbol=result["symbol"],
                        scanner_name=name,
                        category=definition.category,
                        scanner_type=definition.scanner_type,
                        rank=i + 1,
                        percent_change=result.get("percent_change", 0.0),
                        volume=result.get("volume", 0),
                        relative_volume=result.get("relative_volume", 1.0),
                        price=result.get("price", 0.0),
                        scanned_at=scan_time,
                    )
                    all_results.append(scanner_result)

            except Exception as e:
                self._algorithm.Debug(f"Scanner {name} failed: {e}")
                continue

        return all_results

    def scan_long_candidates(self, universe: List[Symbol]) -> List[ScannerResult]:
        """
        Run only long-oriented scanners.

        Args:
            universe: List of symbols to scan

        Returns:
            Results from long scanners only
        """
        results = self.scan_all(universe)
        return [r for r in results if not r.is_short_candidate]

    def scan_short_candidates(self, universe: List[Symbol]) -> List[ScannerResult]:
        """
        Run only short-oriented scanners.

        Args:
            universe: List of symbols to scan

        Returns:
            Results from short scanners only
        """
        results = self.scan_all(universe)
        return [r for r in results if r.is_short_candidate]

    def get_scanner_counts(self) -> Dict[str, int]:
        """Get count of results per scanner from last scan."""
        # This would need to track last scan results
        return {}


__all__ = ["ScannerManager"]
