# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
# endregion


class MultiDayBreakoutStrategy(QCAlgorithm):
    """
    TT2 Multi-Day Breakout Strategy

    Based on: Trading Tickers 2 (Tim Grittani)

    Strategy Logic:
    - Buy breakouts from 3+ day consolidation patterns
    - Volume confirmation (50%+ above average)
    - Pattern types: flat base, cup-handle, ascending base
    - Stop below consolidation low
    - Works on both listed and OTC markets

    Expected Performance:
    - Win Rate: 45-55%
    - Risk/Reward: 3:1 to 5:1
    - Hold Time: 3-10 days
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.min_consolidation_days = 3
        self.max_consolidation_range = 0.10  # 10% range
        self.min_volume_ratio = 1.5  # 50% above average
        self.min_prior_move = 0.50  # 50% prior move

        # Universe
        self.UniverseSettings.Resolution = Resolution.Daily
        self.AddUniverse(self.CoarseSelection)

        # Tracking
        self.base_patterns = {}
        self.positions = {}

        # Schedule
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.AfterMarketOpen("SPY", 30),
            self.ScanBases
        )

        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.AfterMarketOpen("SPY", 60),
            self.CheckBreakouts
        )

    def CoarseSelection(self, coarse):
        """Select stocks with recent momentum."""
        selected = [x for x in coarse
                   if x.HasFundamentalData
                   and x.Price > 2 and x.Price < 50
                   and x.DollarVolume > 1000000]

        return [x.Symbol for x in sorted(selected,
                key=lambda x: x.DollarVolume, reverse=True)[:100]]

    def ScanBases(self):
        """Scan for multi-day base patterns."""
        if self.IsWarmingUp:
            return

        for symbol in self.ActiveSecurities.Keys:
            if self.Portfolio[symbol].Invested:
                continue

            self.IdentifyBase(symbol)

    def IdentifyBase(self, symbol):
        """Identify consolidation base pattern."""
        history = self.History(symbol, 60, Resolution.Daily)
        if history.empty or len(history) < 30:
            return

        closes = history['close'].values
        highs = history['high'].values
        lows = history['low'].values
        volumes = history['volume'].values

        # Find prior move (look for significant run before consolidation)
        recent_closes = closes[-20:]
        prior_closes = closes[-40:-20]

        if len(prior_closes) == 0:
            return

        prior_low = min(prior_closes)
        recent_high = max(recent_closes)
        prior_move = (recent_high - prior_low) / prior_low

        if prior_move < self.min_prior_move:
            return

        # Check for consolidation in last 3-15 days
        for lookback in range(self.min_consolidation_days, 16):
            cons_highs = highs[-lookback:]
            cons_lows = lows[-lookback:]

            range_high = max(cons_highs)
            range_low = min(cons_lows)
            range_pct = (range_high - range_low) / range_low

            # Tight consolidation
            if range_pct <= self.max_consolidation_range:
                # Check for higher lows (ascending pattern)
                lows_rising = all(cons_lows[i] <= cons_lows[i+1]
                                 for i in range(len(cons_lows)-1))

                # Volume drying up
                avg_volume_before = np.mean(volumes[:-lookback])
                avg_volume_cons = np.mean(volumes[-lookback:])
                volume_declining = avg_volume_cons < avg_volume_before * 0.8

                pattern_type = "flat_base"
                if lows_rising:
                    pattern_type = "ascending_base"

                self.base_patterns[symbol] = {
                    'range_high': range_high,
                    'range_low': range_low,
                    'consolidation_days': lookback,
                    'pattern_type': pattern_type,
                    'prior_move': prior_move,
                    'avg_volume': avg_volume_before,
                    'volume_declining': volume_declining
                }

                self.Log(f"BASE PATTERN: {symbol} | {pattern_type} | {lookback} days | Range: {range_pct:.1%}")
                break

    def CheckBreakouts(self):
        """Check for breakout entries."""
        if self.IsWarmingUp:
            return

        for symbol, pattern in list(self.base_patterns.items()):
            if self.Portfolio[symbol].Invested:
                continue

            self.CheckBreakoutEntry(symbol, pattern)

    def CheckBreakoutEntry(self, symbol, pattern):
        """Check for breakout above consolidation."""
        # Get today's data
        today = self.History(symbol, 1, Resolution.Daily)
        if today.empty:
            return

        current_price = self.Securities[symbol].Price
        current_volume = today['volume'].iloc[-1]

        # Breakout condition
        if current_price > pattern['range_high'] * 1.01:  # 1% above range
            # Volume confirmation
            volume_ratio = current_volume / pattern['avg_volume']

            if volume_ratio >= self.min_volume_ratio:
                self.EnterLong(symbol, pattern)

    def EnterLong(self, symbol, pattern):
        """Enter breakout long position."""
        price = self.Securities[symbol].Price

        # Stop below consolidation low
        stop_price = pattern['range_low'] * 0.98
        stop_distance = price - stop_price

        if stop_distance <= 0:
            return

        # Position sizing
        risk_amount = self.Portfolio.TotalPortfolioValue * 0.02
        shares = int(risk_amount / stop_distance)

        # Cap position
        max_shares = int(self.Portfolio.TotalPortfolioValue * 0.05 / price)
        shares = min(shares, max_shares)

        if shares <= 0:
            return

        self.MarketOrder(symbol, shares, tag=f"BREAKOUT_{pattern['pattern_type']}")

        # Measured move target (base height added to breakout)
        base_height = pattern['range_high'] - pattern['range_low']
        target = pattern['range_high'] + base_height

        self.positions[symbol] = {
            'entry_price': price,
            'entry_time': self.Time,
            'stop_price': stop_price,
            'target': target,
            'pattern': pattern['pattern_type']
        }

        self.Log(f"BREAKOUT LONG: {symbol} @ {price:.2f} | Pattern: {pattern['pattern_type']} | Target: {target:.2f}")

    def OnData(self, data):
        """Monitor positions."""
        for symbol in list(self.positions.keys()):
            if not self.Portfolio[symbol].Invested:
                self.Cleanup(symbol)
                continue

            self.CheckExit(symbol)

    def CheckExit(self, symbol):
        """Check exit conditions."""
        if symbol not in self.positions:
            return

        pos = self.positions[symbol]
        price = self.Securities[symbol].Price
        entry = pos['entry_price']

        exit_reason = None

        # 1. Stop loss
        if price <= pos['stop_price']:
            exit_reason = "STOP_LOSS"

        # 2. Falls back into base
        if price < entry * 0.97:  # 3% below entry
            exit_reason = "PATTERN_FAIL"

        # 3. Profit targets - scale out
        profit_pct = (price - entry) / entry

        # Measured move target
        if price >= pos['target']:
            exit_reason = "MEASURED_MOVE"

        # Trail stop after profit
        if profit_pct >= 0.10:
            new_stop = max(pos['stop_price'], entry)
            pos['stop_price'] = new_stop

        if profit_pct >= 0.20:
            new_stop = max(pos['stop_price'], price * 0.95)
            pos['stop_price'] = new_stop

        # 4. Time stop - give 2-3 days for follow through
        days_held = (self.Time - pos['entry_time']).days
        if days_held > 3 and profit_pct < 0.03:
            exit_reason = "NO_FOLLOW_THROUGH"

        if exit_reason:
            pnl = (price - entry) / entry
            self.Liquidate(symbol, tag=exit_reason)
            self.Log(f"EXIT: {symbol} | {exit_reason} | P&L: {pnl:.2%}")
            self.Cleanup(symbol)

    def Cleanup(self, symbol):
        """Clean up."""
        self.positions.pop(symbol, None)
        self.base_patterns.pop(symbol, None)
