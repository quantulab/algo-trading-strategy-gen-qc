# region imports
from AlgorithmImports import *
from datetime import timedelta
# endregion


class TrendFollowingMAStrategy(QCAlgorithm):
    """
    Moving Average Trend Following Strategy

    Based on: ML for Algorithmic Trading (Jansen) + Quantitative Trading (Chan)

    Strategy Logic:
    - Uses EMA crossover (20/50) for entry signals
    - 200-day SMA as regime filter (only long above, short below)
    - ADX filter for trend strength (only trade when ADX > 20)
    - ATR-based position sizing and trailing stops
    - Golden cross (fast > slow) = long, Death cross = short

    Expected Performance:
    - Sharpe: 0.5-1.0
    - Win Rate: 35-45% (low win rate, high payoff)
    - Typical Hold: 20-60 days
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2018, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.fast_period = 20
        self.slow_period = 50
        self.trend_period = 200
        self.atr_period = 14
        self.adx_period = 14
        self.adx_threshold = 20  # Only trade when ADX > 20

        # Risk parameters
        self.risk_per_trade = 0.01  # 1% risk per trade
        self.atr_stop_multiplier = 3.0
        self.atr_trail_multiplier = 2.0
        self.max_position_pct = 0.10  # 10% max position
        self.max_portfolio_heat = 0.25  # 25% max portfolio at risk

        # Universe - multi-asset trend following
        self.symbols_config = [
            ("SPY", "Equity"),
            ("QQQ", "Equity"),
            ("IWM", "Equity"),
            ("EFA", "Equity"),
            ("EEM", "Equity"),
            ("TLT", "Equity"),
            ("GLD", "Equity"),
        ]

        self.symbol_data = {}
        for ticker, _ in self.symbols_config:
            security = self.AddEquity(ticker, Resolution.DAILY)
            self.symbol_data[security.symbol] = SymbolData(self, security.symbol)

        # Warmup
        self.SetWarmUp(self.trend_period + 10, Resolution.DAILY)

        # Tracking
        self.entry_prices = {}
        self.stop_prices = {}
        self.trailing_stops = {}

        # Schedule rebalance
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 30),
            self.check_signals
        )

    def check_signals(self):
        """Check for entry and exit signals."""
        if self.IsWarmingUp:
            return

        for symbol, data in self.symbol_data.items():
            if not data.is_ready:
                continue

            self.check_exit(symbol, data)
            self.check_entry(symbol, data)

    def check_entry(self, symbol, data):
        """Check for entry signals based on MA crossover."""
        if self.Portfolio[symbol].invested:
            return

        # Get indicator values
        fast = data.fast_ema.current.value
        slow = data.slow_ema.current.value
        trend = data.trend_sma.current.value
        adx = data.adx.current.value
        price = self.Securities[symbol].price

        # ADX filter - only trade in trending markets
        if adx < self.adx_threshold:
            return

        # Check portfolio heat
        current_heat = len([s for s in self.symbol_data if self.Portfolio[s].invested]) * self.risk_per_trade
        if current_heat >= self.max_portfolio_heat:
            return

        # Golden Cross - Long signal
        if data.prev_fast <= data.prev_slow and fast > slow:
            # Confirmation: price above 200-day (bullish regime)
            if price > trend:
                self.enter_position(symbol, data, 1)

        # Death Cross - Short signal
        elif data.prev_fast >= data.prev_slow and fast < slow:
            # Confirmation: price below 200-day (bearish regime)
            if price < trend:
                self.enter_position(symbol, data, -1)

    def enter_position(self, symbol, data, direction):
        """Enter position with ATR-based sizing."""
        price = self.Securities[symbol].price
        atr = data.atr.current.value

        # Position sizing: Risk / ATR
        risk_amount = self.Portfolio.total_portfolio_value * self.risk_per_trade
        stop_distance = atr * self.atr_stop_multiplier

        if stop_distance <= 0:
            return

        shares = int(risk_amount / stop_distance)

        # Apply max position limit
        max_shares = int(self.Portfolio.total_portfolio_value * self.max_position_pct / price)
        shares = min(shares, max_shares)

        if shares <= 0:
            return

        quantity = shares * direction

        # Execute order
        tag = "GOLDEN_CROSS" if direction > 0 else "DEATH_CROSS"
        self.MarketOrder(symbol, quantity, tag=tag)

        # Set stops
        if direction > 0:
            self.stop_prices[symbol] = price - stop_distance
            self.trailing_stops[symbol] = price - (atr * self.atr_trail_multiplier)
        else:
            self.stop_prices[symbol] = price + stop_distance
            self.trailing_stops[symbol] = price + (atr * self.atr_trail_multiplier)

        self.entry_prices[symbol] = price

        self.Log(f"ENTRY: {symbol} {'LONG' if direction > 0 else 'SHORT'} {abs(quantity)} @ {price:.2f} | Stop: {self.stop_prices[symbol]:.2f}")

    def check_exit(self, symbol, data):
        """Check exit conditions."""
        if not self.Portfolio[symbol].invested:
            return

        price = self.Securities[symbol].price
        is_long = self.Portfolio[symbol].quantity > 0
        atr = data.atr.current.value
        fast = data.fast_ema.current.value
        slow = data.slow_ema.current.value
        trend = data.trend_sma.current.value

        exit_reason = None

        # 1. Crossover exit - reverse signal
        if is_long and fast < slow:
            exit_reason = "CROSSOVER_EXIT"
        elif not is_long and fast > slow:
            exit_reason = "CROSSOVER_EXIT"

        # 2. Regime exit - price crosses 200-day against position
        if is_long and price < trend:
            exit_reason = "REGIME_EXIT"
        elif not is_long and price > trend:
            exit_reason = "REGIME_EXIT"

        # 3. Stop loss
        if symbol in self.stop_prices:
            if is_long and price <= self.stop_prices[symbol]:
                exit_reason = "STOP_LOSS"
            elif not is_long and price >= self.stop_prices[symbol]:
                exit_reason = "STOP_LOSS"

        # 4. Trailing stop
        if symbol in self.trailing_stops:
            if is_long and price <= self.trailing_stops[symbol]:
                exit_reason = "TRAILING_STOP"
            elif not is_long and price >= self.trailing_stops[symbol]:
                exit_reason = "TRAILING_STOP"

        # Execute exit
        if exit_reason:
            entry = self.entry_prices.get(symbol, price)
            pnl = (price - entry) / entry if is_long else (entry - price) / entry
            self.Liquidate(symbol, tag=exit_reason)
            self.Log(f"EXIT: {symbol} | Reason: {exit_reason} | P&L: {pnl:.2%}")
            self.cleanup(symbol)
        else:
            # Update trailing stop
            self.update_trailing_stop(symbol, data, is_long)

    def update_trailing_stop(self, symbol, data, is_long):
        """Update trailing stop based on ATR."""
        if symbol not in self.trailing_stops:
            return

        price = self.Securities[symbol].price
        atr = data.atr.current.value
        trail_distance = atr * self.atr_trail_multiplier

        if is_long:
            new_stop = price - trail_distance
            if new_stop > self.trailing_stops[symbol]:
                self.trailing_stops[symbol] = new_stop
        else:
            new_stop = price + trail_distance
            if new_stop < self.trailing_stops[symbol]:
                self.trailing_stops[symbol] = new_stop

    def cleanup(self, symbol):
        """Clean up tracking data."""
        self.entry_prices.pop(symbol, None)
        self.stop_prices.pop(symbol, None)
        self.trailing_stops.pop(symbol, None)

    def OnData(self, data):
        """Update previous values for crossover detection."""
        for symbol, sd in self.symbol_data.items():
            if sd.fast_ema.is_ready:
                sd.prev_fast = sd.fast_ema.current.value
            if sd.slow_ema.is_ready:
                sd.prev_slow = sd.slow_ema.current.value


class SymbolData:
    """Container for per-symbol indicators."""

    def __init__(self, algorithm, symbol):
        self.symbol = symbol

        # Moving averages
        self.fast_ema = algorithm.ema(symbol, 20, Resolution.DAILY)
        self.slow_ema = algorithm.ema(symbol, 50, Resolution.DAILY)
        self.trend_sma = algorithm.sma(symbol, 200, Resolution.DAILY)

        # Trend strength
        self.adx = algorithm.adx(symbol, 14, Resolution.DAILY)

        # Volatility
        self.atr = algorithm.atr(symbol, 14, MovingAverageType.SIMPLE, Resolution.DAILY)

        # Previous values for crossover
        self.prev_fast = 0
        self.prev_slow = 0

    @property
    def is_ready(self):
        return (self.fast_ema.is_ready and self.slow_ema.is_ready and
                self.trend_sma.is_ready and self.adx.is_ready and self.atr.is_ready)
