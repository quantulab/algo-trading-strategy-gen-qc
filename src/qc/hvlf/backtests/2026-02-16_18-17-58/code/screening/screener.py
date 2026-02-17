"""
HVLF Screener

Main screener class that combines multiple scanners to identify HVLF candidates.
"""

from datetime import datetime
from typing import Dict, List, Optional, Set, TYPE_CHECKING

from AlgorithmImports import Symbol

from models.candidate import Candidate
from models.scanner import (
    ScannerCategory,
    ScannerDefinition,
    ScannerResult,
    ScannerType,
)
from screening.criteria import (
    MAX_CANDIDATES,
    MIN_ATR_PERCENT,
    MIN_AVG_VOLUME,
    MAX_FLOAT_SHARES,
    MIN_PRICE,
    MAX_PRICE,
    MULTI_SCANNER_BOOST_2,
    MULTI_SCANNER_BOOST_3,
    MULTI_SCANNER_THRESHOLD,
)
from screening.scanner_manager import ScannerManager
from screening.scanners.base import BaseScanner
from screening.scanners.gainers import TopGainersScanner
from screening.scanners.losers import TopLosersScanner
from screening.scanners.active import MostActiveScanner
from screening.scanners.hot_volume import HotByVolumeScanner
from screening.scanners.hot_price import HotByPriceScanner
from screening.scanners.price_range import HotByPriceRangeScanner
from screening.scanners.volume_rate import TopVolumeRateScanner
from screening.scanners.open_gain import GainSinceOpenScanner
from screening.scanners.open_loss import LossSinceOpenScanner
from screening.scanners.gap_up import HighOpenGapScanner
from screening.scanners.gap_down import LowOpenGapScanner

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from config import FeatureFlags
    from indicators.technical import TechnicalIndicators


class HVLFScreener:
    """
    HVLF Stock Screener.

    Combines multiple scanner types to identify High Volatility Low Float
    candidates for both long and short opportunities.
    """

    def __init__(
        self,
        algorithm: "QCAlgorithm",
        flags: "FeatureFlags" = None,
        technical_indicators: Optional["TechnicalIndicators"] = None,
    ):
        """
        Initialize the HVLF screener.

        Args:
            algorithm: The QCAlgorithm instance
            flags: Feature flags configuration
            technical_indicators: Technical indicators manager (optional)
        """
        self._algorithm = algorithm
        self._flags = flags
        self._technical = technical_indicators
        self._scanner_manager = ScannerManager(algorithm)

        # Initialize with default HVLF scanners
        self._setup_default_scanners()

        # Tracking
        self._last_screen_time: Optional[datetime] = None
        self._last_long_candidates: List[Candidate] = []
        self._last_short_candidates: List[Candidate] = []

    def _setup_default_scanners(self) -> None:
        """Set up the default HVLF scanner configuration."""
        algo = self._algorithm

        # Define scanner instances
        scanner_classes = {
            ScannerType.TOP_GAINERS: TopGainersScanner(algo),
            ScannerType.TOP_LOSERS: TopLosersScanner(algo),
            ScannerType.MOST_ACTIVE: MostActiveScanner(algo),
            ScannerType.HOT_BY_VOLUME: HotByVolumeScanner(algo),
            ScannerType.HOT_BY_PRICE: HotByPriceScanner(algo),
            ScannerType.HOT_BY_PRICE_RANGE: HotByPriceRangeScanner(algo),
            ScannerType.TOP_VOLUME_RATE: TopVolumeRateScanner(algo),
            ScannerType.GAIN_SINCE_OPEN: GainSinceOpenScanner(algo),
            ScannerType.LOSS_SINCE_OPEN: LossSinceOpenScanner(algo),
            ScannerType.HIGH_OPEN_GAP: HighOpenGapScanner(algo),
            ScannerType.LOW_OPEN_GAP: LowOpenGapScanner(algo),
        }

        # Register scanners for HVLF categories
        for definition in ScannerDefinition.get_hvlf_scanners():
            scanner = scanner_classes.get(definition.scanner_type)
            if scanner:
                self._scanner_manager.register_scanner(definition, scanner)

    def screen(self, universe: List[Symbol]) -> tuple[List[Candidate], List[Candidate]]:
        """
        Screen the universe for HVLF candidates.

        Args:
            universe: List of symbols to screen

        Returns:
            Tuple of (long_candidates, short_candidates)
        """
        self._last_screen_time = self._algorithm.Time

        # Run all scanners
        all_results = self._scanner_manager.scan_all(universe)

        # Group results by symbol
        symbol_results: Dict[Symbol, List[ScannerResult]] = {}
        for result in all_results:
            if result.symbol not in symbol_results:
                symbol_results[result.symbol] = []
            symbol_results[result.symbol].append(result)

        # Build candidates
        long_candidates: List[Candidate] = []
        short_candidates: List[Candidate] = []

        for symbol, results in symbol_results.items():
            candidate = self._build_candidate(symbol, results)
            if candidate is None:
                continue

            if not candidate.is_valid:
                continue

            # Separate into long and short lists
            if candidate.is_long_candidate:
                long_candidates.append(candidate)

            if candidate.is_short_candidate:
                short_candidates.append(candidate)

        # Rank and limit candidates
        long_candidates = self._rank_candidates(long_candidates)[:MAX_CANDIDATES]
        short_candidates = self._rank_candidates(short_candidates)[:MAX_CANDIDATES]

        self._last_long_candidates = long_candidates
        self._last_short_candidates = short_candidates

        self._log_screening_results(long_candidates, short_candidates)

        return long_candidates, short_candidates

    def _build_candidate(
        self, symbol: Symbol, results: List[ScannerResult]
    ) -> Optional[Candidate]:
        """
        Build a Candidate from scanner results.

        Args:
            symbol: The symbol
            results: List of scanner results for this symbol

        Returns:
            Candidate or None if data unavailable
        """
        security = self._algorithm.Securities.get(symbol)
        if security is None or not security.HasData:
            return None

        # Get fundamental data for float estimation
        float_shares = self._estimate_float(symbol)
        if float_shares <= 0:
            float_shares = 10_000_000  # Default assumption

        # Get average volume
        avg_volume = self._get_avg_volume(symbol)

        # Calculate relative volume
        relative_volume = security.Volume / avg_volume if avg_volume > 0 else 1.0

        # Get ATR
        atr = 0.0
        atr_percent = 0.0
        if self._technical:
            atr = self._technical.get_atr(symbol)
            atr_percent = self._technical.get_atr_percent(symbol, security.Price)
        else:
            # Estimate ATR from recent price range
            atr_percent = self._estimate_atr_percent(symbol)
            atr = atr_percent * security.Price

        # Get percent change from first result
        percent_change = results[0].percent_change if results else 0.0

        # Calculate gap percent if applicable
        gap_percent = None
        for r in results:
            if r.scanner_type in {ScannerType.HIGH_OPEN_GAP, ScannerType.LOW_OPEN_GAP}:
                gap_percent = r.percent_change
                break

        candidate = Candidate(
            symbol=symbol,
            price=security.Price,
            float_shares=float_shares,
            volume=security.Volume,
            avg_volume=avg_volume,
            relative_volume=relative_volume,
            atr=atr,
            atr_percent=atr_percent,
            market_cap=security.Price * float_shares,
            screened_at=self._algorithm.Time,
            scanner_sources=results,
            percent_change=percent_change,
            gap_percent=gap_percent,
        )

        return candidate

    def _estimate_float(self, symbol: Symbol) -> int:
        """Estimate float shares from fundamental data."""
        try:
            security = self._algorithm.Securities.get(symbol)
            if security is None:
                return 0

            # Try to get from fundamentals
            if hasattr(security, "Fundamentals") and security.Fundamentals:
                fundamentals = security.Fundamentals
                if hasattr(fundamentals, "CompanyProfile"):
                    shares_out = fundamentals.CompanyProfile.SharesOutstanding
                    inst_pct = fundamentals.SecurityReference.InstitutionalOwnedSharesPercent or 0
                    return int(shares_out * (1 - inst_pct))
        except Exception:
            pass

        return 0

    def _get_avg_volume(self, symbol: Symbol) -> int:
        """Get 20-day average volume."""
        try:
            history = self._algorithm.History(symbol, 20, self._algorithm.Resolution.Daily)
            if not history.empty:
                return int(history["volume"].mean())
        except Exception:
            pass

        return 500_000  # Default

    def _estimate_atr_percent(self, symbol: Symbol) -> float:
        """Estimate ATR percent from recent price range."""
        try:
            history = self._algorithm.History(symbol, 14, self._algorithm.Resolution.Daily)
            if history.empty:
                return 0.05

            # Simple ATR approximation
            ranges = history["high"] - history["low"]
            avg_range = float(ranges.mean())
            avg_close = float(history["close"].mean())

            if avg_close > 0:
                return avg_range / avg_close

        except Exception:
            pass

        return 0.05  # Default 5%

    def _rank_candidates(self, candidates: List[Candidate]) -> List[Candidate]:
        """
        Rank candidates by composite score.

        Scoring factors:
        - Multi-scanner confirmation
        - Best scanner rank
        - Relative volume
        - ATR percent
        """
        scored = []
        for c in candidates:
            # Multi-scanner boost
            scanner_boost = c.confidence_boost

            # Rank score (lower is better, invert)
            rank_score = 1.0 / c.best_scanner_rank if c.best_scanner_rank > 0 else 0

            # Volume score (capped at 5x)
            volume_score = min(c.relative_volume / 5.0, 1.0)

            # ATR score (normalized to 0-1, higher is better for HVLF)
            atr_score = min(c.atr_percent / 0.20, 1.0)  # Cap at 20%

            # Composite score
            composite = (
                scanner_boost * 0.3 +
                rank_score * 0.3 +
                volume_score * 0.2 +
                atr_score * 0.2
            )

            scored.append((composite, c))

        # Sort by composite score descending
        scored.sort(key=lambda x: x[0], reverse=True)

        return [c for _, c in scored]

    def _log_screening_results(
        self, long_candidates: List[Candidate], short_candidates: List[Candidate]
    ) -> None:
        """Log screening results summary."""
        self._algorithm.Debug(
            f"Screening @ {self._last_screen_time}: "
            f"{len(long_candidates)} long candidates, "
            f"{len(short_candidates)} short candidates"
        )

        # Log top 3 long candidates
        for i, c in enumerate(long_candidates[:3]):
            self._algorithm.Debug(
                f"  Long #{i+1}: {c.symbol} "
                f"({c.scanner_count} scanners, {c.percent_change:.1%} change, "
                f"{c.relative_volume:.1f}x vol)"
            )

        # Log top 3 short candidates
        for i, c in enumerate(short_candidates[:3]):
            self._algorithm.Debug(
                f"  Short #{i+1}: {c.symbol} "
                f"({c.scanner_count} scanners, {c.percent_change:.1%} change, "
                f"{c.relative_volume:.1f}x vol)"
            )

    @property
    def last_long_candidates(self) -> List[Candidate]:
        """Get last screening's long candidates."""
        return self._last_long_candidates

    @property
    def last_short_candidates(self) -> List[Candidate]:
        """Get last screening's short candidates."""
        return self._last_short_candidates


def get_hvlf_scanners() -> List[ScannerDefinition]:
    """
    Get the default HVLF scanner configuration.

    Returns:
        List of scanner definitions optimized for HVLF trading
    """
    return ScannerDefinition.get_hvlf_scanners()


__all__ = ["HVLFScreener", "get_hvlf_scanners"]
