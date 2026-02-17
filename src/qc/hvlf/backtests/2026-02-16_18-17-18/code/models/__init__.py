"""
HVLF Data Models

Shared enums, dataclasses, and types used across all vertical slices.
"""

from enum import Enum


class SignalDirection(Enum):
    """Trading signal direction."""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class DivergenceSignal(Enum):
    """Divergence indicator signal."""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NONE = "none"


class PositionStatus(Enum):
    """Position lifecycle status."""
    OPEN = "open"
    CLOSED = "closed"


class OrderType(Enum):
    """Order type."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class OrderDirection(Enum):
    """Order direction."""
    BUY = "buy"
    SELL = "sell"


class OrderStatus(Enum):
    """Order status."""
    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class AggregationMode(Enum):
    """Ensemble aggregation mode."""
    MAJORITY = "majority"
    WEIGHTED = "weighted"
    BEST_PERFORMER = "best_performer"


class CapitalSplitMode(Enum):
    """Capital allocation mode for multi-variant."""
    SINGLE = "single"
    EQUAL = "equal"
    PROPORTIONAL = "proportional"


__all__ = [
    "SignalDirection",
    "DivergenceSignal",
    "PositionStatus",
    "OrderType",
    "OrderDirection",
    "OrderStatus",
    "AggregationMode",
    "CapitalSplitMode",
]
