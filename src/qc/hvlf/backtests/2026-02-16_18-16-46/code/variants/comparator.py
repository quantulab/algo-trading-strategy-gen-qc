"""
Variant Comparator

Compares performance across strategy variants.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, TYPE_CHECKING

from models.variant import VariantConfig, VariantState, VariantComparison
from models.metrics import PerformanceMetrics, MetricsCalculator

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from manager import VariantManager


class VariantComparator:
    """
    Compares performance metrics across strategy variants.

    Produces rankings by:
    - Sharpe ratio
    - Total return
    - Max drawdown
    - Win rate

    Generates recommendations based on risk-adjusted performance.
    """

    def __init__(
        self,
        algorithm: "QCAlgorithm",
        variant_manager: "VariantManager",
        initial_equity: float = 100000.0,
    ):
        """
        Initialize comparator.

        Args:
            algorithm: The QCAlgorithm instance
            variant_manager: Variant manager
            initial_equity: Starting equity for calculations
        """
        self._algorithm = algorithm
        self._variants = variant_manager
        self._initial_equity = initial_equity

        # Metrics calculators per variant
        self._calculators: Dict[str, MetricsCalculator] = {}

    def compare_variants(self) -> VariantComparison:
        """
        Compare all variants and generate rankings.

        Returns:
            VariantComparison with rankings and recommendations
        """
        variant_ids = self._variants.get_all_variants()

        # Calculate metrics for each variant
        metrics: Dict[str, PerformanceMetrics] = {}
        configs: List[VariantConfig] = []

        for variant_id in variant_ids:
            config = self._variants.get_variant_config(variant_id)
            state = self._variants.get_variant_state(variant_id)

            if config and state:
                configs.append(config)
                metrics[variant_id] = self._calculate_variant_metrics(state)

        if not metrics:
            return VariantComparison(variants=[], metrics={})

        # Generate rankings
        sharpe_ranking = self._rank_by_sharpe(metrics)
        return_ranking = self._rank_by_return(metrics)
        drawdown_ranking = self._rank_by_drawdown(metrics)
        win_rate_ranking = self._rank_by_win_rate(metrics)

        # Determine best by each metric
        best_sharpe = sharpe_ranking[0] if sharpe_ranking else None
        best_return = return_ranking[0] if return_ranking else None
        lowest_drawdown = drawdown_ranking[0] if drawdown_ranking else None
        best_win_rate = win_rate_ranking[0] if win_rate_ranking else None

        # Generate recommendation
        recommended, reason = self._generate_recommendation(
            metrics, sharpe_ranking, return_ranking, drawdown_ranking
        )

        return VariantComparison(
            variants=configs,
            metrics=metrics,
            sharpe_ranking=sharpe_ranking,
            return_ranking=return_ranking,
            drawdown_ranking=drawdown_ranking,
            win_rate_ranking=win_rate_ranking,
            best_sharpe=best_sharpe,
            best_return=best_return,
            lowest_drawdown=lowest_drawdown,
            best_win_rate=best_win_rate,
            recommended_variant=recommended,
            recommendation_reason=reason,
        )

    def _calculate_variant_metrics(self, state: VariantState) -> PerformanceMetrics:
        """Calculate performance metrics for a variant."""
        variant_id = state.variant_id

        # Get or create calculator
        if variant_id not in self._calculators:
            self._calculators[variant_id] = MetricsCalculator(self._initial_equity)

        calc = self._calculators[variant_id]

        # Add closed positions to calculator
        for position in state.closed_positions:
            if position not in calc._trade_records:  # Avoid duplicates
                source = "ml" if state.config.ml_enabled else "technical"
                if state.config.news_enabled:
                    source = "news_enhanced" if not state.config.ml_enabled else "combined"
                calc.add_trade(position, source)

        return calc.calculate()

    def _rank_by_sharpe(self, metrics: Dict[str, PerformanceMetrics]) -> List[str]:
        """Rank variants by Sharpe ratio (highest first)."""
        return sorted(
            metrics.keys(),
            key=lambda vid: metrics[vid].sharpe_ratio,
            reverse=True,
        )

    def _rank_by_return(self, metrics: Dict[str, PerformanceMetrics]) -> List[str]:
        """Rank variants by total return (highest first)."""
        return sorted(
            metrics.keys(),
            key=lambda vid: metrics[vid].total_pnl_percent,
            reverse=True,
        )

    def _rank_by_drawdown(self, metrics: Dict[str, PerformanceMetrics]) -> List[str]:
        """Rank variants by max drawdown (lowest first)."""
        return sorted(
            metrics.keys(),
            key=lambda vid: metrics[vid].max_drawdown,
            reverse=False,
        )

    def _rank_by_win_rate(self, metrics: Dict[str, PerformanceMetrics]) -> List[str]:
        """Rank variants by win rate (highest first)."""
        return sorted(
            metrics.keys(),
            key=lambda vid: metrics[vid].win_rate,
            reverse=True,
        )

    def _generate_recommendation(
        self,
        metrics: Dict[str, PerformanceMetrics],
        sharpe_ranking: List[str],
        return_ranking: List[str],
        drawdown_ranking: List[str],
    ) -> tuple[Optional[str], str]:
        """
        Generate overall recommendation.

        Uses a scoring system:
        - Sharpe rank: 3x weight
        - Return rank: 2x weight
        - Drawdown rank: 2x weight

        Returns:
            Tuple of (recommended_variant_id, reason)
        """
        if not metrics:
            return None, "No metrics available"

        # Calculate composite scores
        scores: Dict[str, float] = {}
        n = len(metrics)

        for vid in metrics.keys():
            score = 0.0

            # Sharpe (3x weight)
            if vid in sharpe_ranking:
                sharpe_rank = sharpe_ranking.index(vid)
                score += (n - sharpe_rank) * 3

            # Return (2x weight)
            if vid in return_ranking:
                return_rank = return_ranking.index(vid)
                score += (n - return_rank) * 2

            # Drawdown (2x weight, lower is better)
            if vid in drawdown_ranking:
                dd_rank = drawdown_ranking.index(vid)
                score += (n - dd_rank) * 2

            scores[vid] = score

        # Find best
        best_vid = max(scores.keys(), key=lambda v: scores[v])
        best_metrics = metrics[best_vid]

        # Generate reason
        reason_parts = []

        if best_vid == sharpe_ranking[0]:
            reason_parts.append(f"highest Sharpe ({best_metrics.sharpe_ratio:.2f})")

        if best_vid == return_ranking[0]:
            reason_parts.append(f"highest return ({best_metrics.total_pnl_percent:.1%})")

        if best_vid == drawdown_ranking[0]:
            reason_parts.append(f"lowest drawdown ({best_metrics.max_drawdown:.1%})")

        if not reason_parts:
            reason_parts.append("best overall composite score")

        reason = f"Recommended: {', '.join(reason_parts)}"

        return best_vid, reason

    def generate_comparison_report(self) -> str:
        """
        Generate human-readable comparison report.

        Returns:
            Formatted report string
        """
        comparison = self.compare_variants()

        report = []
        report.append("=" * 70)
        report.append("VARIANT COMPARISON REPORT")
        report.append("=" * 70)
        report.append("")

        # Per-variant summary
        report.append("VARIANT PERFORMANCE")
        report.append("-" * 50)

        for variant_id, m in comparison.metrics.items():
            config = self._variants.get_variant_config(variant_id)
            name = config.name if config else variant_id

            report.append(f"\n{name} ({variant_id}):")
            report.append(f"  Trades: {m.total_trades}")
            report.append(f"  Win Rate: {m.win_rate:.1%}")
            report.append(f"  Total P&L: ${m.total_pnl:,.2f} ({m.total_pnl_percent:.1%})")
            report.append(f"  Sharpe: {m.sharpe_ratio:.2f}")
            report.append(f"  Max Drawdown: {m.max_drawdown:.1%}")
            report.append(f"  Profit Factor: {m.profit_factor:.2f}")

            if config:
                report.append(f"  Config: ML={config.ml_enabled}, News={config.news_enabled}")

        report.append("")

        # Rankings
        report.append("RANKINGS")
        report.append("-" * 50)
        report.append(f"By Sharpe: {' > '.join(comparison.sharpe_ranking[:5])}")
        report.append(f"By Return: {' > '.join(comparison.return_ranking[:5])}")
        report.append(f"By Drawdown (lowest): {' > '.join(comparison.drawdown_ranking[:5])}")
        report.append(f"By Win Rate: {' > '.join(comparison.win_rate_ranking[:5])}")
        report.append("")

        # Recommendation
        report.append("RECOMMENDATION")
        report.append("-" * 50)
        if comparison.recommended_variant:
            config = self._variants.get_variant_config(comparison.recommended_variant)
            name = config.name if config else comparison.recommended_variant
            report.append(f"Best Variant: {name}")
            report.append(f"Reason: {comparison.recommendation_reason}")
        else:
            report.append("No recommendation available")

        report.append("")
        report.append("=" * 70)

        return "\n".join(report)


__all__ = ["VariantComparator"]
