# TT2 Daily Resistance Short Strategy
# Shorting at major daily chart resistance levels
#
# Prerequisites:
# - Clear resistance on daily chart (multiple touches)
# - Stock approaching or testing resistance
# - No strong catalyst to break through
#
# Entry: Short on daily rejection candle or intraday rejection at daily level
# Exit: Stop above resistance, target next support

from AlgorithmImports import *
from collections import deque
import numpy as np


class TT2DailyResistanceShortStrategy(QCAlgorithm):
    """
    TT2 Daily Resistance Short Strategy

    Swing trade strategy that identifies major resistance levels on daily
    charts and trades rejection at those levels. Hold time 1-5 days typically.
    Uses multi-timeframe analysis with daily for levels and intraday for entries.
    """

    def Initialize(self):
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2024, 1, 1)
        self.SetCash(100000)

        # Universe settings
        self.UniverseSettings.Resolution = Resolution.Hour
        self.AddUniverse(self.CoarseSelectionFunction)

        # Strategy parameters
        self.resistance_lookback = 60       # Days to look for resistance
        self.resistance_touch_min = 2       # Minimum touches at level
        self.resistance_tolerance = 0.02    # 2% tolerance for level
        self.approach_threshold = 0.05      # Within 5% of resistance
        self.max_loss_pct = 0.12            # 12% hard stop
        self.stop_buffer_pct = 0.03         # 3% above resistance for stop

        # Position management
        self.max_positions = 5
        self.position_risk_pct = 0.02       # 2% risk per trade
        self.max_hold_days = 5

        # Track securities
        self.symbol_data = {}
        self.active_positions = {}

        # Schedule daily analysis
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.AfterMarketOpen("SPY", 30),
            self.DailyAnalysis
        )

        # Schedule EOD review
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.BeforeMarketClose("SPY", 15),
            self.EndOfDayReview
        )

        # Warm-up
        self.SetWarmUp(timedelta(days=90))

    def CoarseSelectionFunction(self, coarse):
        """Select liquid stocks suitable for swing trades"""
        if self.IsWarmingUp:
            return []

        # Filter for liquid mid-cap stocks
        filtered = [x for x in coarse
                   if x.HasFundamentalData
                   and x.Price > 5
                   and x.Price < 200
                   and x.DollarVolume > 10000000]

        # Sort by dollar volume
        sorted_by_volume = sorted(filtered,
                                  key=lambda x: x.DollarVolume,
                                  reverse=True)

        return [x.Symbol for x in sorted_by_volume[:100]]

    def OnSecuritiesChanged(self, changes):
        """Handle universe changes"""
        for security in changes.RemovedSecurities:
            symbol = security.Symbol
            if symbol in self.symbol_data:
                del self.symbol_data[symbol]

        for security in changes.AddedSecurities:
            symbol = security.Symbol
            if symbol not in self.symbol_data:
                self.symbol_data[symbol] = ResistanceSymbolData(self, symbol)

    def DailyAnalysis(self):
        """Run daily analysis for resistance setups"""
        if self.IsWarmingUp:
            return

        for symbol, symbol_data in self.symbol_data.items():
            if not symbol_data.IsReady:
                continue

            # Update resistance levels
            symbol_data.UpdateResistanceLevels()

            # Check for setup approaching resistance
            if symbol not in self.active_positions:
                self.CheckResistanceSetup(symbol, symbol_data)

    def CheckResistanceSetup(self, symbol, symbol_data):
        """Check if stock is approaching significant resistance"""
        if len(self.active_positions) >= self.max_positions:
            return

        current_price = self.Securities[symbol].Price
        if current_price <= 0:
            return

        # Find nearest resistance above current price
        resistance_level = symbol_data.GetNearestResistance(current_price)
        if resistance_level is None:
            return

        # Check if approaching resistance (within 5%)
        distance_to_resistance = (resistance_level - current_price) / current_price
        if distance_to_resistance < 0 or distance_to_resistance > self.approach_threshold:
            return

        # Check for declining momentum as it approaches
        if not symbol_data.HasDecliningMomentum():
            return

        # Check for declining volume on approach
        if not symbol_data.HasDecliningVolume():
            return

        self.Debug(f"{symbol}: Approaching resistance at ${resistance_level:.2f}, "
                   f"Current: ${current_price:.2f}, Distance: {distance_to_resistance:.1%}")

        # Mark as watchlist candidate - wait for rejection
        symbol_data.resistance_target = resistance_level
        symbol_data.watching_for_rejection = True

    def OnData(self, data):
        """Process market data"""
        if self.IsWarmingUp:
            return

        # Check for rejection signals on watched stocks
        for symbol, symbol_data in self.symbol_data.items():
            if not symbol_data.watching_for_rejection:
                continue

            if symbol in self.active_positions:
                continue

            if not data.ContainsKey(symbol):
                continue

            self.CheckForRejection(symbol, symbol_data, data[symbol])

        # Manage existing positions
        self.ManagePositions(data)

    def CheckForRejection(self, symbol, symbol_data, bar):
        """Check for rejection at resistance level"""
        resistance = symbol_data.resistance_target
        if resistance is None:
            return

        current_price = bar.Price
        high = bar.High

        # Check if price tested resistance
        if high < resistance * 0.98:  # Didn't reach resistance
            return

        # Check for rejection patterns
        rejection_detected = False

        # Pattern 1: Upper wick at resistance with red close
        body = abs(bar.Close - bar.Open)
        upper_wick = high - max(bar.Close, bar.Open)
        if upper_wick > body and bar.Close < bar.Open:
            rejection_detected = True
            rejection_type = "Upper wick rejection"

        # Pattern 2: Failed breakout (broke above, closed below)
        if high > resistance and bar.Close < resistance * 0.99:
            rejection_detected = True
            rejection_type = "Failed breakout"

        # Pattern 3: Strong reversal from high
        if high >= resistance * 0.99 and current_price < high * 0.97:
            rejection_detected = True
            rejection_type = "Reversal from resistance"

        if rejection_detected:
            self.EnterShortPosition(symbol, symbol_data, current_price, rejection_type)

    def EnterShortPosition(self, symbol, symbol_data, current_price, rejection_type):
        """Enter short position on rejection"""
        resistance = symbol_data.resistance_target

        # Stop above resistance with buffer
        stop_price = resistance * (1 + self.stop_buffer_pct)
        stop_distance = stop_price - current_price

        if stop_distance <= 0:
            return

        # Calculate position size based on risk
        portfolio_value = self.Portfolio.TotalPortfolioValue
        risk_amount = portfolio_value * self.position_risk_pct
        shares = int(risk_amount / stop_distance)

        if shares < 10:
            return

        # Check if shortable
        if not self.Securities[symbol].Shortable:
            return

        # Calculate targets (next support levels)
        support_levels = symbol_data.GetSupportLevels(current_price)

        # Enter short position
        self.MarketOrder(symbol, -shares)

        # Track position
        self.active_positions[symbol] = {
            'entry_price': current_price,
            'stop_price': stop_price,
            'resistance': resistance,
            'targets': support_levels,
            'shares': shares,
            'initial_shares': shares,
            'entry_date': self.Time.date(),
            'rejection_type': rejection_type
        }

        symbol_data.watching_for_rejection = False

        self.Debug(f"SHORT {symbol}: {shares} shares @ ${current_price:.2f}, "
                   f"Stop: ${stop_price:.2f}, Rejection: {rejection_type}")

    def ManagePositions(self, data):
        """Manage open positions with scaling out"""
        positions_to_close = []

        for symbol, position in self.active_positions.items():
            if not data.ContainsKey(symbol):
                continue

            current_price = data[symbol].Price
            entry_price = position['entry_price']
            stop_price = position['stop_price']

            # Check stop loss
            if current_price >= stop_price:
                positions_to_close.append((symbol, "Stop loss hit"))
                continue

            # Check max loss
            loss_pct = (current_price - entry_price) / entry_price
            if loss_pct >= self.max_loss_pct:
                positions_to_close.append((symbol, "Max loss hit"))
                continue

            # Check max hold time
            days_held = (self.Time.date() - position['entry_date']).days
            if days_held >= self.max_hold_days:
                positions_to_close.append((symbol, "Max hold time"))
                continue

            # Check daily close above resistance (swing trade exit)
            if self.Time.hour == 15 and self.Time.minute >= 45:
                resistance = position['resistance']
                if current_price > resistance:
                    positions_to_close.append((symbol, "Daily close above resistance"))
                    continue

            # Scale out at targets
            targets = position['targets']
            if targets and current_price <= targets[0]:
                self.ScaleOut(symbol, position, targets[0])
                targets.pop(0)

        # Close flagged positions
        for symbol, reason in positions_to_close:
            self.ClosePosition(symbol, reason)

    def ScaleOut(self, symbol, position, target):
        """Scale out at profit targets"""
        shares_to_cover = int(position['initial_shares'] * 0.33)  # 33% at each target
        if shares_to_cover > 0 and shares_to_cover <= position['shares']:
            self.MarketOrder(symbol, shares_to_cover)  # Buy to cover
            position['shares'] -= shares_to_cover
            self.Debug(f"Scale out {symbol}: {shares_to_cover} shares at ${target:.2f}")

    def EndOfDayReview(self):
        """Review positions at end of day"""
        for symbol, position in list(self.active_positions.items()):
            current_price = self.Securities[symbol].Price

            # Check for bearish daily close (continuation signal)
            if symbol in self.symbol_data:
                symbol_data = self.symbol_data[symbol]
                if symbol_data.IsBearishDailyCandle():
                    # Trail stop tighter
                    position['stop_price'] = min(
                        position['stop_price'],
                        current_price * 1.05  # 5% trailing stop
                    )

    def ClosePosition(self, symbol, reason):
        """Close a position"""
        if symbol in self.active_positions:
            self.Liquidate(symbol)
            del self.active_positions[symbol]
            self.Debug(f"Closed {symbol}: {reason}")


class ResistanceSymbolData:
    """Track resistance levels and patterns for a symbol"""

    def __init__(self, algorithm, symbol):
        self.algorithm = algorithm
        self.symbol = symbol

        # Daily price history
        self.daily_highs = deque(maxlen=90)
        self.daily_lows = deque(maxlen=90)
        self.daily_closes = deque(maxlen=90)
        self.daily_volumes = deque(maxlen=30)

        # Current day data
        self.current_open = 0
        self.current_close = 0

        # Resistance tracking
        self.resistance_levels = []
        self.support_levels = []
        self.resistance_target = None
        self.watching_for_rejection = False

        # Moving averages for resistance
        self.sma_50 = algorithm.SMA(symbol, 50, Resolution.Daily)
        self.sma_200 = algorithm.SMA(symbol, 200, Resolution.Daily)

        # RSI for divergence detection
        self.rsi = algorithm.RSI(symbol, 14, Resolution.Daily)

        # Register daily consolidator
        self.daily_consolidator = TradeBarConsolidator(timedelta(days=1))
        self.daily_consolidator.DataConsolidated += self.OnDailyBar
        algorithm.SubscriptionManager.AddConsolidator(symbol, self.daily_consolidator)

    @property
    def IsReady(self):
        return len(self.daily_highs) >= 60 and self.sma_50.IsReady

    def OnDailyBar(self, sender, bar):
        """Process daily bars"""
        self.daily_highs.append(bar.High)
        self.daily_lows.append(bar.Low)
        self.daily_closes.append(bar.Close)
        self.daily_volumes.append(bar.Volume)
        self.current_open = bar.Open
        self.current_close = bar.Close

    def UpdateResistanceLevels(self):
        """Identify key resistance levels"""
        if len(self.daily_highs) < 60:
            return

        highs = list(self.daily_highs)
        closes = list(self.daily_closes)

        # Find horizontal resistance (swing highs with multiple touches)
        resistance_candidates = []

        for i in range(5, len(highs) - 5):
            # Check if this is a local high
            if highs[i] == max(highs[i-5:i+6]):
                resistance_candidates.append(highs[i])

        # Cluster similar levels
        self.resistance_levels = self.ClusterLevels(resistance_candidates)

        # Add moving averages as resistance if above price
        current_price = closes[-1] if closes else 0
        if self.sma_50.IsReady and self.sma_50.Current.Value > current_price:
            self.resistance_levels.append(self.sma_50.Current.Value)
        if self.sma_200.IsReady and self.sma_200.Current.Value > current_price:
            self.resistance_levels.append(self.sma_200.Current.Value)

        # Sort levels
        self.resistance_levels = sorted(set(self.resistance_levels))

        # Update support levels similarly
        self.UpdateSupportLevels()

    def UpdateSupportLevels(self):
        """Identify key support levels"""
        if len(self.daily_lows) < 60:
            return

        lows = list(self.daily_lows)
        closes = list(self.daily_closes)

        support_candidates = []

        for i in range(5, len(lows) - 5):
            if lows[i] == min(lows[i-5:i+6]):
                support_candidates.append(lows[i])

        self.support_levels = self.ClusterLevels(support_candidates)

        # Add MAs as support if below price
        current_price = closes[-1] if closes else 0
        if self.sma_50.IsReady and self.sma_50.Current.Value < current_price:
            self.support_levels.append(self.sma_50.Current.Value)
        if self.sma_200.IsReady and self.sma_200.Current.Value < current_price:
            self.support_levels.append(self.sma_200.Current.Value)

        self.support_levels = sorted(set(self.support_levels), reverse=True)

    def ClusterLevels(self, levels, tolerance=0.02):
        """Cluster similar price levels"""
        if not levels:
            return []

        levels = sorted(levels)
        clustered = []
        current_cluster = [levels[0]]

        for level in levels[1:]:
            if abs(level - np.mean(current_cluster)) / np.mean(current_cluster) < tolerance:
                current_cluster.append(level)
            else:
                # Save cluster average if multiple touches
                if len(current_cluster) >= 2:
                    clustered.append(np.mean(current_cluster))
                current_cluster = [level]

        if len(current_cluster) >= 2:
            clustered.append(np.mean(current_cluster))

        return clustered

    def GetNearestResistance(self, current_price):
        """Get nearest resistance level above current price"""
        for level in self.resistance_levels:
            if level > current_price:
                return level
        return None

    def GetSupportLevels(self, current_price):
        """Get support levels below current price"""
        return [level for level in self.support_levels if level < current_price][:3]

    def HasDecliningMomentum(self):
        """Check if momentum is declining as price approaches resistance"""
        if not self.rsi.IsReady:
            return True  # Default to true if no data

        # RSI declining while price rising (bearish divergence)
        return self.rsi.Current.Value < 70  # Not overbought

    def HasDecliningVolume(self):
        """Check for declining volume on approach to resistance"""
        if len(self.daily_volumes) < 10:
            return True

        volumes = list(self.daily_volumes)
        recent_avg = np.mean(volumes[-5:])
        prior_avg = np.mean(volumes[-10:-5])

        return recent_avg < prior_avg * 1.1  # Volume not increasing

    def IsBearishDailyCandle(self):
        """Check if daily candle is bearish"""
        return self.current_close < self.current_open
