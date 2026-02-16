# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
# endregion


class ReversalLongStrategy(QCAlgorithm):
    """
    TT2 Reversal Long Strategy

    Based on: Trading Tickers 2 (Tim Grittani)

    Strategy Logic:
    - Buy stocks that ran 300%+ and just had their first red day
    - Enter on break of initial morning high on Day 2 of pullback
    - Dip buyers step in, shorts cover, creating bounce opportunity
    - Stop below red day low or key support

    Expected Performance:
    - Win Rate: 50-55%
    - Risk/Reward: 2:1 to 5:1
    - Hold Time: 1-3 hours to 1-2 days
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.min_run_pct = 3.0  # 300%+ run
        self.run_lookback = 20  # Days to measure run

        # Universe
        self.UniverseSettings.resolution = Resolution.DAILY
        self.AddUniverse(self.coarse_selection)

        # Tracking
        self.reversal_candidates = {}
        self.positions = {}

        # Schedule
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.before_market_close("SPY", 60),
            self.scan_for_reversals
        )

        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 30),
            self.check_morning_entries
        )

    def coarse_selection(self, coarse):
        """Select liquid stocks."""
        selected = [x for x in coarse
                   if x.has_fundamental_data
                   and x.price > 2 and x.price < 100
                   and x.dollar_volume > 2000000]

        return [x.symbol for x in sorted(selected,
                key=lambda x: x.dollar_volume, reverse=True)[:150]]

    def scan_for_reversals(self):
        """Scan for 300%+ runners with first red day."""
        if self.IsWarmingUp:
            return

        self.reversal_candidates.clear()

        for symbol in self.ActiveSecurities.keys:
            if self.Portfolio[symbol].invested:
                continue

            self.evaluate_reversal_setup(symbol)

    def evaluate_reversal_setup(self, symbol):
        """Check if stock qualifies for reversal play."""
        history = self.History(symbol, self.run_lookback + 5, Resolution.DAILY)
        if history.empty or len(history) < self.run_lookback:
            return

        closes = history['close'].values
        highs = history['high'].values
        lows = history['low'].values
        opens = history['open'].values

        # Find the low point in lookback period
        run_low = min(closes[:-5])  # Exclude recent days
        run_low_idx = np.argmin(closes[:-5])

        # Current/recent high
        recent_high = max(highs[-10:])
        run_pct = (recent_high - run_low) / run_low

        # Check for 300%+ run
        if run_pct < self.min_run_pct:
            return

        # Check for first red day (today)
        today = history.iloc[-1]
        yesterday = history.iloc[-2]

        # Must be red day
        if today['close'] >= today['open']:
            return

        # Should be first red day after run
        # Check last 5 days were green
        recent_reds = sum(1 for i in range(-6, -1)
                        if history.iloc[i]['close'] < history.iloc[i]['open'])

        if recent_reds > 1:  # Not first red day
            return

        # Check if held key support (above VWAP or major MA)
        support_level = min(lows[-5:])

        self.reversal_candidates[symbol] = {
            'run_pct': run_pct,
            'recent_high': recent_high,
            'red_day_low': today['low'],
            'red_day_close': today['close'],
            'support_level': support_level
        }

        self.Log(f"REVERSAL CANDIDATE: {symbol} | Run: {run_pct:.0%} | First red day")

    def check_morning_entries(self):
        """Check for morning high breakout entries."""
        if self.IsWarmingUp:
            return

        for symbol, setup in list(self.reversal_candidates.items()):
            if self.Portfolio[symbol].invested:
                continue

            self.check_entry(symbol, setup)

    def check_entry(self, symbol, setup):
        """Check for entry on morning high break."""
        # Get today's morning high (first 30-60 min)
        history = self.History(symbol, 60, Resolution.MINUTE)
        if history.empty:
            return

        morning_high = history['high'].max()
        price = self.Securities[symbol].price

        # Entry: break above morning high
        if price > morning_high * 1.002:  # Small buffer
            # Additional confirmation: price above red day close
            if price > setup['red_day_close']:
                self.enter_long(symbol, setup, morning_high)

    def enter_long(self, symbol, setup, morning_high):
        """Enter reversal long."""
        price = self.Securities[symbol].price

        # Stop below red day low
        stop_price = setup['red_day_low'] * 0.98  # 2% below
        stop_distance = price - stop_price

        if stop_distance <= 0:
            return

        # Position sizing
        risk_amount = self.Portfolio.total_portfolio_value * 0.02
        shares = int(risk_amount / stop_distance)

        # Cap position
        max_shares = int(self.Portfolio.total_portfolio_value * 0.05 / price)
        shares = min(shares, max_shares)

        if shares <= 0:
            return

        self.MarketOrder(symbol, shares, tag="REVERSAL_LONG")

        self.positions[symbol] = {
            'entry_price': price,
            'entry_time': self.time,
            'stop_price': stop_price,
            'target': setup['recent_high'],
            'run_pct': setup['run_pct']
        }

        self.Log(f"REVERSAL LONG: {symbol} @ {price:.2f} | Run: {setup['run_pct']:.0%}")

    def OnData(self, data):
        """Monitor positions."""
        for symbol in list(self.positions.keys()):
            if not self.Portfolio[symbol].invested:
                self.cleanup(symbol)
                continue

            self.check_exit(symbol)

    def check_exit(self, symbol):
        """Check exit conditions."""
        if symbol not in self.positions:
            return

        pos = self.positions[symbol]
        price = self.Securities[symbol].price
        entry = pos['entry_price']

        exit_reason = None

        # 1. Stop loss
        if price <= pos['stop_price']:
            exit_reason = "STOP_LOSS"

        # 2. Profit target - retest of highs
        if price >= pos['target'] * 0.95:
            exit_reason = "TARGET_REACHED"

        # 3. Trail with 20 EMA (simplified - use recent lows)
        profit_pct = (price - entry) / entry
        if profit_pct >= 0.10:
            # Raise stop to breakeven
            pos['stop_price'] = max(pos['stop_price'], entry)

        if profit_pct >= 0.20:
            # Trail tighter
            pos['stop_price'] = max(pos['stop_price'], price * 0.95)

        # 4. Time stop - if no progress in 2 days
        days_held = (self.time - pos['entry_time']).days
        if days_held >= 2 and profit_pct < 0.05:
            exit_reason = "TIME_STOP"

        if exit_reason:
            pnl = (price - entry) / entry
            self.Liquidate(symbol, tag=exit_reason)
            self.Log(f"EXIT: {symbol} | {exit_reason} | P&L: {pnl:.2%}")
            self.cleanup(symbol)

    def cleanup(self, symbol):
        """Clean up."""
        self.positions.pop(symbol, None)
        self.reversal_candidates.pop(symbol, None)
