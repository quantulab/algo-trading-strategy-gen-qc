"""
Order Model

Represents a submitted order.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from AlgorithmImports import Symbol

from models import OrderDirection, OrderStatus, OrderType


@dataclass
class Order:
    """Order submitted to broker."""

    order_id: str
    symbol: Symbol
    order_type: OrderType
    direction: OrderDirection
    quantity: int
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None

    # State
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: int = 0
    filled_avg_price: Optional[float] = None
    submitted_at: datetime = field(default_factory=datetime.utcnow)
    filled_at: Optional[datetime] = None

    # Metadata
    tag: str = ""  # "ENTRY", "STOP_LOSS", "TAKE_PROFIT", "EXIT"
    position_id: Optional[str] = None
    variant_id: Optional[str] = None

    @property
    def is_buy(self) -> bool:
        """Check if order is a buy order."""
        return self.direction == OrderDirection.BUY

    @property
    def is_sell(self) -> bool:
        """Check if order is a sell order."""
        return self.direction == OrderDirection.SELL

    @property
    def is_filled(self) -> bool:
        """Check if order is fully filled."""
        return self.status == OrderStatus.FILLED

    @property
    def is_pending(self) -> bool:
        """Check if order is still pending."""
        return self.status in {OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIAL}

    @property
    def is_cancelled(self) -> bool:
        """Check if order was cancelled."""
        return self.status == OrderStatus.CANCELLED

    @property
    def fill_percent(self) -> float:
        """Get fill percentage."""
        if self.quantity == 0:
            return 0.0
        return self.filled_quantity / self.quantity

    @property
    def remaining_quantity(self) -> int:
        """Get remaining quantity to fill."""
        return self.quantity - self.filled_quantity

    def update_fill(self, quantity: int, price: float, fill_time: datetime) -> None:
        """Update order with fill information."""
        self.filled_quantity += quantity
        self.filled_at = fill_time

        # Update average price
        if self.filled_avg_price is None:
            self.filled_avg_price = price
        else:
            total_value = (self.filled_avg_price * (self.filled_quantity - quantity)) + (price * quantity)
            self.filled_avg_price = total_value / self.filled_quantity

        # Update status
        if self.filled_quantity >= self.quantity:
            self.status = OrderStatus.FILLED
        elif self.filled_quantity > 0:
            self.status = OrderStatus.PARTIAL


__all__ = ["Order"]
