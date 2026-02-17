"""
Position Model

Represents an open or closed trading position.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from AlgorithmImports import Symbol

from models import PositionStatus


@dataclass
class Position:
    """Active or historical trading position."""

    symbol: Symbol
    quantity: int  # Positive = long, negative = short
    entry_price: float
    entry_time: datetime
    current_price: float
    stop_price: float
    take_profit_price: Optional[float] = None

    # State
    status: PositionStatus = PositionStatus.OPEN
    exit_price: Optional[float] = None
    exit_time: Optional[datetime] = None
    exit_reason: Optional[str] = None

    # Risk tracking
    initial_risk_amount: float = 0.0
    max_adverse_excursion: float = 0.0
    max_favorable_excursion: float = 0.0

    # Signal reference
    signal_id: str = ""
    position_id: str = ""

    # Variant tracking (for multi-variant execution)
    variant_id: Optional[str] = None

    def __post_init__(self):
        """Generate position ID if not provided."""
        if not self.position_id:
            import uuid
            self.position_id = str(uuid.uuid4())[:8]

    @property
    def is_long(self) -> bool:
        """Check if position is long."""
        return self.quantity > 0

    @property
    def is_short(self) -> bool:
        """Check if position is short."""
        return self.quantity < 0

    @property
    def is_open(self) -> bool:
        """Check if position is still open."""
        return self.status == PositionStatus.OPEN

    @property
    def unrealized_pnl(self) -> float:
        """Current P&L if still open."""
        if self.status == PositionStatus.CLOSED:
            return self.realized_pnl
        return (self.current_price - self.entry_price) * self.quantity

    @property
    def unrealized_pnl_percent(self) -> float:
        """P&L as percentage of entry."""
        entry_value = self.entry_price * abs(self.quantity)
        if entry_value == 0:
            return 0.0
        return self.unrealized_pnl / entry_value

    @property
    def realized_pnl(self) -> float:
        """Final P&L if closed."""
        if self.exit_price is None:
            return 0.0
        return (self.exit_price - self.entry_price) * self.quantity

    @property
    def realized_pnl_percent(self) -> float:
        """Realized P&L as percentage of entry."""
        entry_value = self.entry_price * abs(self.quantity)
        if entry_value == 0:
            return 0.0
        return self.realized_pnl / entry_value

    @property
    def position_value(self) -> float:
        """Current position value."""
        return self.current_price * abs(self.quantity)

    @property
    def is_at_stop(self) -> bool:
        """Check if current price has hit stop."""
        if self.is_long:
            return self.current_price <= self.stop_price
        else:  # short
            return self.current_price >= self.stop_price

    @property
    def is_at_target(self) -> bool:
        """Check if current price has hit take profit."""
        if self.take_profit_price is None:
            return False
        if self.is_long:
            return self.current_price >= self.take_profit_price
        else:  # short
            return self.current_price <= self.take_profit_price

    def update_price(self, price: float) -> None:
        """Update current price and track excursions."""
        self.current_price = price
        pnl = self.unrealized_pnl

        if pnl > self.max_favorable_excursion:
            self.max_favorable_excursion = pnl
        if pnl < self.max_adverse_excursion:
            self.max_adverse_excursion = pnl

    def close(self, exit_price: float, exit_time: datetime, reason: str) -> None:
        """Close the position."""
        self.exit_price = exit_price
        self.exit_time = exit_time
        self.exit_reason = reason
        self.status = PositionStatus.CLOSED
        self.current_price = exit_price


__all__ = ["Position"]
