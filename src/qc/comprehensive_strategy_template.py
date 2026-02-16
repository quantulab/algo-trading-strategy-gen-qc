# region imports
from AlgorithmImports import *
from datetime import timedelta
from collections import deque
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum
import numpy as np
# endregion


# ============================================================================
# ENUMS AND DATA CLASSES
# ============================================================================

class SignalDirection(Enum):
    """Trading signal direction."""
    LONG = 1
    SHORT = -1
    FLAT = 0


class ExitReason(Enum):
    """Reasons for exiting a position."""
    STOP_LOSS = "STOP_LOSS"
    TRAILING_STOP = "TRAILING_STOP"
    TAKE_PROFIT = "TAKE_PROFIT"
    TIME_EXIT = "TIME_EXIT"
    SIGNAL_REVERSAL = "SIGNAL_REVERSAL"
    MAX_DRAWDOWN = "MAX_DRAWDOWN"
    MANUAL = "MANUAL"


@dataclass
class StrategyConfig:
    """Configuration parameters for the strategy."""
    # Entry parameters
    fast_ema_period: int = 12
    slow_ema_period: int = 26
    rsi_period: int = 14
    rsi_oversold: float = 30
    rsi_overbought: float = 70

    # Trend filter
    adx_period: int = 14
    adx_threshold: float = 25

    # Volatility and sizing
    atr_period: int = 14
    risk_per_trade: float = 0.02
    max_position_size: float = 0.25

    # Exit parameters
    stop_loss_atr_mult: float = 2.0
    trailing_stop_atr_mult: float = 3.0
    take_profit_atr_mult: float = 4.0
    max_holding_days: int = 20

    # Portfolio risk
    max_portfolio_heat: float = 0.06
    max_drawdown_pct: float = 0.15
    max_correlation: float = 0.7


@dataclass
class Position:
    """Represents an open position with tracking data."""
    symbol: Symbol
    direction: SignalDirection
    quantity: int
    entry_price: float
    entry_time: datetime
    stop_price: float
    trailing_stop: float
    risk_amount: float
    atr_at_entry: float

    @property
    def is_long(self) -> bool:
        return self.direction == SignalDirection.LONG

    def update_trailing_stop(self, current_price: float, atr: float, multiplier: float):
        """Update trailing stop based on price movement."""
        trailing_distance = atr * multiplier
        if self.is_long:
            new_stop = current_price - trailing_distance
            if new_stop > self.trailing_stop:
                self.trailing_stop = new_stop
        else:
            new_stop = current_price + trailing_distance
            if new_stop < self.trailing_stop:
                self.trailing_stop = new_stop


@dataclass
class TradeSignal:
    """Represents a trading signal with metadata."""
    symbol: Symbol
    direction: SignalDirection
    strength: float = 1.0  # Signal strength 0-1
    reason: str = ""
    indicators: Dict[str, float] = field(default_factory=dict)


# ============================================================================
# ABSTRACT BASE CLASSES
# ============================================================================

class SignalGenerator(ABC):
    """Abstract base class for signal generation strategies."""

    @abstractmethod
    def generate_signal(self, symbol: Symbol, data: 'SymbolData') -> TradeSignal:
        """Generate a trading signal for the given symbol."""
        pass

    @abstractmethod
    def is_ready(self, data: 'SymbolData') -> bool:
        """Check if the generator has enough data."""
        pass


class RiskManager(ABC):
    """Abstract base class for risk management."""

    @abstractmethod
    def calculate_position_size(
        self, signal: TradeSignal, price: float, atr: float, portfolio_value: float
    ) -> int:
        """Calculate position size for a trade."""
        pass

    @abstractmethod
    def can_take_trade(self, current_heat: float) -> bool:
        """Check if portfolio can take additional risk."""
        pass

    @abstractmethod
    def check_portfolio_risk(self, portfolio_value: float, high_watermark: float) -> bool:
        """Check if portfolio risk limits are breached."""
        pass


class ExitManager(ABC):
    """Abstract base class for exit management."""

    @abstractmethod
    def check_exit(
        self, position: Position, current_price: float, current_time: datetime, data: 'SymbolData'
    ) -> Optional[ExitReason]:
        """Check if position should be exited."""
        pass


# ============================================================================
# CONCRETE IMPLEMENTATIONS
# ============================================================================

class EMACrossoverSignalGenerator(SignalGenerator):
    """
    Generates signals based on EMA crossover with RSI and ADX confirmation.
    """

    def __init__(self, config: StrategyConfig):
        self.config = config

    def generate_signal(self, symbol: Symbol, data: 'SymbolData') -> TradeSignal:
        """Generate signal based on EMA crossover with confirmations."""
        if not self.is_ready(data):
            return TradeSignal(symbol=symbol, direction=SignalDirection.FLAT)

        # Trend filter - only trade trending markets
        adx = data.adx.current.value
        if adx < self.config.adx_threshold:
            return TradeSignal(
                symbol=symbol,
                direction=SignalDirection.FLAT,
                reason="ADX below threshold",
                indicators={'adx': adx}
            )

        # EMA values
        fast_ema = data.fast_ema.current.value
        slow_ema = data.slow_ema.current.value
        prev_fast = data.fast_ema_prev
        prev_slow = data.slow_ema_prev

        # Crossover detection
        bullish_cross = prev_fast <= prev_slow and fast_ema > slow_ema
        bearish_cross = prev_fast >= prev_slow and fast_ema < slow_ema

        # RSI confirmation
        rsi = data.rsi.current.value
        price = data.current_price

        indicators = {
            'fast_ema': fast_ema,
            'slow_ema': slow_ema,
            'rsi': rsi,
            'adx': adx
        }

        # Long signal
        if bullish_cross and rsi < self.config.rsi_overbought and price > slow_ema:
            strength = self._calculate_signal_strength(rsi, adx, is_long=True)
            return TradeSignal(
                symbol=symbol,
                direction=SignalDirection.LONG,
                strength=strength,
                reason="Bullish EMA cross with RSI confirmation",
                indicators=indicators
            )

        # Short signal
        if bearish_cross and rsi > self.config.rsi_oversold and price < slow_ema:
            strength = self._calculate_signal_strength(rsi, adx, is_long=False)
            return TradeSignal(
                symbol=symbol,
                direction=SignalDirection.SHORT,
                strength=strength,
                reason="Bearish EMA cross with RSI confirmation",
                indicators=indicators
            )

        return TradeSignal(symbol=symbol, direction=SignalDirection.FLAT, indicators=indicators)

    def _calculate_signal_strength(self, rsi: float, adx: float, is_long: bool) -> float:
        """Calculate signal strength based on indicator values."""
        # ADX contribution (higher = stronger trend)
        adx_score = min(adx / 50, 1.0)

        # RSI contribution
        if is_long:
            rsi_score = (self.config.rsi_overbought - rsi) / (self.config.rsi_overbought - 50)
        else:
            rsi_score = (rsi - self.config.rsi_oversold) / (50 - self.config.rsi_oversold)

        rsi_score = max(0, min(rsi_score, 1.0))

        return (adx_score * 0.6 + rsi_score * 0.4)

    def is_ready(self, data: 'SymbolData') -> bool:
        return data.is_ready


class ATRBasedRiskManager(RiskManager):
    """
    Risk manager using ATR-based position sizing.
    """

    def __init__(self, config: StrategyConfig):
        self.config = config

    def calculate_position_size(
        self, signal: TradeSignal, price: float, atr: float, portfolio_value: float
    ) -> int:
        """Calculate position size based on ATR and risk per trade."""
        risk_amount = portfolio_value * self.config.risk_per_trade
        stop_distance = atr * self.config.stop_loss_atr_mult

        if stop_distance <= 0:
            return 0

        # Base position size
        shares = int(risk_amount / stop_distance)

        # Apply signal strength scaling
        shares = int(shares * signal.strength)

        # Apply max position size limit
        max_shares = int((portfolio_value * self.config.max_position_size) / price)
        shares = min(shares, max_shares)

        return max(0, shares)

    def can_take_trade(self, current_heat: float) -> bool:
        """Check if portfolio heat allows new trades."""
        return current_heat < self.config.max_portfolio_heat

    def check_portfolio_risk(self, portfolio_value: float, high_watermark: float) -> bool:
        """Check if max drawdown is breached. Returns True if OK, False if breached."""
        if high_watermark <= 0:
            return True
        drawdown = (high_watermark - portfolio_value) / high_watermark
        return drawdown <= self.config.max_drawdown_pct


class MultiConditionExitManager(ExitManager):
    """
    Exit manager checking multiple exit conditions.
    """

    def __init__(self, config: StrategyConfig):
        self.config = config

    def check_exit(
        self, position: Position, current_price: float, current_time: datetime, data: 'SymbolData'
    ) -> Optional[ExitReason]:
        """Check all exit conditions in priority order."""

        # 1. Stop Loss
        if self._check_stop_loss(position, current_price):
            return ExitReason.STOP_LOSS

        # 2. Trailing Stop
        if self._check_trailing_stop(position, current_price):
            return ExitReason.TRAILING_STOP

        # 3. Take Profit
        if self._check_take_profit(position, current_price, data):
            return ExitReason.TAKE_PROFIT

        # 4. Time Exit
        if self._check_time_exit(position, current_time):
            return ExitReason.TIME_EXIT

        # 5. Signal Reversal
        if self._check_signal_reversal(position, data):
            return ExitReason.SIGNAL_REVERSAL

        return None

    def _check_stop_loss(self, position: Position, current_price: float) -> bool:
        if position.is_long:
            return current_price <= position.stop_price
        return current_price >= position.stop_price

    def _check_trailing_stop(self, position: Position, current_price: float) -> bool:
        if position.is_long:
            return current_price <= position.trailing_stop
        return current_price >= position.trailing_stop

    def _check_take_profit(self, position: Position, current_price: float, data: 'SymbolData') -> bool:
        atr = data.atr.current.value
        take_profit_distance = atr * self.config.take_profit_atr_mult

        if position.is_long:
            return current_price >= position.entry_price + take_profit_distance
        return current_price <= position.entry_price - take_profit_distance

    def _check_time_exit(self, position: Position, current_time: datetime) -> bool:
        days_held = (current_time - position.entry_time).days
        return days_held >= self.config.max_holding_days

    def _check_signal_reversal(self, position: Position, data: 'SymbolData') -> bool:
        fast_ema = data.fast_ema.current.value
        slow_ema = data.slow_ema.current.value

        if position.is_long:
            return fast_ema < slow_ema * 0.99
        return fast_ema > slow_ema * 1.01


# ============================================================================
# SYMBOL DATA CONTAINER
# ============================================================================

class SymbolData:
    """
    Container for per-symbol indicators and data.
    Encapsulates all technical indicators for a single security.
    """

    def __init__(
        self,
        algorithm: QCAlgorithm,
        symbol: Symbol,
        config: StrategyConfig,
        resolution: Resolution = Resolution.HOUR
    ):
        self.symbol = symbol
        self.algorithm = algorithm
        self.config = config
        self._current_price = 0.0

        # Initialize indicators
        self.fast_ema = algorithm.EMA(symbol, config.fast_ema_period, resolution)
        self.slow_ema = algorithm.EMA(symbol, config.slow_ema_period, resolution)
        self.rsi = algorithm.RSI(symbol, config.rsi_period, MovingAverageType.WILDERS, resolution)
        self.adx = algorithm.ADX(symbol, config.adx_period, resolution)
        self.atr = algorithm.ATR(symbol, config.atr_period, MovingAverageType.SIMPLE, resolution)

        # MACD for additional signals
        self.macd = algorithm.MACD(symbol, 12, 26, 9, MovingAverageType.EXPONENTIAL, resolution)

        # Bollinger Bands
        self.bb = algorithm.BB(symbol, 20, 2, resolution)

        # Track previous values for crossover detection
        self.fast_ema_prev = 0.0
        self.slow_ema_prev = 0.0

        # Historical data
        self.price_history = deque(maxlen=100)
        self.volume_history = deque(maxlen=20)

        # Register callbacks
        self.fast_ema.Updated += self._on_fast_ema_updated
        self.slow_ema.Updated += self._on_slow_ema_updated

    def _on_fast_ema_updated(self, sender, updated):
        self.fast_ema_prev = self.fast_ema.Current.Value

    def _on_slow_ema_updated(self, sender, updated):
        self.slow_ema_prev = self.slow_ema.Current.Value

    @property
    def is_ready(self) -> bool:
        """Check if all indicators have sufficient data."""
        return (
            self.fast_ema.IsReady and
            self.slow_ema.IsReady and
            self.rsi.IsReady and
            self.adx.IsReady and
            self.atr.IsReady
        )

    @property
    def current_price(self) -> float:
        return self._current_price

    def update(self, price: float, volume: float = 0):
        """Update price and volume history."""
        self._current_price = price
        self.price_history.append(price)
        if volume > 0:
            self.volume_history.append(volume)

    def get_volatility_percentile(self, lookback: int = 60) -> float:
        """Calculate current volatility percentile."""
        if not self.atr.IsReady:
            return 0.5

        # Would need historical ATR values - simplified version
        current_atr = self.atr.Current.Value
        avg_price = np.mean(list(self.price_history)) if self.price_history else current_atr
        return min(current_atr / avg_price, 1.0) if avg_price > 0 else 0.5


# ============================================================================
# POSITION MANAGER
# ============================================================================

class PositionManager:
    """
    Manages all open positions and their lifecycle.
    """

    def __init__(self, algorithm: QCAlgorithm, config: StrategyConfig):
        self.algorithm = algorithm
        self.config = config
        self.positions: Dict[Symbol, Position] = {}

    def has_position(self, symbol: Symbol) -> bool:
        return symbol in self.positions

    def get_position(self, symbol: Symbol) -> Optional[Position]:
        return self.positions.get(symbol)

    def get_total_risk(self) -> float:
        """Calculate total portfolio heat from all positions."""
        portfolio_value = self.algorithm.Portfolio.TotalPortfolioValue
        if portfolio_value <= 0:
            return 0
        return sum(p.risk_amount for p in self.positions.values()) / portfolio_value

    def open_position(
        self,
        symbol: Symbol,
        signal: TradeSignal,
        quantity: int,
        fill_price: float,
        fill_time: datetime,
        atr: float
    ) -> Position:
        """Open a new position and track it."""
        stop_distance = atr * self.config.stop_loss_atr_mult

        if signal.direction == SignalDirection.LONG:
            stop_price = fill_price - stop_distance
        else:
            stop_price = fill_price + stop_distance

        risk_amount = abs(quantity) * stop_distance

        position = Position(
            symbol=symbol,
            direction=signal.direction,
            quantity=quantity,
            entry_price=fill_price,
            entry_time=fill_time,
            stop_price=stop_price,
            trailing_stop=stop_price,
            risk_amount=risk_amount,
            atr_at_entry=atr
        )

        self.positions[symbol] = position
        return position

    def close_position(self, symbol: Symbol) -> Optional[Position]:
        """Remove position from tracking."""
        return self.positions.pop(symbol, None)

    def update_trailing_stops(self, symbol_data_map: Dict[Symbol, SymbolData]):
        """Update trailing stops for all positions."""
        for symbol, position in self.positions.items():
            if symbol in symbol_data_map:
                data = symbol_data_map[symbol]
                current_price = data.current_price
                atr = data.atr.Current.Value if data.atr.IsReady else position.atr_at_entry

                position.update_trailing_stop(
                    current_price, atr, self.config.trailing_stop_atr_mult
                )


# ============================================================================
# PERFORMANCE TRACKER
# ============================================================================

class PerformanceTracker:
    """
    Tracks trading performance metrics.
    """

    def __init__(self, initial_capital: float):
        self.initial_capital = initial_capital
        self.high_watermark = initial_capital
        self.trades: List[Dict] = []
        self.daily_returns: List[float] = []
        self._prev_value = initial_capital

    def update(self, portfolio_value: float):
        """Update performance metrics."""
        # Update high watermark
        if portfolio_value > self.high_watermark:
            self.high_watermark = portfolio_value

        # Track daily return
        if self._prev_value > 0:
            daily_return = (portfolio_value - self._prev_value) / self._prev_value
            self.daily_returns.append(daily_return)
        self._prev_value = portfolio_value

    def record_trade(
        self,
        symbol: Symbol,
        direction: SignalDirection,
        entry_price: float,
        exit_price: float,
        quantity: int,
        reason: ExitReason
    ):
        """Record a completed trade."""
        if direction == SignalDirection.LONG:
            pnl = (exit_price - entry_price) * quantity
            pnl_pct = (exit_price - entry_price) / entry_price
        else:
            pnl = (entry_price - exit_price) * abs(quantity)
            pnl_pct = (entry_price - exit_price) / entry_price

        self.trades.append({
            'symbol': str(symbol),
            'direction': direction.name,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'quantity': quantity,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'exit_reason': reason.value
        })

    @property
    def current_drawdown(self) -> float:
        """Calculate current drawdown from high watermark."""
        if self.high_watermark <= 0:
            return 0
        return (self.high_watermark - self._prev_value) / self.high_watermark

    @property
    def win_rate(self) -> float:
        """Calculate win rate."""
        if not self.trades:
            return 0
        wins = sum(1 for t in self.trades if t['pnl'] > 0)
        return wins / len(self.trades)

    @property
    def sharpe_ratio(self) -> float:
        """Calculate Sharpe ratio (annualized)."""
        if len(self.daily_returns) < 20:
            return 0
        returns = np.array(self.daily_returns)
        if returns.std() == 0:
            return 0
        return (returns.mean() / returns.std()) * np.sqrt(252)

    def get_summary(self) -> Dict:
        """Get performance summary."""
        return {
            'total_trades': len(self.trades),
            'win_rate': self.win_rate,
            'sharpe_ratio': self.sharpe_ratio,
            'max_drawdown': max(self.current_drawdown, 0),
            'total_pnl': sum(t['pnl'] for t in self.trades)
        }


# ============================================================================
# MAIN STRATEGY CLASS
# ============================================================================

class ComprehensiveStrategyTemplate(QCAlgorithm):
    """
    Comprehensive QuantConnect Strategy Template with OOP Architecture.

    Components:
    - SignalGenerator: Generates entry signals (pluggable)
    - RiskManager: Handles position sizing and portfolio risk
    - ExitManager: Manages exit conditions
    - PositionManager: Tracks open positions
    - PerformanceTracker: Monitors strategy performance

    This modular design allows easy customization by swapping components.
    """

    def Initialize(self):
        """Initialize algorithm with all components."""

        # ============================================================
        # 1. BASIC SETUP
        # ============================================================
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        self.SetBrokerageModel(BrokerageName.InteractiveBrokersBrokerage, AccountType.Margin)

        # ============================================================
        # 2. CONFIGURATION
        # ============================================================
        self.config = StrategyConfig(
            fast_ema_period=12,
            slow_ema_period=26,
            rsi_period=14,
            adx_period=14,
            adx_threshold=25,
            atr_period=14,
            risk_per_trade=0.02,
            max_position_size=0.25,
            stop_loss_atr_mult=2.0,
            trailing_stop_atr_mult=3.0,
            take_profit_atr_mult=4.0,
            max_holding_days=20,
            max_portfolio_heat=0.06,
            max_drawdown_pct=0.15
        )

        # ============================================================
        # 3. INITIALIZE COMPONENTS
        # ============================================================
        self.signal_generator = EMACrossoverSignalGenerator(self.config)
        self.risk_manager = ATRBasedRiskManager(self.config)
        self.exit_manager = MultiConditionExitManager(self.config)
        self.position_manager = PositionManager(self, self.config)
        self.performance_tracker = PerformanceTracker(100000)

        # ============================================================
        # 4. UNIVERSE SELECTION
        # ============================================================
        self.symbols = ["SPY", "QQQ", "IWM", "EFA", "EEM",
                       "TLT", "GLD", "USO", "XLF", "XLK"]

        self.symbol_data: Dict[Symbol, SymbolData] = {}

        for ticker in self.symbols:
            security = self.AddEquity(ticker, Resolution.Hour)
            security.SetDataNormalizationMode(DataNormalizationMode.Adjusted)

            self.symbol_data[security.Symbol] = SymbolData(
                self, security.Symbol, self.config, Resolution.Hour
            )

        # ============================================================
        # 5. WARMUP
        # ============================================================
        warmup_days = max(
            self.config.slow_ema_period,
            self.config.adx_period,
            self.config.atr_period
        ) + 10
        self.SetWarmUp(timedelta(days=warmup_days))

        # ============================================================
        # 6. SCHEDULED EVENTS
        # ============================================================
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.AfterMarketOpen("SPY", 30),
            self.CheckEntries
        )

        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.BeforeMarketClose("SPY", 30),
            self.CheckExits
        )

        self.Schedule.On(
            self.DateRules.Every(DayOfWeek.Friday),
            self.TimeRules.BeforeMarketClose("SPY", 60),
            self.WeeklyReview
        )

    # ================================================================
    # MAIN DATA HANDLER
    # ================================================================
    def OnData(self, data: Slice):
        """Process incoming data."""
        if self.IsWarmingUp:
            return

        # Update symbol data
        for symbol, sym_data in self.symbol_data.items():
            if data.ContainsKey(symbol):
                bar = data[symbol]
                sym_data.update(bar.Price, bar.Volume)

        # Update performance tracker
        self.performance_tracker.update(self.Portfolio.TotalPortfolioValue)

        # Check portfolio risk
        if not self.risk_manager.check_portfolio_risk(
            self.Portfolio.TotalPortfolioValue,
            self.performance_tracker.high_watermark
        ):
            self.Liquidate(tag="MAX_DRAWDOWN_BREACH")
            self.Log(f"LIQUIDATED: Max drawdown breached")
            return

        # Update trailing stops
        self.position_manager.update_trailing_stops(self.symbol_data)

    # ================================================================
    # ENTRY LOGIC
    # ================================================================
    def CheckEntries(self):
        """Evaluate entry signals for all symbols."""
        if self.IsWarmingUp:
            return

        current_heat = self.position_manager.get_total_risk()

        for symbol, sym_data in self.symbol_data.items():
            # Skip if already in position
            if self.position_manager.has_position(symbol):
                continue

            # Skip if indicators not ready
            if not self.signal_generator.is_ready(sym_data):
                continue

            # Check portfolio heat
            if not self.risk_manager.can_take_trade(current_heat):
                self.Debug(f"Portfolio heat limit reached: {current_heat:.2%}")
                break

            # Generate signal
            signal = self.signal_generator.generate_signal(symbol, sym_data)

            if signal.direction != SignalDirection.FLAT:
                self.ExecuteEntry(symbol, sym_data, signal)

    def ExecuteEntry(self, symbol: Symbol, sym_data: SymbolData, signal: TradeSignal):
        """Execute entry order."""
        price = self.Securities[symbol].Price
        atr = sym_data.atr.Current.Value

        # Calculate position size
        shares = self.risk_manager.calculate_position_size(
            signal, price, atr, self.Portfolio.TotalPortfolioValue
        )

        if shares <= 0:
            return

        # Execute order
        quantity = shares if signal.direction == SignalDirection.LONG else -shares
        direction = "LONG" if signal.direction == SignalDirection.LONG else "SHORT"

        ticket = self.MarketOrder(
            symbol, quantity,
            tag=f"{direction}_ENTRY|{signal.reason}|strength:{signal.strength:.2f}"
        )

        if ticket.Status == OrderStatus.Filled:
            fill_price = ticket.AverageFillPrice

            position = self.position_manager.open_position(
                symbol, signal, quantity, fill_price, self.Time, atr
            )

            self.Log(
                f"ENTRY: {symbol} {direction} {abs(quantity)} @ {fill_price:.2f} | "
                f"Stop: {position.stop_price:.2f} | Strength: {signal.strength:.2f}"
            )

    # ================================================================
    # EXIT LOGIC
    # ================================================================
    def CheckExits(self):
        """Evaluate exit conditions for all positions."""
        for symbol in list(self.position_manager.positions.keys()):
            if not self.Portfolio[symbol].Invested:
                self.position_manager.close_position(symbol)
                continue

            position = self.position_manager.get_position(symbol)
            if position is None:
                continue

            sym_data = self.symbol_data.get(symbol)
            if sym_data is None:
                continue

            current_price = self.Securities[symbol].Price

            exit_reason = self.exit_manager.check_exit(
                position, current_price, self.Time, sym_data
            )

            if exit_reason:
                self.ExecuteExit(symbol, position, exit_reason)

    def ExecuteExit(self, symbol: Symbol, position: Position, reason: ExitReason):
        """Execute exit order."""
        current_price = self.Securities[symbol].Price

        # Record trade
        self.performance_tracker.record_trade(
            symbol=symbol,
            direction=position.direction,
            entry_price=position.entry_price,
            exit_price=current_price,
            quantity=position.quantity,
            reason=reason
        )

        # Calculate P&L for logging
        if position.is_long:
            pnl_pct = (current_price - position.entry_price) / position.entry_price
        else:
            pnl_pct = (position.entry_price - current_price) / position.entry_price

        # Close position
        self.Liquidate(symbol, tag=f"EXIT_{reason.value}")

        self.Log(
            f"EXIT: {symbol} | Reason: {reason.value} | "
            f"Entry: {position.entry_price:.2f} | Exit: {current_price:.2f} | "
            f"P&L: {pnl_pct:.2%}"
        )

        # Remove from tracking
        self.position_manager.close_position(symbol)

    # ================================================================
    # PORTFOLIO MANAGEMENT
    # ================================================================
    def WeeklyReview(self):
        """Weekly portfolio review."""
        self.Log("=" * 50)
        self.Log("WEEKLY PORTFOLIO REVIEW")
        self.Log(f"Portfolio Value: ${self.Portfolio.TotalPortfolioValue:,.2f}")
        self.Log(f"Cash: ${self.Portfolio.Cash:,.2f}")

        # Performance summary
        summary = self.performance_tracker.get_summary()
        self.Log(f"Total Trades: {summary['total_trades']}")
        self.Log(f"Win Rate: {summary['win_rate']:.1%}")
        self.Log(f"Sharpe Ratio: {summary['sharpe_ratio']:.2f}")
        self.Log(f"Current Drawdown: {self.performance_tracker.current_drawdown:.2%}")

        # Open positions
        for symbol, position in self.position_manager.positions.items():
            current_price = self.Securities[symbol].Price
            if position.is_long:
                pnl_pct = (current_price - position.entry_price) / position.entry_price
            else:
                pnl_pct = (position.entry_price - current_price) / position.entry_price
            self.Log(f"  {symbol}: {position.quantity} shares | Unrealized: {pnl_pct:.2%}")

        self.Log("=" * 50)

    # ================================================================
    # EVENTS
    # ================================================================
    def OnOrderEvent(self, orderEvent):
        """Handle order events."""
        if orderEvent.Status == OrderStatus.Filled:
            self.Debug(
                f"Order Filled: {orderEvent.Symbol} | "
                f"Qty: {orderEvent.FillQuantity} | "
                f"Price: {orderEvent.FillPrice}"
            )

    def OnEndOfAlgorithm(self):
        """Final summary."""
        self.Log("=" * 50)
        self.Log("ALGORITHM COMPLETE")
        self.Log(f"Final Portfolio Value: ${self.Portfolio.TotalPortfolioValue:,.2f}")

        summary = self.performance_tracker.get_summary()
        total_return = (self.Portfolio.TotalPortfolioValue / 100000 - 1)
        self.Log(f"Total Return: {total_return:.2%}")
        self.Log(f"Total Trades: {summary['total_trades']}")
        self.Log(f"Win Rate: {summary['win_rate']:.1%}")
        self.Log(f"Sharpe Ratio: {summary['sharpe_ratio']:.2f}")
        self.Log(f"Total P&L: ${summary['total_pnl']:,.2f}")
        self.Log("=" * 50)
