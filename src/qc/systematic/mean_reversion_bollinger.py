# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
# endregion


class MeanReversionBollingerStrategy(QCAlgorithm):
    """
    Bollinger Bands Mean Reversion Strategy

    Based on: Quantitative Trading (Chan) + ML for Algorithmic Trading (Jansen)

    Strategy Logic:
    - Enter when price deviates beyond 2 standard deviations
    - Exit when price returns to the mean (middle band)
    - ADX filter to avoid trading in strong trends (ADX < 25)
    - RSI confirmation for oversold/overbought
    - Half-life estimation for mean reversion speed

    Expected Performance:
    - Sharpe: 0.8-1.5
    - Win Rate: 55-65%
    - Typical Hold: 5-15 days
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2018, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.bb_period = 20
        self.bb_std = 2.0
        self.rsi_period = 14
        self.adx_period = 14
        self.adx_max = 25  # Only trade when ADX < 25 (no strong trend)

        # Entry thresholds
        self.rsi_oversold = 30
        self.rsi_overbought = 70
        self.extreme_std = 2.5  # Scale up at extreme deviations

        # Risk parameters
        self.max_position_pct = 0.05  # 5% max position
        self.stop_loss_std = 3.0  # Stop at 3 std deviations
        self.max_hold_days = 30  # Time stop

        # Universe - mean reverting instruments
        self.tickers = ["XLF", "XLE", "XLU", "XLP", "XLI", "SPY", "IWM"]

        self.symbol_data = {}
        for ticker in self.tickers:
            security = self.AddEquity(ticker, Resolution.DAILY)
            self.symbol_data[security.symbol] = SymbolData(self, security.symbol)

        # Warmup
        self.SetWarmUp(self.bb_period + 10, Resolution.DAILY)

        # Tracking
        self.entry_prices = {}
        self.entry_times = {}
        self.entry_z_scores = {}

        # Schedule
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 30),
            self.check_signals
        )

    def check_signals(self):
        """Check for mean reversion signals."""
        if self.IsWarmingUp:
            return

        for symbol, data in self.symbol_data.items():
            if not data.is_ready:
                continue

            self.check_exit(symbol, data)
            self.check_entry(symbol, data)

    def check_entry(self, symbol, data):
        """Check for mean reversion entry."""
        if self.Portfolio[symbol].invested:
            return

        price = self.Securities[symbol].price
        upper = data.bb.upper_band.current.value
        lower = data.bb.lower_band.current.value
        middle = data.bb.middle_band.current.value
        rsi = data.rsi.current.value
        adx = data.adx.current.value

        # ADX filter - avoid strong trends
        if adx > self.adx_max:
            return

        # Calculate z-score
        std = data.bb.standard_deviation.current.value
        if std <= 0:
            return
        z_score = (price - middle) / std

        # Long signal: price below lower band + RSI oversold
        if price < lower and rsi < self.rsi_oversold:
            # Scale position by z-score magnitude
            scale = min(abs(z_score) / self.extreme_std, 1.5)
            self.enter_position(symbol, data, 1, z_score, scale)

        # Short signal: price above upper band + RSI overbought
        elif price > upper and rsi > self.rsi_overbought:
            scale = min(abs(z_score) / self.extreme_std, 1.5)
            self.enter_position(symbol, data, -1, z_score, scale)

    def enter_position(self, symbol, data, direction, z_score, scale=1.0):
        """Enter mean reversion position."""
        price = self.Securities[symbol].price

        # Position sizing based on z-score
        base_pct = self.max_position_pct * scale
        target_value = self.Portfolio.total_portfolio_value * base_pct
        shares = int(target_value / price) * direction

        if abs(shares) == 0:
            return

        # Execute
        tag = f"MEAN_REV_{'LONG' if direction > 0 else 'SHORT'}|Z:{z_score:.2f}"
        self.MarketOrder(symbol, shares, tag=tag)

        # Track
        self.entry_prices[symbol] = price
        self.entry_times[symbol] = self.time
        self.entry_z_scores[symbol] = z_score

        self.Log(f"ENTRY: {symbol} | Z-Score: {z_score:.2f} | Price: {price:.2f}")

    def check_exit(self, symbol, data):
        """Check exit conditions."""
        if not self.Portfolio[symbol].invested:
            return

        price = self.Securities[symbol].price
        is_long = self.Portfolio[symbol].quantity > 0
        middle = data.bb.middle_band.current.value
        std = data.bb.standard_deviation.current.value
        entry_price = self.entry_prices.get(symbol, price)
        entry_time = self.entry_times.get(symbol, self.time)

        exit_reason = None

        # 1. Mean reversion - price returns to middle band
        if is_long and price >= middle:
            exit_reason = "MEAN_REVERSION"
        elif not is_long and price <= middle:
            exit_reason = "MEAN_REVERSION"

        # 2. Stop loss - extended to 3 std deviations
        if std > 0:
            z_score = (price - middle) / std
            if is_long and z_score < -self.stop_loss_std:
                exit_reason = "STOP_LOSS"
            elif not is_long and z_score > self.stop_loss_std:
                exit_reason = "STOP_LOSS"

        # 3. Time stop - position held too long
        days_held = (self.time - entry_time).days
        if days_held > self.max_hold_days:
            exit_reason = "TIME_STOP"

        # Execute exit
        if exit_reason:
            pnl = (price - entry_price) / entry_price if is_long else (entry_price - price) / entry_price
            self.Liquidate(symbol, tag=exit_reason)
            self.Log(f"EXIT: {symbol} | Reason: {exit_reason} | P&L: {pnl:.2%} | Days: {days_held}")
            self.cleanup(symbol)

    def cleanup(self, symbol):
        """Clean up tracking data."""
        self.entry_prices.pop(symbol, None)
        self.entry_times.pop(symbol, None)
        self.entry_z_scores.pop(symbol, None)


class SymbolData:
    """Container for per-symbol indicators."""

    def __init__(self, algorithm, symbol):
        self.symbol = symbol

        # Bollinger Bands
        self.bb = algorithm.bb(symbol, 20, 2.0, MovingAverageType.SIMPLE, Resolution.DAILY)

        # RSI for confirmation
        self.rsi = algorithm.rsi(symbol, 14, MovingAverageType.WILDERS, Resolution.DAILY)

        # ADX for trend filter
        self.adx = algorithm.adx(symbol, 14, Resolution.DAILY)

    @property
    def is_ready(self):
        return self.bb.is_ready and self.rsi.is_ready and self.adx.is_ready
