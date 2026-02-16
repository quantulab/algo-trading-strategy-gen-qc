# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
# endregion


class MidCapRelativeWeaknessStrategy(QCAlgorithm):
    """
    Mid Cap Relative Weakness Short Strategy

    Based on: Algorithmic Short Selling with Python (Bernut)

    Strategy Logic:
    - Short mid-cap stocks showing persistent underperformance vs benchmark
    - Use relative series (stock/benchmark - 1) for signal
    - Floor/ceiling regime detection for timing
    - Exit when relative weakness reverses

    Expected Performance:
    - Win Rate: 50-55%
    - Risk/Reward: 1.5:1 to 2.5:1
    - Hold Time: 2-8 weeks
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2018, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.relative_lookback = 63  # 3 months
        self.relative_threshold = -0.05  # -5% relative weakness
        self.regime_lookback = 5  # Days for swing detection
        self.max_loss_pct = 0.15  # 15% max loss
        self.max_sector_short = 0.15  # 15% max per sector

        # Benchmark
        self.benchmark = self.AddEquity("SPY", Resolution.DAILY).symbol

        # Universe
        self.UniverseSettings.resolution = Resolution.DAILY
        self.AddUniverse(self.coarse_selection, self.fine_selection)

        # Tracking
        self.relative_series = {}
        self.regime_state = {}
        self.positions = {}

        # Schedule weekly signal check
        self.Schedule.on(
            self.DateRules.every(DayOfWeek.MONDAY),
            self.TimeRules.after_market_open("SPY", 60),
            self.check_signals
        )

    def coarse_selection(self, coarse):
        """Coarse filter for mid-caps."""
        selected = [x for x in coarse
                   if x.has_fundamental_data
                   and x.price > 10
                   and x.dollar_volume > 2000000]

        return [x.symbol for x in sorted(selected,
                key=lambda x: x.dollar_volume, reverse=True)[:200]]

    def fine_selection(self, fine):
        """Fine filter for mid-cap range."""
        # Mid-cap: $300M - $10B
        mid_caps = [x for x in fine
                   if x.market_cap > 300e6 and x.market_cap < 10e9]

        return [x.symbol for x in mid_caps]

    def check_signals(self):
        """Check for relative weakness signals."""
        if self.IsWarmingUp:
            return

        for symbol in self.ActiveSecurities.keys:
            if symbol == self.benchmark:
                continue

            self.calculate_relative_series(symbol)
            self.calculate_regime(symbol)

            if self.Portfolio[symbol].invested:
                self.check_exit(symbol)
            else:
                self.check_entry(symbol)

    def calculate_relative_series(self, symbol):
        """Calculate relative performance vs benchmark."""
        stock_history = self.History(symbol, self.relative_lookback, Resolution.DAILY)
        bench_history = self.History(self.benchmark, self.relative_lookback, Resolution.DAILY)

        if stock_history.empty or bench_history.empty:
            return

        if len(stock_history) < self.relative_lookback or len(bench_history) < self.relative_lookback:
            return

        stock_prices = stock_history['close'].values
        bench_prices = bench_history['close'].values

        # Normalize to start
        stock_returns = stock_prices / stock_prices[0] - 1
        bench_returns = bench_prices / bench_prices[0] - 1

        # Relative series
        relative = stock_returns - bench_returns

        self.relative_series[symbol] = {
            'current': relative[-1],
            'trend': relative[-1] - relative[-21] if len(relative) >= 21 else 0,
            'series': relative
        }

    def calculate_regime(self, symbol):
        """Calculate regime using floor/ceiling method."""
        history = self.History(symbol, 63, Resolution.DAILY)
        if history.empty or len(history) < 21:
            return

        closes = history['close'].values

        # Find recent floors and ceilings
        floors = []
        ceilings = []

        for i in range(self.regime_lookback, len(closes) - self.regime_lookback):
            window = closes[i - self.regime_lookback:i + self.regime_lookback + 1]
            if closes[i] == min(window):
                floors.append(closes[i])
            if closes[i] == max(window):
                ceilings.append(closes[i])

        current = closes[-1]

        # Bearish regime: making lower lows
        if floors and current < min(floors[-3:] if len(floors) >= 3 else floors):
            regime = "bearish"
        # Bullish regime: making higher highs
        elif ceilings and current > max(ceilings[-3:] if len(ceilings) >= 3 else ceilings):
            regime = "bullish"
        else:
            regime = "neutral"

        self.regime_state[symbol] = regime

    def check_entry(self, symbol):
        """Check for short entry signal."""
        if symbol not in self.relative_series or symbol not in self.regime_state:
            return

        relative = self.relative_series[symbol]
        regime = self.regime_state[symbol]

        # Entry criteria:
        # 1. Relative weakness below threshold (-5%)
        # 2. Relative trend is negative (getting worse)
        # 3. Regime is bearish

        if relative['current'] < self.relative_threshold and relative['trend'] < 0 and regime == "bearish":
            self.enter_short(symbol, relative)

    def enter_short(self, symbol, relative):
        """Enter short position."""
        price = self.Securities[symbol].price

        # Position sizing (equal risk)
        risk_amount = self.Portfolio.total_portfolio_value * 0.02
        stop_distance = price * self.max_loss_pct
        shares = int(risk_amount / stop_distance)

        # Cap at 5% of portfolio
        max_shares = int(self.Portfolio.total_portfolio_value * 0.05 / price)
        shares = min(shares, max_shares)

        if shares <= 0:
            return

        self.MarketOrder(symbol, -shares, tag=f"REL_WEAK|{relative['current']:.2%}")

        self.positions[symbol] = {
            'entry_price': price,
            'entry_time': self.time,
            'entry_relative': relative['current'],
            'stop_price': price * (1 + self.max_loss_pct)
        }

        self.Log(f"SHORT: {symbol} @ {price:.2f} | Relative: {relative['current']:.2%}")

    def check_exit(self, symbol):
        """Check exit conditions."""
        if symbol not in self.positions:
            return

        pos = self.positions[symbol]
        price = self.Securities[symbol].price
        entry = pos['entry_price']
        relative = self.relative_series.get(symbol, {})
        regime = self.regime_state.get(symbol, "neutral")

        exit_reason = None

        # 1. Relative strength returns (outperforming)
        if relative.get('current', -1) > 0:
            exit_reason = "RELATIVE_STRENGTH"

        # 2. Regime change to bullish
        if regime == "bullish":
            exit_reason = "REGIME_CHANGE"

        # 3. Stop loss
        if price >= pos['stop_price']:
            exit_reason = "STOP_LOSS"

        # 4. Profit target (20% decline)
        profit_pct = (entry - price) / entry
        if profit_pct >= 0.20:
            exit_reason = "PROFIT_TARGET"

        if exit_reason:
            pnl = (entry - price) / entry
            self.Liquidate(symbol, tag=exit_reason)
            self.Log(f"EXIT: {symbol} | {exit_reason} | P&L: {pnl:.2%}")
            self.positions.pop(symbol, None)

    def OnData(self, data):
        """Process data."""
        pass
