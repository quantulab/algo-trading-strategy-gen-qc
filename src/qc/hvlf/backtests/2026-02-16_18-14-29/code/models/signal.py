"""
Signal Model

Represents a trading signal generated from technical, news, and ML analysis.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from AlgorithmImports import Symbol

from models import SignalDirection


@dataclass
class Signal:
    """Trading signal with multi-factor scoring."""

    symbol: Symbol
    direction: SignalDirection
    confidence: float  # 0.0 to 1.0
    entry_price: float
    stop_loss: float
    take_profit: float

    # Signal components
    technical_score: float  # -1.0 to 1.0
    news_score: Optional[float] = None  # -1.0 to 1.0, None if unavailable
    ml_probability: Optional[float] = None  # 0.0 to 1.0, None if unavailable
    ml_direction: Optional[str] = None  # "up", "down", "neutral"

    # Metadata
    generated_at: datetime = field(default_factory=datetime.utcnow)
    expiry_at: Optional[datetime] = None
    trigger_reasons: List[str] = field(default_factory=list)
    signal_id: str = ""

    @property
    def is_actionable(self) -> bool:
        """Signal meets minimum confidence threshold."""
        return self.confidence >= 0.6 and self.direction != SignalDirection.HOLD

    @property
    def is_long(self) -> bool:
        """Signal is a buy signal."""
        return self.direction == SignalDirection.BUY

    @property
    def is_short(self) -> bool:
        """Signal is a sell/short signal."""
        return self.direction == SignalDirection.SELL

    @property
    def risk_reward_ratio(self) -> float:
        """Calculate risk/reward ratio."""
        risk = abs(self.entry_price - self.stop_loss)
        reward = abs(self.take_profit - self.entry_price)
        return reward / risk if risk > 0 else 0.0

    @property
    def risk_percent(self) -> float:
        """Calculate risk as percentage of entry price."""
        return abs(self.entry_price - self.stop_loss) / self.entry_price

    def is_expired(self, current_time: datetime) -> bool:
        """Check if signal has expired."""
        if self.expiry_at is None:
            return False
        return current_time > self.expiry_at

    def __post_init__(self):
        """Generate signal ID if not provided."""
        if not self.signal_id:
            import uuid
            self.signal_id = str(uuid.uuid4())[:8]


__all__ = ["Signal"]
