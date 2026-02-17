"""
Position Sizer

Risk-based position sizing with confidence multipliers.
"""

from dataclasses import dataclass
from typing import Optional, TYPE_CHECKING

from AlgorithmImports import Symbol

from config import FeatureFlags
from models.signal import Signal

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from risk.manager import RiskManager


@dataclass
class PositionSize:
    """Result of position size calculation."""

    shares: int
    dollar_value: float
    risk_amount: float
    confidence_multiplier: float
    is_constrained: bool
    constraint_reason: Optional[str]


class PositionSizer:
    """
    Risk-based position sizing with confidence scaling.

    Position size is determined by:
    1. Base risk: 2% of portfolio per trade
    2. Confidence multiplier: 0.5x to 1.5x based on signal strength
    3. Constraints: 10% max per position, 50% max aggregate
    """

    # Confidence scaling bounds
    MIN_CONFIDENCE_MULT = 0.5
    MAX_CONFIDENCE_MULT = 1.5

    def __init__(
        self,
        algorithm: "QCAlgorithm",
        flags: FeatureFlags,
        risk_manager: "RiskManager",
    ):
        """
        Initialize position sizer.

        Args:
            algorithm: The QCAlgorithm instance
            flags: Feature flags configuration
            risk_manager: Risk manager for exposure checks
        """
        self._algorithm = algorithm
        self._flags = flags
        self._risk = risk_manager

    def calculate(
        self,
        signal: Signal,
        current_price: Optional[float] = None,
    ) -> PositionSize:
        """
        Calculate position size for a signal.

        Uses ATR-based risk to determine shares:
        shares = (portfolio * risk_pct * confidence_mult) / (entry - stop)

        Args:
            signal: Trading signal with entry/stop prices
            current_price: Override price (uses signal.entry_price if None)

        Returns:
            PositionSize with shares and constraints
        """
        portfolio_value = self._algorithm.Portfolio.TotalPortfolioValue
        entry_price = current_price or signal.entry_price

        # Calculate risk per share (distance to stop)
        if signal.is_long:
            risk_per_share = entry_price - signal.stop_loss
        else:
            risk_per_share = signal.stop_loss - entry_price

        if risk_per_share <= 0:
            return PositionSize(
                shares=0,
                dollar_value=0.0,
                risk_amount=0.0,
                confidence_multiplier=0.0,
                is_constrained=True,
                constraint_reason="Invalid stop price (no risk buffer)",
            )

        # Calculate confidence multiplier (0.5x to 1.5x based on signal confidence)
        confidence_mult = self._calculate_confidence_multiplier(signal.confidence)

        # Base risk amount (2% of portfolio, scaled by confidence)
        base_risk_pct = self._flags.max_risk_per_trade
        adjusted_risk_pct = base_risk_pct * confidence_mult
        risk_amount = portfolio_value * adjusted_risk_pct

        # Calculate shares from risk
        shares = int(risk_amount / risk_per_share)
        dollar_value = shares * entry_price

        # Apply constraints
        constraint_reason = None
        is_constrained = False

        # Constraint 1: Max 10% of portfolio per position
        max_position_value = portfolio_value * self._flags.max_position_pct
        if dollar_value > max_position_value:
            shares = int(max_position_value / entry_price)
            dollar_value = shares * entry_price
            is_constrained = True
            constraint_reason = f"Max position size ({self._flags.max_position_pct:.0%})"

        # Constraint 2: Max 50% aggregate exposure
        current_exposure = self._risk.get_aggregate_exposure()
        remaining_exposure = self._flags.max_aggregate_pct - current_exposure
        max_by_aggregate = portfolio_value * remaining_exposure

        if dollar_value > max_by_aggregate:
            shares = int(max_by_aggregate / entry_price)
            dollar_value = shares * entry_price
            is_constrained = True
            constraint_reason = f"Aggregate exposure limit ({self._flags.max_aggregate_pct:.0%})"

        # Recalculate actual risk with final position size
        actual_risk = shares * risk_per_share

        # Ensure minimum 1 share if position is viable
        if shares == 0 and remaining_exposure > 0.01:
            shares = 1
            dollar_value = entry_price
            actual_risk = risk_per_share
            is_constrained = True
            constraint_reason = "Minimum 1 share"

        return PositionSize(
            shares=shares,
            dollar_value=dollar_value,
            risk_amount=actual_risk,
            confidence_multiplier=confidence_mult,
            is_constrained=is_constrained,
            constraint_reason=constraint_reason,
        )

    def _calculate_confidence_multiplier(self, confidence: float) -> float:
        """
        Scale position size based on signal confidence.

        Confidence 0.5 -> 0.5x
        Confidence 0.7 -> 1.0x
        Confidence 1.0 -> 1.5x

        Args:
            confidence: Signal confidence (0.5 to 1.0)

        Returns:
            Multiplier between 0.5x and 1.5x
        """
        # Normalize confidence from [0.5, 1.0] to [0, 1]
        normalized = max(0.0, min(1.0, (confidence - 0.5) * 2))

        # Scale to [0.5, 1.5]
        multiplier = self.MIN_CONFIDENCE_MULT + (
            normalized * (self.MAX_CONFIDENCE_MULT - self.MIN_CONFIDENCE_MULT)
        )

        return multiplier

    def calculate_partial_exit(
        self,
        current_shares: int,
        exit_fraction: float = 0.5,
    ) -> int:
        """
        Calculate shares for partial exit.

        Args:
            current_shares: Current position shares
            exit_fraction: Fraction to exit (default 50%)

        Returns:
            Shares to exit
        """
        exit_shares = int(abs(current_shares) * exit_fraction)
        return max(1, exit_shares)  # At least 1 share


__all__ = ["PositionSizer", "PositionSize"]
