"""
Stop Manager

Dynamic stop loss and profit target management with trailing stops.
"""

from dataclasses import dataclass
from typing import Optional, TYPE_CHECKING

from AlgorithmImports import Symbol

from config import FeatureFlags
from models.position import Position
from models.indicator import LeadingIndicator

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from indicators.leading import LeadingIndicators


@dataclass
class StopUpdate:
    """Result of stop price calculation."""

    new_stop: float
    new_target: Optional[float]
    should_update: bool
    reason: str


class StopManager:
    """
    Manages dynamic stop loss and profit target adjustments.

    Features:
    - ATR-based initial stops (2x for longs, 1.5x for shorts)
    - 5% trailing stop rule
    - Leading indicator-based tightening
    - VIX-based volatility widening
    - Catalyst-driven target extension
    """

    # ATR multipliers
    ATR_MULT_LONG = 2.0
    ATR_MULT_SHORT = 1.5

    # Trailing stop parameters
    TRAIL_PERCENT = 0.05  # 5% trail

    # Volatility thresholds
    VIX_HIGH_THRESHOLD = 25.0
    VIX_STOP_WIDENING = 1.25  # 25% wider stops in high volatility

    # Target extension on catalyst
    TARGET_EXTENSION_MULT = 1.5

    def __init__(
        self,
        algorithm: "QCAlgorithm",
        flags: FeatureFlags,
        leading_indicators: Optional["LeadingIndicators"] = None,
    ):
        """
        Initialize stop manager.

        Args:
            algorithm: The QCAlgorithm instance
            flags: Feature flags configuration
            leading_indicators: Leading indicators for stop tightening
        """
        self._algorithm = algorithm
        self._flags = flags
        self._leading = leading_indicators

        # VIX tracking
        self._vix_symbol = None
        self._current_vix = 20.0  # Default VIX level

    def set_vix_symbol(self, vix_symbol: Symbol) -> None:
        """Set VIX symbol for volatility monitoring."""
        self._vix_symbol = vix_symbol

    def update_vix(self) -> None:
        """Update current VIX level."""
        if self._vix_symbol and self._vix_symbol in self._algorithm.Securities:
            security = self._algorithm.Securities[self._vix_symbol]
            if security.Price > 0:
                self._current_vix = security.Price

    def get_initial_stop(
        self,
        entry_price: float,
        atr: float,
        is_long: bool,
    ) -> float:
        """
        Calculate initial stop price using ATR.

        Long positions: 2x ATR below entry
        Short positions: 1.5x ATR above entry

        Adjusted for high volatility environments (VIX > 25).

        Args:
            entry_price: Position entry price
            atr: Average True Range
            is_long: True for long position

        Returns:
            Initial stop price
        """
        # Apply volatility adjustment
        vol_mult = self.VIX_STOP_WIDENING if self._current_vix > self.VIX_HIGH_THRESHOLD else 1.0

        if is_long:
            stop_distance = atr * self.ATR_MULT_LONG * vol_mult
            return entry_price - stop_distance
        else:
            stop_distance = atr * self.ATR_MULT_SHORT * vol_mult
            return entry_price + stop_distance

    def get_trailing_stop(
        self,
        position: Position,
        current_price: float,
    ) -> StopUpdate:
        """
        Calculate trailing stop price.

        Trail is 5% behind highest point (longs) or lowest point (shorts).

        Args:
            position: Current position
            current_price: Current market price

        Returns:
            StopUpdate with new stop if applicable
        """
        if position.is_long:
            # For longs, trail behind highest price
            highest = max(position.entry_price, current_price)
            trail_stop = highest * (1 - self.TRAIL_PERCENT)

            # Only update if new stop is higher (tighter)
            if trail_stop > position.stop_price:
                return StopUpdate(
                    new_stop=trail_stop,
                    new_target=position.take_profit_price,
                    should_update=True,
                    reason=f"Trailing stop: ${trail_stop:.2f} (5% from ${highest:.2f})",
                )
        else:
            # For shorts, trail above lowest price
            lowest = min(position.entry_price, current_price)
            trail_stop = lowest * (1 + self.TRAIL_PERCENT)

            # Only update if new stop is lower (tighter)
            if trail_stop < position.stop_price:
                return StopUpdate(
                    new_stop=trail_stop,
                    new_target=position.take_profit_price,
                    should_update=True,
                    reason=f"Trailing stop: ${trail_stop:.2f} (5% from ${lowest:.2f})",
                )

        return StopUpdate(
            new_stop=position.stop_price,
            new_target=position.take_profit_price,
            should_update=False,
            reason="No trailing update needed",
        )

    def should_tighten_stop(
        self,
        position: Position,
        leading: Optional[LeadingIndicator],
    ) -> StopUpdate:
        """
        Check if stop should be tightened based on leading indicators.

        Args:
            position: Current position
            leading: Leading indicator values

        Returns:
            StopUpdate with tighter stop if warranted
        """
        if leading is None:
            return StopUpdate(
                new_stop=position.stop_price,
                new_target=position.take_profit_price,
                should_update=False,
                reason="No leading indicators",
            )

        current_price = position.current_price

        # Check for deteriorating conditions
        should_tighten = False
        reason_parts = []

        if position.is_long:
            # Tighten on bearish signals
            if leading.composite_leading_score < -0.3:
                should_tighten = True
                reason_parts.append("bearish leading score")

            if leading.has_liquidity_warning:
                should_tighten = True
                reason_parts.append("spread widening")
        else:
            # Tighten on bullish signals
            if leading.composite_leading_score > 0.3:
                should_tighten = True
                reason_parts.append("bullish leading score")

            if leading.has_liquidity_warning:
                should_tighten = True
                reason_parts.append("spread widening")

        if not should_tighten:
            return StopUpdate(
                new_stop=position.stop_price,
                new_target=position.take_profit_price,
                should_update=False,
                reason="No tightening needed",
            )

        # Tighten stop by moving it 1% closer
        if position.is_long:
            new_stop = position.stop_price + (current_price - position.stop_price) * 0.2
            # Cap at breakeven
            new_stop = min(new_stop, position.entry_price)
        else:
            new_stop = position.stop_price - (position.stop_price - current_price) * 0.2
            # Cap at breakeven
            new_stop = max(new_stop, position.entry_price)

        # Only update if actually tighter
        if position.is_long and new_stop > position.stop_price:
            return StopUpdate(
                new_stop=new_stop,
                new_target=position.take_profit_price,
                should_update=True,
                reason=f"Tightened stop ({', '.join(reason_parts)})",
            )
        elif position.is_short and new_stop < position.stop_price:
            return StopUpdate(
                new_stop=new_stop,
                new_target=position.take_profit_price,
                should_update=True,
                reason=f"Tightened stop ({', '.join(reason_parts)})",
            )

        return StopUpdate(
            new_stop=position.stop_price,
            new_target=position.take_profit_price,
            should_update=False,
            reason="Stop already tight",
        )

    def extend_target_on_catalyst(
        self,
        position: Position,
        has_positive_catalyst: bool,
        has_negative_catalyst: bool,
    ) -> StopUpdate:
        """
        Extend profit target on positive catalyst (long) or negative (short).

        Args:
            position: Current position
            has_positive_catalyst: Positive news detected
            has_negative_catalyst: Negative news detected

        Returns:
            StopUpdate with extended target if applicable
        """
        if position.take_profit_price is None:
            return StopUpdate(
                new_stop=position.stop_price,
                new_target=None,
                should_update=False,
                reason="No target set",
            )

        should_extend = False
        reason = ""

        if position.is_long and has_positive_catalyst:
            should_extend = True
            reason = "Positive catalyst extends long target"
        elif position.is_short and has_negative_catalyst:
            should_extend = True
            reason = "Negative catalyst extends short target"

        if not should_extend:
            return StopUpdate(
                new_stop=position.stop_price,
                new_target=position.take_profit_price,
                should_update=False,
                reason="No catalyst extension",
            )

        # Extend target by multiplier
        if position.is_long:
            original_distance = position.take_profit_price - position.entry_price
            new_target = position.entry_price + (original_distance * self.TARGET_EXTENSION_MULT)
        else:
            original_distance = position.entry_price - position.take_profit_price
            new_target = position.entry_price - (original_distance * self.TARGET_EXTENSION_MULT)

        return StopUpdate(
            new_stop=position.stop_price,
            new_target=new_target,
            should_update=True,
            reason=reason,
        )

    def get_volatility_adjusted_stop(
        self,
        base_stop: float,
        is_long: bool,
        atr: float,
    ) -> float:
        """
        Adjust stop for high volatility environment.

        Args:
            base_stop: Base stop price
            is_long: True for long position
            atr: Average True Range

        Returns:
            Volatility-adjusted stop price
        """
        if self._current_vix <= self.VIX_HIGH_THRESHOLD:
            return base_stop

        # Widen stop by 25% of ATR
        widening = atr * (self.VIX_STOP_WIDENING - 1.0)

        if is_long:
            return base_stop - widening
        else:
            return base_stop + widening

    def calculate_stop_update(
        self,
        position: Position,
        current_price: float,
        leading: Optional[LeadingIndicator] = None,
        has_positive_catalyst: bool = False,
        has_negative_catalyst: bool = False,
    ) -> StopUpdate:
        """
        Calculate comprehensive stop update considering all factors.

        Priority:
        1. Trailing stop (always applies if in profit)
        2. Leading indicator tightening
        3. Catalyst target extension

        Args:
            position: Current position
            current_price: Current market price
            leading: Leading indicator values
            has_positive_catalyst: Positive news detected
            has_negative_catalyst: Negative news detected

        Returns:
            Combined StopUpdate
        """
        # Update position price
        position.update_price(current_price)

        # Check trailing stop first
        trail_update = self.get_trailing_stop(position, current_price)
        if trail_update.should_update:
            return trail_update

        # Check leading indicator tightening
        if leading is not None:
            tighten_update = self.should_tighten_stop(position, leading)
            if tighten_update.should_update:
                return tighten_update

        # Check catalyst target extension
        if has_positive_catalyst or has_negative_catalyst:
            catalyst_update = self.extend_target_on_catalyst(
                position, has_positive_catalyst, has_negative_catalyst
            )
            if catalyst_update.should_update:
                return catalyst_update

        return StopUpdate(
            new_stop=position.stop_price,
            new_target=position.take_profit_price,
            should_update=False,
            reason="No updates needed",
        )


__all__ = ["StopManager", "StopUpdate"]
