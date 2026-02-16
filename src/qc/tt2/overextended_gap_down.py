# TT2 Overextended Gap Down Strategy
# Shorting into gap downs with previous close as risk
#
# Prerequisites:
# - Gap down from previous close
# - Stock was overextended (50%+ run in recent days)
# - Previous day showed weakness
#
# Entry: Short on opening drive lower, VWAP rejection, or opening range break
# Exit: Stop at previous close, 12% max loss, target gap fill

from AlgorithmImports import *
from collections import deque


class TT2OverextendedGapDownStrategy(QCAlgorithm):
    """
    TT2 Overextended Gap Down Strategy

    Shorts stocks that gap down after being overextended. Uses the
    previous day's close as defined stop level for clean risk management.
    Best on Day 2+ of a multi-day runner showing exhaustion.
    """

    def Initialize(self):
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2024, 1, 1)
        self.SetCash(100000)

        # Universe settings
        self.UniverseSettings.Resolution = Resolution.Minute
        self.AddUniverse(self.CoarseSelectionFunction)

        # Strategy parameters
        self.min_recent_gain_pct = 0.50  # 50% run in recent days
        self.min_gap_down_pct = 0.05    # 5% gap down minimum
        self.max_gap_down_pct = 0.20    # 20% max (too large may bounce)
        self.max_loss_pct = 0.12        # 12% hard stop
        self.lookback_days = 5          # Days to measure recent run

        # Position management
        self.max_positions = 5
        self.position_risk_pct = 0.02   # 2% risk per trade

        # Track securities
        self.Symbol_data = {}
        self.active_positions = {}

        # Trading window
        self.entry_start_time = time(9, 30)
        self.entry_end_time = time(10, 0)   # First 30 minutes
        self.close_all_time = time(15, 45)  # Close before EOD

        # Warm-up
        self.SetWarmUp(timedelta(days=10))

    def CoarseSelectionFunction(self, coarse):
        """Select liquid stocks with recent significant gains"""
        if self.IsWarmingUp:
            return []

        # Filter for liquid small/mid caps
        filtered = [x for x in coarse
                   if x.HasFundamentalData
                   and x.Price > 2
                   and x.Price < 50
                   and x.DollarVolume > 5000000]

        # Sort by dollar volume
        sorted_by_volume = sorted(filtered,
                                  key=lambda x: x.DollarVolume,
                                  reverse=True)

        return [x.Symbol for x in sorted_by_volume[:100]]

    def OnSecuritiesChanged(self, changes):
        """Handle universe changes"""
        for security in changes.RemovedSecurities:
            symbol = security.Symbol
            if symbol in self.Symbol_data:
                del self.Symbol_data[symbol]

        for security in changes.AddedSecurities:
            symbol = security.Symbol
            if symbol not in self.Symbol_data:
                self.Symbol_data[symbol] = SymbolData(self, symbol)

    def OnData(self, data):
        """Process market data"""
        if self.IsWarmingUp:
            return

        current_time = self.Time.time()

        # Close positions before EOD
        if current_time >= self.close_all_time:
            self.CloseAllPositions("EOD close")
            return

        # Check for gap down setups at market open
        if current_time >= self.entry_start_time and current_time <= self.entry_end_time:
            self.ScanForGapDownSetups(data)

        # Manage existing positions
        self.ManagePositions(data)

    def ScanForGapDownSetups(self, data):
        """Scan for overextended stocks gapping down"""
        if len(self.active_positions) >= self.max_positions:
            return

        for symbol, symbol_data in self.Symbol_data.items():
            if not symbol_data.IsReady:
                continue

            if symbol in self.active_positions:
                continue

            if not data.ContainsKey(symbol):
                continue

            current_price = data[symbol].Price

            # Check for gap down setup
            if self.IsValidGapDownSetup(symbol, symbol_data, current_price):
                self.EnterShortPosition(symbol, symbol_data, current_price)

    def IsValidGapDownSetup(self, symbol, symbol_data, current_price):
        """Check if stock meets overextended gap down criteria"""
        if not symbol_data.IsReady:
            return False

        prev_close = symbol_data.previous_close
        if prev_close <= 0:
            return False

        # Calculate gap percentage
        gap_pct = (current_price - prev_close) / prev_close

        # Must be a gap DOWN (negative)
        if gap_pct >= 0:
            return False

        gap_down_pct = abs(gap_pct)

        # Gap must be in valid range
        if gap_down_pct < self.min_gap_down_pct:
            return False
        if gap_down_pct > self.max_gap_down_pct:
            return False

        # Check if stock was overextended (ran 50%+ recently)
        recent_gain = symbol_data.GetRecentGain()
        if recent_gain < self.min_recent_gain_pct:
            return False

        # Check for exhaustion signals (previous day weakness)
        if not symbol_data.ShowsExhaustion():
            return False

        # Verify first candle is red (continuing weakness)
        if not symbol_data.IsFirstCandleRed():
            return False

        self.Debug(f"{symbol}: Gap down setup - Gap: {gap_down_pct:.1%}, "
                   f"Recent gain: {recent_gain:.1%}")

        return True

    def EnterShortPosition(self, symbol, symbol_data, current_price):
        """Enter short position with defined risk"""
        prev_close = symbol_data.previous_close

        # Stop at previous close
        stop_price = prev_close
        stop_distance = stop_price - current_price

        # Calculate position size based on risk
        portfolio_value = self.Portfolio.TotalPortfolioValue
        risk_amount = portfolio_value * self.position_risk_pct

        if stop_distance <= 0:
            return

        shares = int(risk_amount / stop_distance)
        if shares < 10:
            return

        # Check if shares available to short
        if not self.Securities[symbol].Shortable:
            return

        # Enter short position
        self.MarketOrder(symbol, -shares)

        # Track position
        self.active_positions[symbol] = {
            'entry_price': current_price,
            'stop_price': stop_price,
            'prev_day_low': symbol_data.previous_low,
            'shares': shares,
            'entry_time': self.Time,
            'vwap_at_entry': symbol_data.vwap.Current.Value if symbol_data.vwap.IsReady else current_price
        }

        self.Debug(f"SHORT {symbol}: {shares} shares @ ${current_price:.2f}, "
                   f"Stop: ${stop_price:.2f}")

    def ManagePositions(self, data):
        """Manage open positions"""
        positions_to_close = []

        for symbol, position in self.active_positions.items():
            if not data.ContainsKey(symbol):
                continue

            current_price = data[symbol].Price
            entry_price = position['entry_price']
            stop_price = position['stop_price']

            # Check stop loss (price above previous close)
            if current_price >= stop_price:
                positions_to_close.append((symbol, "Stop loss hit"))
                continue

            # Check max loss (12%)
            loss_pct = (current_price - entry_price) / entry_price
            if loss_pct >= self.max_loss_pct:
                positions_to_close.append((symbol, "Max loss hit"))
                continue

            # Check VWAP reclaim (exit if it gets back above VWAP and holds)
            if symbol in self.Symbol_data:
                symbol_data = self.Symbol_data[symbol]
                if symbol_data.vwap.IsReady:
                    vwap = symbol_data.vwap.Current.Value
                    if current_price > vwap * 1.01:  # 1% above VWAP
                        positions_to_close.append((symbol, "VWAP reclaimed"))
                        continue

            # Check profit target (gap fill - previous day low)
            prev_day_low = position['prev_day_low']
            if current_price <= prev_day_low:
                # Take partial profit at gap fill
                self.TakePartialProfit(symbol, position, 0.5)

        # Close flagged positions
        for symbol, reason in positions_to_close:
            self.ClosePosition(symbol, reason)

    def TakePartialProfit(self, symbol, position, fraction):
        """Take partial profit on winning position"""
        shares_to_cover = int(position['shares'] * fraction)
        if shares_to_cover > 0:
            self.MarketOrder(symbol, shares_to_cover)  # Buy to cover
            position['shares'] -= shares_to_cover
            self.Debug(f"Partial cover {symbol}: {shares_to_cover} shares at gap fill")

    def ClosePosition(self, symbol, reason):
        """Close a position"""
        if symbol in self.active_positions:
            self.Liquidate(symbol)
            entry = self.active_positions[symbol]['entry_price']
            del self.active_positions[symbol]
            self.Debug(f"Closed {symbol}: {reason}")

    def CloseAllPositions(self, reason):
        """Close all positions"""
        for symbol in list(self.active_positions.keys()):
            self.ClosePosition(symbol, reason)


class SymbolData:
    """Track data for individual symbols"""

    def __init__(self, algorithm, symbol):
        self.algorithm = algorithm
        self.Symbol = symbol

        # Daily data for gap detection
        self.previous_close = 0
        self.previous_high = 0
        self.previous_low = 0
        self.previous_open = 0

        # Historical closes for recent gain calculation
        self.daily_closes = deque(maxlen=10)

        # First candle tracking
        self.first_candle_open = None
        self.first_candle_close = None

        # VWAP indicator
        self.vwap = algorithm.VWAP(symbol, 1)

        # Register daily consolidator
        self.daily_consolidator = TradeBarConsolidator(timedelta(days=1))
        self.daily_consolidator.DataConsolidated += self.OnDailyBar
        algorithm.SubscriptionManager.AddConsolidator(symbol, self.daily_consolidator)

        # Register minute consolidator for first candle
        self.minute_consolidator = TradeBarConsolidator(timedelta(minutes=5))
        self.minute_consolidator.DataConsolidated += self.OnFirstBar
        algorithm.SubscriptionManager.AddConsolidator(symbol, self.minute_consolidator)

        self.first_bar_received = False

    @property
    def IsReady(self):
        return self.previous_close > 0 and len(self.daily_closes) >= 5

    def OnDailyBar(self, sender, bar):
        """Process daily bars"""
        self.previous_close = bar.Close
        self.previous_high = bar.High
        self.previous_low = bar.Low
        self.previous_open = bar.Open
        self.daily_closes.append(bar.Close)

        # Reset first candle tracking for new day
        self.first_bar_received = False
        self.first_candle_open = None
        self.first_candle_close = None

    def OnFirstBar(self, sender, bar):
        """Track first 5-minute candle of the day"""
        if not self.first_bar_received:
            self.first_candle_open = bar.Open
            self.first_candle_close = bar.Close
            self.first_bar_received = True

    def GetRecentGain(self):
        """Calculate gain over recent days"""
        if len(self.daily_closes) < 5:
            return 0

        closes = list(self.daily_closes)
        recent_low = min(closes[-5:])
        if recent_low <= 0:
            return 0

        return (self.previous_close - recent_low) / recent_low

    def ShowsExhaustion(self):
        """Check if previous day showed exhaustion"""
        if self.previous_close <= 0 or self.previous_open <= 0:
            return False

        # Closed below open (red day)
        closed_red = self.previous_close < self.previous_open

        # Upper wick > 50% of body (doji-like)
        body = abs(self.previous_close - self.previous_open)
        upper_wick = self.previous_high - max(self.previous_close, self.previous_open)
        has_upper_wick = upper_wick > body * 0.5 if body > 0 else upper_wick > 0

        return closed_red or has_upper_wick

    def IsFirstCandleRed(self):
        """Check if first candle is red (continuing weakness)"""
        if self.first_candle_open is None or self.first_candle_close is None:
            return False
        return self.first_candle_close < self.first_candle_open
