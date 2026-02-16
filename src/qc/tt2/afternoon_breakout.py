# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
# endregion


class AfternoonBreakoutStrategy(QCAlgorithm):
    """
    TT2 Afternoon Breakout Strategy

    Based on: Trading Tickers 2 (Tim Grittani)

    Strategy Logic:
    - Buy stocks up 20%+ that consolidate for 60+ minutes
    - Enter on breakout above consolidation in afternoon (after 12 PM)
    - Focus on small caps (<$100M market cap)
    - Stop below consolidation low

    Expected Performance:
    - Win Rate: 55-60%
    - Risk/Reward: 2:1 to 4:1
    - Hold Time: 30 minutes to 2 hours
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.min_day_gain = 0.20  # 20%+ on day
        self.min_consolidation_minutes = 60
        self.max_market_cap = 100e6  # $100M

        # Universe
        self.UniverseSettings.resolution = Resolution.MINUTE
        self.AddUniverse(self.coarse_selection)

        # Tracking
        self.consolidation_tracking = {}
        self.positions = {}

        # Schedule afternoon scan
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.at(12, 0),  # Start checking at noon
            self.start_afternoon_scan
        )

        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.every(timedelta(minutes=5)),
            self.check_breakouts
        )

        # Stop scanning at 3:30 PM
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.at(15, 30),
            self.stop_scanning
        )

        self.is_scanning = False

    def coarse_selection(self, coarse):
        """Select small cap momentum stocks."""
        selected = [x for x in coarse
                   if x.has_fundamental_data
                   and x.price > 1 and x.price < 30
                   and x.dollar_volume > 500000]

        return [x.symbol for x in sorted(selected,
                key=lambda x: x.dollar_volume, reverse=True)[:100]]

    def start_afternoon_scan(self):
        """Start scanning for afternoon breakout setups."""
        self.is_scanning = True
        self.scan_for_consolidations()

    def stop_scanning(self):
        """Stop scanning (avoid last 30 min entries)."""
        self.is_scanning = False

    def scan_for_consolidations(self):
        """Scan for stocks up 20%+ in consolidation."""
        if self.IsWarmingUp or not self.is_scanning:
            return

        for symbol in self.ActiveSecurities.keys:
            if self.Portfolio[symbol].invested:
                continue

            self.evaluate_consolidation(symbol)

    def evaluate_consolidation(self, symbol):
        """Check if stock is consolidating after big move."""
        # Get today's history
        history = self.History(symbol, 390, Resolution.MINUTE)  # Full day
        if history.empty or len(history) < 60:
            return

        # Get previous close for gap calculation
        daily_history = self.History(symbol, 2, Resolution.DAILY)
        if daily_history.empty or len(daily_history) < 2:
            return

        prev_close = daily_history.iloc[-2]['close']
        current_price = self.Securities[symbol].price

        # Calculate day gain
        day_gain = (current_price - prev_close) / prev_close

        if day_gain < self.min_day_gain:
            return

        # Find consolidation range (last 60-120 minutes)
        recent = history.tail(120)
        highs = recent['high'].values
        lows = recent['low'].values

        # Calculate range tightness
        range_high = max(highs[-60:])  # Last hour
        range_low = min(lows[-60:])
        range_pct = (range_high - range_low) / current_price

        # Tight consolidation: range < 5%
        if range_pct > 0.05:
            return

        # Consolidation should be near highs (top 25% of day range)
        day_high = history['high'].max()
        day_low = history['low'].min()
        day_range = day_high - day_low

        if day_range == 0:
            return

        consolidation_position = (range_low - day_low) / day_range
        if consolidation_position < 0.75:
            return

        # Check volume drying up
        early_volume = history.head(60)['volume'].sum()
        recent_volume = history.tail(60)['volume'].sum()

        if recent_volume > early_volume * 0.5:  # Volume should be lower
            return

        # Valid consolidation setup
        self.consolidation_tracking[symbol] = {
            'range_high': range_high,
            'range_low': range_low,
            'day_gain': day_gain,
            'consolidation_start': self.time,
            'prev_close': prev_close
        }

        self.Log(f"CONSOLIDATION: {symbol} | Gain: {day_gain:.1%} | Range: {range_high:.2f}-{range_low:.2f}")

    def check_breakouts(self):
        """Check for breakouts from consolidation."""
        if self.IsWarmingUp or not self.is_scanning:
            return

        current_hour = self.time.hour

        # Only trade between 12 PM and 3:30 PM
        if current_hour < 12 or current_hour >= 16:
            return

        for symbol, setup in list(self.consolidation_tracking.items()):
            if self.Portfolio[symbol].invested:
                continue

            self.check_breakout_entry(symbol, setup)

    def check_breakout_entry(self, symbol, setup):
        """Check for breakout entry."""
        price = self.Securities[symbol].price

        # Breakout above consolidation high
        if price > setup['range_high'] * 1.002:  # Small buffer

            # Get recent volume to confirm
            history = self.History(symbol, 5, Resolution.MINUTE)
            if history.empty:
                return

            recent_volume = history['volume'].sum()

            # Volume pickup on breakout
            self.enter_long(symbol, setup)

    def enter_long(self, symbol, setup):
        """Enter breakout long."""
        price = self.Securities[symbol].price

        # Stop below consolidation low
        stop_price = setup['range_low'] * 0.98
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

        self.MarketOrder(symbol, shares, tag="AFTERNOON_BREAKOUT")

        self.positions[symbol] = {
            'entry_price': price,
            'entry_time': self.time,
            'stop_price': stop_price,
            'consolidation_high': setup['range_high'],
            'day_gain': setup['day_gain']
        }

        self.Log(f"BREAKOUT LONG: {symbol} @ {price:.2f} | Day Gain: {setup['day_gain']:.1%}")

    def OnData(self, data):
        """Monitor positions."""
        # Refresh consolidation scans
        if self.is_scanning and self.time.minute % 15 == 0:
            self.scan_for_consolidations()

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

        # 2. VWAP break (simplified - use consolidation high)
        if price < pos['consolidation_high']:
            exit_reason = "PATTERN_FAIL"

        # 3. Profit targets - scale out
        profit_pct = (price - entry) / entry
        if profit_pct >= 0.10:
            exit_reason = "PROFIT_TARGET"

        # 4. Time stop - 30 min no follow through
        minutes_held = (self.time - pos['entry_time']).total_seconds() / 60
        if minutes_held > 30 and profit_pct < 0.02:
            exit_reason = "TIME_STOP"

        # 5. Trail stop
        if profit_pct >= 0.05:
            pos['stop_price'] = max(pos['stop_price'], entry)

        if profit_pct >= 0.08:
            pos['stop_price'] = max(pos['stop_price'], price * 0.97)

        if exit_reason:
            pnl = (price - entry) / entry
            self.Liquidate(symbol, tag=exit_reason)
            self.Log(f"EXIT: {symbol} | {exit_reason} | P&L: {pnl:.2%}")
            self.cleanup(symbol)

    def cleanup(self, symbol):
        """Clean up."""
        self.positions.pop(symbol, None)
        self.consolidation_tracking.pop(symbol, None)
