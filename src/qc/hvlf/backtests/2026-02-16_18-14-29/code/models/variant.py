"""
Strategy Variant Models

Defines variant configurations, state tracking, and comparison structures.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from models import AggregationMode, CapitalSplitMode
from models.position import Position
from models.metrics import PerformanceMetrics


@dataclass
class VariantConfig:
    """Configuration for a strategy variant."""

    variant_id: str
    name: str
    description: str = ""

    # Feature toggles
    ml_enabled: bool = True
    news_enabled: bool = True
    shorts_enabled: bool = True
    leading_indicators_enabled: bool = True

    # Factor weights (for confluence scoring)
    technical_weight: float = 0.4
    news_weight: float = 0.3
    ml_weight: float = 0.3

    # Scanner configuration
    scanner_types: List[str] = field(default_factory=list)  # Empty = all scanners
    long_bias: float = 0.0  # -1.0 (short only) to 1.0 (long only), 0.0 = balanced

    # Risk parameters
    max_risk_per_trade: float = 0.02
    max_position_pct: float = 0.10
    max_exposure_pct: float = 0.50

    @classmethod
    def technical_only(cls, variant_id: str = "technical") -> "VariantConfig":
        """Create technical-only variant."""
        return cls(
            variant_id=variant_id,
            name="Technical Only",
            description="Uses technical indicators without ML or news",
            ml_enabled=False,
            news_enabled=False,
            technical_weight=1.0,
            news_weight=0.0,
            ml_weight=0.0,
        )

    @classmethod
    def ml_enhanced(cls, variant_id: str = "ml_enhanced") -> "VariantConfig":
        """Create ML-enhanced variant."""
        return cls(
            variant_id=variant_id,
            name="ML Enhanced",
            description="Technical + ML signals",
            ml_enabled=True,
            news_enabled=False,
            technical_weight=0.5,
            news_weight=0.0,
            ml_weight=0.5,
        )

    @classmethod
    def news_driven(cls, variant_id: str = "news_driven") -> "VariantConfig":
        """Create news-driven variant."""
        return cls(
            variant_id=variant_id,
            name="News Driven",
            description="Heavy emphasis on news sentiment",
            ml_enabled=False,
            news_enabled=True,
            technical_weight=0.4,
            news_weight=0.6,
            ml_weight=0.0,
        )

    @classmethod
    def full_ensemble(cls, variant_id: str = "full") -> "VariantConfig":
        """Create full ensemble variant."""
        return cls(
            variant_id=variant_id,
            name="Full Ensemble",
            description="Technical + ML + News combined",
            ml_enabled=True,
            news_enabled=True,
            technical_weight=0.4,
            news_weight=0.3,
            ml_weight=0.3,
        )

    @classmethod
    def long_only(cls, variant_id: str = "long_only") -> "VariantConfig":
        """Create long-only variant."""
        return cls(
            variant_id=variant_id,
            name="Long Only",
            description="Only takes long positions",
            shorts_enabled=False,
            long_bias=1.0,
        )

    @classmethod
    def short_focused(cls, variant_id: str = "short_focused") -> "VariantConfig":
        """Create short-focused variant."""
        return cls(
            variant_id=variant_id,
            name="Short Focused",
            description="Emphasizes short positions",
            shorts_enabled=True,
            long_bias=-0.5,
        )


@dataclass
class VariantState:
    """Runtime state for a variant."""

    config: VariantConfig
    positions: Dict[str, Position] = field(default_factory=dict)  # symbol -> position
    closed_positions: List[Position] = field(default_factory=list)
    current_exposure: float = 0.0
    total_pnl: float = 0.0
    trade_count: int = 0
    win_count: int = 0

    # Tracking
    start_time: Optional[datetime] = None
    last_update: Optional[datetime] = None

    @property
    def variant_id(self) -> str:
        """Get variant ID."""
        return self.config.variant_id

    @property
    def win_rate(self) -> float:
        """Calculate win rate."""
        if self.trade_count == 0:
            return 0.0
        return self.win_count / self.trade_count

    @property
    def open_position_count(self) -> int:
        """Count of open positions."""
        return len(self.positions)

    def add_position(self, position: Position) -> None:
        """Add a new position."""
        symbol_str = str(position.symbol)
        self.positions[symbol_str] = position
        self.trade_count += 1
        self._update_exposure()
        self.last_update = datetime.now()

    def close_position(self, symbol: str, exit_price: float, exit_time: datetime, reason: str) -> Optional[Position]:
        """Close a position and move to closed list."""
        if symbol not in self.positions:
            return None

        position = self.positions[symbol]
        position.close(exit_price, exit_time, reason)

        del self.positions[symbol]
        self.closed_positions.append(position)

        self.total_pnl += position.realized_pnl
        if position.realized_pnl > 0:
            self.win_count += 1

        self._update_exposure()
        self.last_update = datetime.now()

        return position

    def _update_exposure(self) -> None:
        """Recalculate current exposure."""
        self.current_exposure = sum(
            p.position_value for p in self.positions.values()
        )


@dataclass
class VariantComparison:
    """Comparison results between variants."""

    variants: List[VariantConfig]
    metrics: Dict[str, PerformanceMetrics]  # variant_id -> metrics

    # Rankings (variant_id lists, best first)
    sharpe_ranking: List[str] = field(default_factory=list)
    return_ranking: List[str] = field(default_factory=list)
    drawdown_ranking: List[str] = field(default_factory=list)  # Lowest drawdown first
    win_rate_ranking: List[str] = field(default_factory=list)

    # Best variant by metric
    best_sharpe: Optional[str] = None
    best_return: Optional[str] = None
    lowest_drawdown: Optional[str] = None
    best_win_rate: Optional[str] = None

    # Overall recommendation
    recommended_variant: Optional[str] = None
    recommendation_reason: str = ""


@dataclass
class EnsembleConfig:
    """Configuration for ensemble execution."""

    aggregation_mode: AggregationMode = AggregationMode.MAJORITY
    capital_split_mode: CapitalSplitMode = CapitalSplitMode.EQUAL

    # For weighted voting
    sharpe_weighting: bool = True  # Weight by Sharpe ratio

    # For best performer selection
    lookback_trades: int = 20  # Recent trades to consider

    # Capital allocation
    max_total_exposure: float = 0.50  # 50% max across all variants


# Preset variant configurations
VARIANT_PRESETS = {
    "technical-only": VariantConfig.technical_only(),
    "ml-enhanced": VariantConfig.ml_enhanced(),
    "news-driven": VariantConfig.news_driven(),
    "full-ensemble": VariantConfig.full_ensemble(),
    "long-only": VariantConfig.long_only(),
    "short-focused": VariantConfig.short_focused(),
}


__all__ = [
    "VariantConfig",
    "VariantState",
    "VariantComparison",
    "EnsembleConfig",
    "VARIANT_PRESETS",
]
