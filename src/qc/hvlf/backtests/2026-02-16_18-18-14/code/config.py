"""
HVLF Strategy Configuration

Feature flags and runtime configuration for toggling strategy components.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm


@dataclass
class FeatureFlags:
    """Feature toggle flags for HVLF strategy components."""

    news_enabled: bool = True
    ml_enabled: bool = True
    leading_indicators_enabled: bool = True
    shorts_enabled: bool = True

    # Risk parameters
    max_risk_per_trade: float = 0.02  # 2%
    max_position_pct: float = 0.10  # 10% per position
    max_aggregate_pct: float = 0.50  # 50% total across variants
    daily_loss_limit: float = 0.05  # 5%

    # Screening parameters
    screening_interval_minutes: int = 15
    max_candidates: int = 20

    # ML parameters
    ml_confidence_threshold: float = 0.70

    @classmethod
    def from_parameters(cls, algorithm: "QCAlgorithm") -> "FeatureFlags":
        """Load flags from algorithm parameters."""
        return cls(
            news_enabled=algorithm.GetParameter("news_enabled", "true").lower() == "true",
            ml_enabled=algorithm.GetParameter("ml_enabled", "true").lower() == "true",
            leading_indicators_enabled=algorithm.GetParameter("leading_enabled", "true").lower() == "true",
            shorts_enabled=algorithm.GetParameter("shorts_enabled", "true").lower() == "true",
            max_risk_per_trade=float(algorithm.GetParameter("max_risk_per_trade", "0.02")),
            max_position_pct=float(algorithm.GetParameter("max_position_pct", "0.10")),
            max_aggregate_pct=float(algorithm.GetParameter("max_aggregate_pct", "0.50")),
            daily_loss_limit=float(algorithm.GetParameter("daily_loss_limit", "0.05")),
            screening_interval_minutes=int(algorithm.GetParameter("screening_interval", "15")),
            max_candidates=int(algorithm.GetParameter("max_candidates", "20")),
            ml_confidence_threshold=float(algorithm.GetParameter("ml_confidence_threshold", "0.70")),
        )


@dataclass
class BacktestConfig:
    """Configuration for backtest runs."""

    start_date: str = "2020-01-01"
    end_date: str = "2023-12-31"
    initial_cash: float = 100000.0

    # Comparison modes
    compare_ml_vs_technical: bool = False
    compare_with_without_shorts: bool = False


__all__ = ["FeatureFlags", "BacktestConfig"]
