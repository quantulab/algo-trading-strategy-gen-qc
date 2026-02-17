"""
Ensemble Aggregator

Aggregates signals from multiple variants using voting strategies.
"""

from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, TYPE_CHECKING

from AlgorithmImports import Symbol

from models import AggregationMode, CapitalSplitMode, SignalDirection
from models.signal import Signal
from models.variant import EnsembleConfig

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from manager import VariantManager


@dataclass
class AggregatedSignal:
    """Result of signal aggregation across variants."""

    symbol: Symbol
    direction: SignalDirection
    confidence: float
    supporting_variants: List[str]
    dissenting_variants: List[str]
    vote_count: int
    total_variants: int
    source_signals: List[Signal]

    @property
    def agreement_ratio(self) -> float:
        """Ratio of variants agreeing on direction."""
        if self.total_variants == 0:
            return 0.0
        return self.vote_count / self.total_variants


class EnsembleAggregator:
    """
    Aggregates signals from multiple variants.

    Strategies:
    - MAJORITY: Direction with most votes wins
    - WEIGHTED: Weight by variant Sharpe ratio
    - BEST_PERFORMER: Use signal from best performing variant
    """

    def __init__(
        self,
        algorithm: "QCAlgorithm",
        config: EnsembleConfig,
        variant_manager: "VariantManager",
    ):
        """
        Initialize ensemble aggregator.

        Args:
            algorithm: The QCAlgorithm instance
            config: Ensemble configuration
            variant_manager: Variant manager for state/performance access
        """
        self._algorithm = algorithm
        self._config = config
        self._variants = variant_manager

        # Performance tracking for weighted voting
        self._variant_sharpes: Dict[str, float] = {}

    def aggregate(
        self,
        variant_signals: Dict[str, List[Signal]],
    ) -> List[AggregatedSignal]:
        """
        Aggregate signals from all variants.

        Args:
            variant_signals: Dict of variant_id -> signals

        Returns:
            List of aggregated signals
        """
        if self._config.aggregation_mode == AggregationMode.MAJORITY:
            return self._majority_vote(variant_signals)
        elif self._config.aggregation_mode == AggregationMode.WEIGHTED:
            return self._weighted_vote(variant_signals)
        elif self._config.aggregation_mode == AggregationMode.BEST_PERFORMER:
            return self._best_performer_vote(variant_signals)
        else:
            return self._majority_vote(variant_signals)

    def _majority_vote(
        self,
        variant_signals: Dict[str, List[Signal]],
    ) -> List[AggregatedSignal]:
        """
        Aggregate using majority voting.

        A signal is included if >50% of variants agree on direction.
        """
        # Group signals by symbol
        by_symbol: Dict[Symbol, Dict[str, Signal]] = {}

        for variant_id, signals in variant_signals.items():
            for signal in signals:
                if signal.symbol not in by_symbol:
                    by_symbol[signal.symbol] = {}
                by_symbol[signal.symbol][variant_id] = signal

        # Vote on each symbol
        results = []
        total_variants = len(variant_signals)

        for symbol, signals_by_variant in by_symbol.items():
            # Count directions
            direction_votes: Counter = Counter()
            for signal in signals_by_variant.values():
                direction_votes[signal.direction] += 1

            # Get winning direction
            if not direction_votes:
                continue

            winning_direction, vote_count = direction_votes.most_common(1)[0]

            # Require majority
            if vote_count <= total_variants / 2:
                continue

            # Build aggregated signal
            supporting = [
                vid for vid, sig in signals_by_variant.items()
                if sig.direction == winning_direction
            ]
            dissenting = [
                vid for vid, sig in signals_by_variant.items()
                if sig.direction != winning_direction
            ]

            # Average confidence of supporting signals
            supporting_signals = [
                signals_by_variant[vid] for vid in supporting
            ]
            avg_confidence = sum(s.confidence for s in supporting_signals) / len(supporting_signals)

            results.append(AggregatedSignal(
                symbol=symbol,
                direction=winning_direction,
                confidence=avg_confidence,
                supporting_variants=supporting,
                dissenting_variants=dissenting,
                vote_count=vote_count,
                total_variants=total_variants,
                source_signals=supporting_signals,
            ))

        return results

    def _weighted_vote(
        self,
        variant_signals: Dict[str, List[Signal]],
    ) -> List[AggregatedSignal]:
        """
        Aggregate using Sharpe-weighted voting.

        Signals are weighted by variant Sharpe ratio.
        """
        # Get current Sharpe ratios
        sharpes = self._get_variant_sharpes()

        # Group signals by symbol
        by_symbol: Dict[Symbol, Dict[str, Signal]] = {}

        for variant_id, signals in variant_signals.items():
            for signal in signals:
                if signal.symbol not in by_symbol:
                    by_symbol[signal.symbol] = {}
                by_symbol[signal.symbol][variant_id] = signal

        results = []
        total_variants = len(variant_signals)

        for symbol, signals_by_variant in by_symbol.items():
            # Calculate weighted votes
            long_weight = 0.0
            short_weight = 0.0

            for variant_id, signal in signals_by_variant.items():
                weight = max(0.1, sharpes.get(variant_id, 0.5))  # Min weight 0.1

                if signal.direction == SignalDirection.BUY:
                    long_weight += weight * signal.confidence
                elif signal.direction == SignalDirection.SELL:
                    short_weight += weight * signal.confidence

            # Determine winner
            if long_weight > short_weight and long_weight > 0.5:
                winning_direction = SignalDirection.BUY
                confidence = long_weight / (long_weight + short_weight)
            elif short_weight > long_weight and short_weight > 0.5:
                winning_direction = SignalDirection.SELL
                confidence = short_weight / (long_weight + short_weight)
            else:
                continue

            # Build lists
            supporting = [
                vid for vid, sig in signals_by_variant.items()
                if sig.direction == winning_direction
            ]
            dissenting = [
                vid for vid, sig in signals_by_variant.items()
                if sig.direction != winning_direction
            ]

            supporting_signals = [signals_by_variant[vid] for vid in supporting]

            results.append(AggregatedSignal(
                symbol=symbol,
                direction=winning_direction,
                confidence=confidence,
                supporting_variants=supporting,
                dissenting_variants=dissenting,
                vote_count=len(supporting),
                total_variants=total_variants,
                source_signals=supporting_signals,
            ))

        return results

    def _best_performer_vote(
        self,
        variant_signals: Dict[str, List[Signal]],
    ) -> List[AggregatedSignal]:
        """
        Use signals from best performing variant only.
        """
        # Find best performer
        sharpes = self._get_variant_sharpes()
        best_variant = max(sharpes.keys(), key=lambda v: sharpes.get(v, 0))

        if best_variant not in variant_signals:
            return []

        # Convert signals from best variant
        results = []
        best_signals = variant_signals[best_variant]
        total_variants = len(variant_signals)

        for signal in best_signals:
            results.append(AggregatedSignal(
                symbol=signal.symbol,
                direction=signal.direction,
                confidence=signal.confidence,
                supporting_variants=[best_variant],
                dissenting_variants=[
                    vid for vid in variant_signals.keys()
                    if vid != best_variant
                ],
                vote_count=1,
                total_variants=total_variants,
                source_signals=[signal],
            ))

        return results

    def _get_variant_sharpes(self) -> Dict[str, float]:
        """Get current Sharpe ratios for all variants."""
        if self._variant_sharpes:
            return self._variant_sharpes

        # Calculate from variant states
        sharpes = {}
        for variant_id in self._variants.get_all_variants():
            state = self._variants.get_variant_state(variant_id)
            if state and state.trade_count > 0:
                # Simple Sharpe approximation
                if state.trade_count > 5:
                    sharpes[variant_id] = state.win_rate * 2 - 1  # Simple proxy
                else:
                    sharpes[variant_id] = 0.5  # Default
            else:
                sharpes[variant_id] = 0.5

        self._variant_sharpes = sharpes
        return sharpes

    def update_sharpe(self, variant_id: str, sharpe: float) -> None:
        """Update Sharpe ratio for a variant."""
        self._variant_sharpes[variant_id] = sharpe

    def allocate_capital(
        self,
        total_capital: float,
        variant_signals: Dict[str, List[Signal]],
    ) -> Dict[str, float]:
        """
        Allocate capital across variants.

        Args:
            total_capital: Total available capital
            variant_signals: Signals by variant

        Returns:
            Dict of variant_id -> allocated capital
        """
        active_variants = [
            vid for vid in variant_signals.keys()
            if variant_signals[vid]  # Has signals
        ]

        if not active_variants:
            return {}

        allocations = {}

        if self._config.capital_split_mode == CapitalSplitMode.SINGLE:
            # All capital to best performer
            sharpes = self._get_variant_sharpes()
            best = max(active_variants, key=lambda v: sharpes.get(v, 0))
            allocations[best] = total_capital

        elif self._config.capital_split_mode == CapitalSplitMode.EQUAL:
            # Equal split
            per_variant = total_capital / len(active_variants)
            for vid in active_variants:
                allocations[vid] = per_variant

        elif self._config.capital_split_mode == CapitalSplitMode.PROPORTIONAL:
            # Proportional to Sharpe
            sharpes = self._get_variant_sharpes()
            total_sharpe = sum(max(0.1, sharpes.get(v, 0.5)) for v in active_variants)

            for vid in active_variants:
                weight = max(0.1, sharpes.get(vid, 0.5)) / total_sharpe
                allocations[vid] = total_capital * weight

        # Apply max exposure constraint
        max_per_variant = total_capital * self._config.max_total_exposure / len(active_variants)
        for vid in allocations:
            allocations[vid] = min(allocations[vid], max_per_variant)

        return allocations

    def check_aggregate_exposure(
        self,
        current_exposure: float,
        portfolio_value: float,
    ) -> bool:
        """
        Check if aggregate exposure is within limits.

        Args:
            current_exposure: Current total exposure
            portfolio_value: Total portfolio value

        Returns:
            True if within limits
        """
        if portfolio_value <= 0:
            return False

        exposure_pct = current_exposure / portfolio_value
        return exposure_pct < self._config.max_total_exposure


__all__ = ["EnsembleAggregator", "AggregatedSignal"]
