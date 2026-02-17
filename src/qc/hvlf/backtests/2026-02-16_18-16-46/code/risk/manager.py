"""
Risk Manager

Handles pre-trade risk assessment, position limits, and short selling verification.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, TYPE_CHECKING

from AlgorithmImports import Symbol

from config import FeatureFlags
from models import SignalDirection
from models.signal import Signal

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm


@dataclass
class RiskAssessment:
    """Risk assessment result for a potential trade."""

    can_trade: bool
    position_allowed: bool
    max_position_size: float
    confidence_multiplier: float
    reasons: List[str]


class RiskManager:
    """
    Manages trading risk including position limits, daily loss tracking,
    and short selling verification.
    """

    def __init__(self, algorithm: "QCAlgorithm", flags: FeatureFlags):
        """
        Initialize risk manager.

        Args:
            algorithm: The QCAlgorithm instance
            flags: Feature flags configuration
        """
        self._algorithm = algorithm
        self._flags = flags

        # Daily tracking
        self._daily_starting_equity: float = 0.0
        self._daily_pnl: float = 0.0
        self._last_reset_date: Optional[datetime] = None

        # Position tracking per variant
        self._variant_exposures: Dict[str, float] = {}

    def reset_daily_tracking(self) -> None:
        """Reset daily P&L tracking at market open."""
        self._daily_starting_equity = self._algorithm.Portfolio.TotalPortfolioValue
        self._daily_pnl = 0.0
        self._last_reset_date = self._algorithm.Time.date()

    def update_daily_pnl(self, pnl: float) -> None:
        """Update daily P&L with realized trade result."""
        self._daily_pnl += pnl

    def check_daily_loss_limit(self) -> bool:
        """
        Check if daily loss limit has been reached.

        Returns:
            True if daily loss limit exceeded (should halt trading)
        """
        if self._daily_starting_equity <= 0:
            return False

        current_equity = self._algorithm.Portfolio.TotalPortfolioValue
        daily_return = (current_equity - self._daily_starting_equity) / self._daily_starting_equity

        return daily_return < -self._flags.daily_loss_limit

    def get_portfolio_exposure(self) -> float:
        """
        Get current portfolio exposure as percentage.

        Returns:
            Exposure as decimal (e.g., 0.35 = 35%)
        """
        portfolio = self._algorithm.Portfolio
        if portfolio.TotalPortfolioValue <= 0:
            return 0.0

        total_holdings = sum(
            abs(holding.HoldingsValue)
            for holding in portfolio.Values
            if holding.Invested
        )

        return total_holdings / portfolio.TotalPortfolioValue

    def get_aggregate_exposure(self) -> float:
        """
        Get aggregate exposure across all variants.

        Returns:
            Total exposure as decimal (max 50%)
        """
        return self.get_portfolio_exposure()

    def can_add_position(self) -> bool:
        """
        Check if a new position can be added within exposure limits.

        Returns:
            True if under max aggregate exposure
        """
        return self.get_aggregate_exposure() < self._flags.max_aggregate_pct

    def can_short(self, symbol: Symbol) -> bool:
        """
        Check if symbol is shortable.

        In live trading, checks IB shortable status.
        In backtesting, returns True for liquid stocks.

        Args:
            symbol: The symbol to check

        Returns:
            True if symbol can be shorted
        """
        if not self._flags.shorts_enabled:
            return False

        if self._algorithm.LiveMode:
            # Check IB shortable status in live trading
            security = self._algorithm.Securities.get(symbol)
            if security is None:
                return False

            # Check if security has Shortable property (IB provides this)
            if hasattr(security, "Shortable"):
                return security.Shortable

            # Conservative default for live trading
            return False
        else:
            # Backtesting: assume shortable for stocks we're tracking
            # In reality, HVLF stocks may be hard to borrow
            security = self._algorithm.Securities.get(symbol)
            if security is None:
                return False

            # Assume shortable if it has reasonable volume
            return security.Volume > 100000

    def get_borrow_rate(self, symbol: Symbol) -> float:
        """
        Get annualized borrow rate for shorting.

        Args:
            symbol: The symbol to check

        Returns:
            Annualized borrow rate (0.0 if not applicable)
        """
        if self._algorithm.LiveMode:
            security = self._algorithm.Securities.get(symbol)
            if security is not None and hasattr(security, "ShortableRate"):
                return security.ShortableRate

        # Assume no borrow cost in backtest
        return 0.0

    def assess(self, signal: Signal, news_has_negative_catalyst: bool = False,
               news_has_positive_catalyst: bool = False) -> RiskAssessment:
        """
        Assess risk before executing a trade.

        Args:
            signal: The trading signal to assess
            news_has_negative_catalyst: True if negative news detected
            news_has_positive_catalyst: True if positive news detected

        Returns:
            RiskAssessment with trade permission and constraints
        """
        reasons: List[str] = []
        can_trade = True
        confidence_multiplier = 1.0

        # Check daily loss limit
        if self.check_daily_loss_limit():
            can_trade = False
            reasons.append("Daily loss limit reached")

        # Check aggregate exposure
        if not self.can_add_position():
            can_trade = False
            reasons.append(f"Max aggregate exposure ({self._flags.max_aggregate_pct:.0%}) reached")

        # Check short-specific conditions
        if signal.direction == SignalDirection.SELL:
            # Check if shorting is enabled
            if not self._flags.shorts_enabled:
                can_trade = False
                reasons.append("Shorts disabled")

            # Check if symbol is shortable
            elif not self.can_short(signal.symbol):
                can_trade = False
                reasons.append("Symbol not shortable")

            # Block shorts on positive catalyst
            elif news_has_positive_catalyst:
                can_trade = False
                reasons.append("Positive news catalyst blocks short")

        # Check long-specific conditions
        if signal.direction == SignalDirection.BUY:
            # Block longs on negative catalyst
            if news_has_negative_catalyst:
                can_trade = False
                reasons.append("Negative news catalyst blocks long")

        # Calculate max position size
        portfolio_value = self._algorithm.Portfolio.TotalPortfolioValue
        max_position_value = portfolio_value * self._flags.max_position_pct

        # Reduce position if approaching exposure limit
        current_exposure = self.get_aggregate_exposure()
        remaining_exposure = self._flags.max_aggregate_pct - current_exposure
        max_position_by_exposure = portfolio_value * remaining_exposure

        max_position_size = min(max_position_value, max_position_by_exposure)

        return RiskAssessment(
            can_trade=can_trade,
            position_allowed=can_trade,
            max_position_size=max_position_size,
            confidence_multiplier=confidence_multiplier,
            reasons=reasons,
        )


__all__ = ["RiskManager", "RiskAssessment"]
