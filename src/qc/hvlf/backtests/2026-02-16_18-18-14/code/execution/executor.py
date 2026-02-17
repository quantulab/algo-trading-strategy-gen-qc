"""
Order Executor

Handles order submission, fill tracking, and position management.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, TYPE_CHECKING

from AlgorithmImports import OrderStatus, OrderType, Symbol, MarketOrder, StopMarketOrder

from config import FeatureFlags
from models import PositionStatus, SignalDirection
from models.position import Position
from models.signal import Signal

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from risk.manager import RiskManager
    from sizing import PositionSizer


@dataclass
class ExecutionResult:
    """Result of order execution attempt."""

    success: bool
    order_id: Optional[int]
    position: Optional[Position]
    message: str
    fill_price: Optional[float] = None


class OrderExecutor:
    """
    Handles order execution for HVLF strategy.

    Responsibilities:
    - Entry orders (market)
    - Exit orders (market, stop)
    - Position tracking
    - Fill handling
    """

    def __init__(
        self,
        algorithm: "QCAlgorithm",
        flags: FeatureFlags,
        risk_manager: "RiskManager",
        position_sizer: "PositionSizer",
    ):
        """
        Initialize order executor.

        Args:
            algorithm: The QCAlgorithm instance
            flags: Feature flags configuration
            risk_manager: Risk manager for assessments
            position_sizer: Position sizer for calculating shares
        """
        self._algorithm = algorithm
        self._flags = flags
        self._risk = risk_manager
        self._sizer = position_sizer

        # Position tracking
        self._positions: Dict[Symbol, Position] = {}
        self._closed_positions: List[Position] = []

        # Order tracking
        self._pending_orders: Dict[int, Signal] = {}
        self._stop_orders: Dict[Symbol, int] = {}

    def execute_entry(
        self,
        signal: Signal,
        news_has_negative_catalyst: bool = False,
        news_has_positive_catalyst: bool = False,
        variant_id: Optional[str] = None,
    ) -> ExecutionResult:
        """
        Execute entry order for a signal.

        Args:
            signal: Trading signal to execute
            news_has_negative_catalyst: True if negative news detected
            news_has_positive_catalyst: True if positive news detected
            variant_id: Optional variant identifier

        Returns:
            ExecutionResult with order status
        """
        # Skip if already have position in this symbol
        if signal.symbol in self._positions:
            return ExecutionResult(
                success=False,
                order_id=None,
                position=None,
                message=f"Already have position in {signal.symbol}",
            )

        # Pre-trade risk assessment
        assessment = self._risk.assess(
            signal,
            news_has_negative_catalyst=news_has_negative_catalyst,
            news_has_positive_catalyst=news_has_positive_catalyst,
        )

        if not assessment.can_trade:
            reasons = ", ".join(assessment.reasons)
            return ExecutionResult(
                success=False,
                order_id=None,
                position=None,
                message=f"Risk blocked: {reasons}",
            )

        # Calculate position size
        current_price = self._algorithm.Securities[signal.symbol].Price
        size = self._sizer.calculate(signal, current_price)

        if size.shares == 0:
            return ExecutionResult(
                success=False,
                order_id=None,
                position=None,
                message=f"Zero position size: {size.constraint_reason}",
            )

        # Determine order quantity (negative for shorts)
        quantity = size.shares if signal.is_long else -size.shares

        # Submit market order
        order = self._algorithm.MarketOrder(signal.symbol, quantity)

        if order is None or order.Status == OrderStatus.Invalid:
            return ExecutionResult(
                success=False,
                order_id=None,
                position=None,
                message="Order submission failed",
            )

        # Create position object (will be updated on fill)
        position = Position(
            symbol=signal.symbol,
            quantity=quantity,
            entry_price=current_price,
            entry_time=self._algorithm.Time,
            current_price=current_price,
            stop_price=signal.stop_loss,
            take_profit_price=signal.take_profit,
            initial_risk_amount=size.risk_amount,
            signal_id=signal.signal_id,
            variant_id=variant_id,
        )

        # Track position and pending order
        self._positions[signal.symbol] = position
        self._pending_orders[order.OrderId] = signal

        # Submit stop order
        self._submit_stop_order(signal.symbol, signal.stop_loss, quantity)

        self._log_entry(signal, size, position)

        return ExecutionResult(
            success=True,
            order_id=order.OrderId,
            position=position,
            message=f"Entry order submitted: {quantity} shares @ market",
            fill_price=current_price,
        )

    def execute_exit(
        self,
        symbol: Symbol,
        reason: str,
        exit_fraction: float = 1.0,
    ) -> ExecutionResult:
        """
        Execute exit order for a position.

        Args:
            symbol: Symbol to exit
            reason: Exit reason for logging
            exit_fraction: Fraction of position to exit (default 100%)

        Returns:
            ExecutionResult with order status
        """
        if symbol not in self._positions:
            return ExecutionResult(
                success=False,
                order_id=None,
                position=None,
                message=f"No position in {symbol}",
            )

        position = self._positions[symbol]
        current_price = self._algorithm.Securities[symbol].Price

        # Calculate exit quantity
        if exit_fraction >= 1.0:
            exit_quantity = -position.quantity  # Full exit
        else:
            exit_shares = self._sizer.calculate_partial_exit(
                position.quantity, exit_fraction
            )
            exit_quantity = -exit_shares if position.is_long else exit_shares

        # Submit market order
        order = self._algorithm.MarketOrder(symbol, exit_quantity)

        if order is None or order.Status == OrderStatus.Invalid:
            return ExecutionResult(
                success=False,
                order_id=None,
                position=position,
                message="Exit order submission failed",
            )

        # Update position
        if exit_fraction >= 1.0:
            # Full exit
            position.close(current_price, self._algorithm.Time, reason)
            self._closed_positions.append(position)
            del self._positions[symbol]

            # Cancel stop order
            self._cancel_stop_order(symbol)

            # Update daily P&L
            self._risk.update_daily_pnl(position.realized_pnl)
        else:
            # Partial exit - adjust quantity
            position.quantity += exit_quantity

        self._log_exit(symbol, exit_quantity, current_price, reason)

        return ExecutionResult(
            success=True,
            order_id=order.OrderId,
            position=position,
            message=f"Exit order submitted: {exit_quantity} shares @ market ({reason})",
            fill_price=current_price,
        )

    def execute_partial_exit(
        self,
        symbol: Symbol,
        reason: str,
        fraction: float = 0.5,
    ) -> ExecutionResult:
        """
        Execute partial exit (default 50%).

        Args:
            symbol: Symbol to partially exit
            reason: Exit reason
            fraction: Fraction to exit (default 50%)

        Returns:
            ExecutionResult
        """
        return self.execute_exit(symbol, reason, exit_fraction=fraction)

    def update_stop(
        self,
        symbol: Symbol,
        new_stop_price: float,
    ) -> bool:
        """
        Update stop price for an open position.

        Args:
            symbol: Symbol to update
            new_stop_price: New stop price

        Returns:
            True if stop was updated
        """
        if symbol not in self._positions:
            return False

        position = self._positions[symbol]

        # Validate new stop (must be tighter for trailing)
        if position.is_long:
            if new_stop_price <= position.stop_price:
                return False  # Don't loosen stop
        else:
            if new_stop_price >= position.stop_price:
                return False  # Don't loosen stop

        # Cancel old stop and submit new one
        self._cancel_stop_order(symbol)

        position.stop_price = new_stop_price
        self._submit_stop_order(symbol, new_stop_price, position.quantity)

        self._algorithm.Debug(
            f"Stop updated: {symbol} new stop @ {new_stop_price:.2f}"
        )

        return True

    def _submit_stop_order(
        self,
        symbol: Symbol,
        stop_price: float,
        quantity: int,
    ) -> None:
        """Submit stop market order."""
        # Cancel existing stop if any
        self._cancel_stop_order(symbol)

        # Submit stop order (opposite direction of position)
        stop_quantity = -quantity
        order = self._algorithm.StopMarketOrder(symbol, stop_quantity, stop_price)

        if order is not None:
            self._stop_orders[symbol] = order.OrderId

    def _cancel_stop_order(self, symbol: Symbol) -> None:
        """Cancel existing stop order for symbol."""
        if symbol in self._stop_orders:
            self._algorithm.Transactions.CancelOrder(self._stop_orders[symbol])
            del self._stop_orders[symbol]

    def get_position(self, symbol: Symbol) -> Optional[Position]:
        """Get open position for symbol."""
        return self._positions.get(symbol)

    def get_all_positions(self) -> Dict[Symbol, Position]:
        """Get all open positions."""
        return self._positions.copy()

    def get_closed_positions(self) -> List[Position]:
        """Get all closed positions."""
        return self._closed_positions.copy()

    def update_positions(self) -> None:
        """Update all position prices from current market data."""
        for symbol, position in self._positions.items():
            current_price = self._algorithm.Securities[symbol].Price
            position.update_price(current_price)

    def check_stops_and_targets(self) -> List[Symbol]:
        """
        Check all positions for stop/target hits.

        Returns:
            List of symbols that need exit orders
        """
        exits_needed = []

        for symbol, position in self._positions.items():
            if position.is_at_stop:
                exits_needed.append(symbol)
            elif position.is_at_target:
                exits_needed.append(symbol)

        return exits_needed

    def check_news_sentiment_shift(
        self,
        symbol: Symbol,
        old_sentiment: float,
        new_sentiment: float,
        threshold: float = 0.5,
    ) -> bool:
        """
        Check if news sentiment has shifted significantly.

        For longs: shift from positive to negative
        For shorts: shift from negative to positive

        Args:
            symbol: Symbol to check
            old_sentiment: Previous sentiment (-1 to 1)
            new_sentiment: Current sentiment (-1 to 1)
            threshold: Minimum shift magnitude

        Returns:
            True if sentiment shift warrants exit
        """
        if symbol not in self._positions:
            return False

        position = self._positions[symbol]
        shift = new_sentiment - old_sentiment

        if position.is_long:
            # Long: exit if sentiment shifts negative
            return shift < -threshold and new_sentiment < 0
        else:
            # Short: exit if sentiment shifts positive
            return shift > threshold and new_sentiment > 0

    def exit_on_news_catalyst(
        self,
        symbol: Symbol,
        has_positive_catalyst: bool,
        has_negative_catalyst: bool,
    ) -> Optional[ExecutionResult]:
        """
        Exit position based on news catalyst.

        - Cover shorts on positive catalyst
        - Exit longs on negative catalyst

        Args:
            symbol: Symbol to check
            has_positive_catalyst: True if positive news detected
            has_negative_catalyst: True if negative news detected

        Returns:
            ExecutionResult if exit triggered, None otherwise
        """
        if symbol not in self._positions:
            return None

        position = self._positions[symbol]

        # Cover short on positive catalyst
        if position.is_short and has_positive_catalyst:
            return self.execute_exit(symbol, "Positive news catalyst - covering short")

        # Exit long on negative catalyst
        if position.is_long and has_negative_catalyst:
            return self.execute_exit(symbol, "Negative news catalyst - exiting long")

        return None

    def exit_on_ml_reversal(
        self,
        symbol: Symbol,
        ml_direction: str,
        ml_probability: float,
        threshold: float = 0.70,
    ) -> Optional[ExecutionResult]:
        """
        Execute partial exit on ML reversal prediction.

        Args:
            symbol: Symbol to check
            ml_direction: ML predicted direction ("up" or "down")
            ml_probability: Prediction probability
            threshold: Probability threshold for triggering exit

        Returns:
            ExecutionResult if partial exit triggered, None otherwise
        """
        if symbol not in self._positions:
            return None

        if ml_probability < threshold:
            return None

        position = self._positions[symbol]

        # Long position with bearish ML prediction
        if position.is_long and ml_direction == "down":
            return self.execute_partial_exit(
                symbol,
                f"ML reversal ({ml_probability:.0%} down)",
                fraction=0.5,
            )

        # Short position with bullish ML prediction
        if position.is_short and ml_direction == "up":
            return self.execute_partial_exit(
                symbol,
                f"ML reversal ({ml_probability:.0%} up)",
                fraction=0.5,
            )

    def _log_entry(self, signal: Signal, size, position: Position) -> None:
        """Log entry details."""
        direction = "LONG" if signal.is_long else "SHORT"
        self._algorithm.Debug(
            f"ENTRY {direction} {signal.symbol}: "
            f"{abs(position.quantity)} shares @ {position.entry_price:.2f} "
            f"(risk: ${size.risk_amount:.0f}, conf: {signal.confidence:.0%}, "
            f"stop: {signal.stop_loss:.2f}, target: {signal.take_profit:.2f})"
        )

    def _log_exit(
        self,
        symbol: Symbol,
        quantity: int,
        price: float,
        reason: str,
    ) -> None:
        """Log exit details."""
        self._algorithm.Debug(
            f"EXIT {symbol}: {abs(quantity)} shares @ {price:.2f} ({reason})"
        )


__all__ = ["OrderExecutor", "ExecutionResult"]
