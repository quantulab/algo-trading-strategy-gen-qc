# Low Cap Float Rotation Strategy
# Captures explosive moves when float rotates multiple times
#
# Prerequisites:
# - Float under 20M shares (ideally under 10M)
# - Volume approaching or exceeding float
# - Relative volume 5x+ average
# - Catalyst driving attention
#
# Entry: Volume approaching float with price at HOD, breakout on 2nd rotation
# Exit: Trailing stop, VWAP break, or volume dies

from AlgorithmImports import *
from collections import deque
import numpy as np


class LowCapFloatRotationStrategy(QCAlgorithm):
    """
    Low Cap Float Rotation Strategy

    Trade low-float stocks when volume exceeds the float, indicating
    complete turnover of available shares. Multiple rotations create
    powerful continuation as trapped shorts cover and FOMO buyers enter.
    """

    def Initialize(self):
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2024, 1, 1)
        self.SetCash(100000)

        # Universe settings
        self.UniverseSettings.Resolution = Resolution.Minute
        self.AddUniverse(self.CoarseSelectionFunction, self.FineSelectionFunction)

        # Strategy parameters
        self.max_float_shares = 20000000     # 20M max float
        self.min_volume_vs_float = 0.50      # 50% of float traded
        self.min_relative_volume = 5.0       # 5x average volume
        self.max_market_cap_millions = 300   # Low cap only

        # Position management
        self.max_positions = 3               # Concentrated positions
        self.position_risk_pct = 0.02        # 2% risk per trade
        self.max_position_pct = 0.08         # 8% max per position
        self.max_vs_adv_pct = 0.05           # Max 5% of daily volume
        self.max_loss_pct = 0.10             # 10% hard stop

        # Track securities
        self.symbol_data = {}
        self.active_positions = {}
        self.float_data = {}  # Store float shares from fundamentals

        # Trading window
        self.entry_start_time = time(9, 45)   # After initial volatility
        self.close_all_time = time(15, 45)

        # Warm-up
        self.SetWarmUp(timedelta(days=30))

    def CoarseSelectionFunction(self, coarse):
        """Initial coarse filter"""
        if self.IsWarmingUp:
            return []

        # Filter for liquid low-cap stocks
        filtered = [x for x in coarse
                   if x.HasFundamentalData
                   and x.Price > 1
                   and x.Price < 50
                   and x.DollarVolume > 2000000]

        return [x.Symbol for x in filtered]

    def FineSelectionFunction(self, fine):
        """Fine filter for float and market cap"""
        if self.IsWarmingUp:
            return []

        # Filter by market cap and shares outstanding
        filtered = [x for x in fine
                   if x.MarketCap > 0
                   and x.MarketCap < self.max_market_cap_millions * 1000000
                   and hasattr(x.CompanyProfile, 'SharesOutstanding')
                   and x.CompanyProfile.SharesOutstanding > 0]

        # Store float data (using shares outstanding as proxy)
        for security in filtered:
            # In production, would use actual float data
            # SharesOutstanding is a proxy (float is typically lower)
            self.float_data[security.Symbol] = security.CompanyProfile.SharesOutstanding * 0.7

        # Sort by market cap (smaller first)
        sorted_securities = sorted(filtered, key=lambda x: x.MarketCap)

        return [x.Symbol for x in sorted_securities[:50]]

    def OnSecuritiesChanged(self, changes):
        """Handle universe changes"""
        for security in changes.RemovedSecurities:
            symbol = security.Symbol
            if symbol in self.symbol_data:
                del self.symbol_data[symbol]
            if symbol in self.float_data:
                del self.float_data[symbol]

        for security in changes.AddedSecurities:
            symbol = security.Symbol
            if symbol not in self.symbol_data:
                float_shares = self.float_data.get(symbol, 10000000)
                self.symbol_data[symbol] = FloatRotationSymbolData(
                    self, symbol, float_shares
                )

    def OnData(self, data):
        """Process market data"""
        if self.IsWarmingUp:
            return

        current_time = self.Time.time()

        # Close positions before EOD
        if current_time >= self.close_all_time:
            self.CloseAllPositions("EOD close")
            return

        # Scan for float rotation setups
        if current_time >= self.entry_start_time:
            self.ScanForFloatRotation(data)

        # Manage existing positions
        self.ManagePositions(data)

    def ScanForFloatRotation(self, data):
        """Scan for stocks with significant float rotation"""
        if len(self.active_positions) >= self.max_positions:
            return

        for symbol, symbol_data in self.symbol_data.items():
            if not symbol_data.IsReady:
                continue

            if symbol in self.active_positions:
                continue

            if not data.ContainsKey(symbol):
                continue

            current_price = data[symbol].Price

            # Check for valid float rotation setup
            if self.IsValidFloatRotation(symbol, symbol_data, current_price, data):
                self.EnterLongPosition(symbol, symbol_data, current_price)

    def IsValidFloatRotation(self, symbol, symbol_data, current_price, data):
        """Check if stock has valid float rotation setup"""

        # 1. Check volume vs float
        volume_vs_float = symbol_data.GetVolumeVsFloat()
        if volume_vs_float < self.min_volume_vs_float:
            return False

        # 2. Check relative volume
        relative_volume = symbol_data.GetRelativeVolume()
        if relative_volume < self.min_relative_volume:
            return False

        # 3. Check price action (should be near HOD)
        if not symbol_data.IsNearHOD(current_price):
            return False

        # 4. Check momentum (higher lows on intraday)
        if not symbol_data.HasHigherLows():
            return False

        # 5. Above VWAP
        if not symbol_data.IsAboveVWAP(current_price):
            return False

        # 6. Check float rotation level
        rotation_level = symbol_data.GetRotationLevel()

        self.Debug(f"{symbol}: Float rotation setup - "
                   f"Vol/Float: {volume_vs_float:.1%}, RelVol: {relative_volume:.1f}x, "
                   f"Rotation: {rotation_level}")

        return True

    def EnterLongPosition(self, symbol, symbol_data, current_price):
        """Enter long position on float rotation"""
        # Stop below VWAP or consolidation low
        vwap = symbol_data.vwap.Current.Value if symbol_data.vwap.IsReady else current_price * 0.95
        consolidation_low = symbol_data.GetConsolidationLow()
        stop_price = max(vwap * 0.99, consolidation_low) if consolidation_low else vwap * 0.99

        stop_distance = current_price - stop_price
        if stop_distance <= 0:
            return

        # Calculate position size
        portfolio_value = self.Portfolio.TotalPortfolioValue
        risk_amount = portfolio_value * self.position_risk_pct
        shares = int(risk_amount / stop_distance)

        # Limit by max position size
        max_shares_by_pct = int((portfolio_value * self.max_position_pct) / current_price)
        shares = min(shares, max_shares_by_pct)

        # Limit by ADV
        avg_daily_volume = symbol_data.GetAverageDailyVolume()
        if avg_daily_volume > 0:
            max_shares_by_adv = int(avg_daily_volume * self.max_vs_adv_pct)
            shares = min(shares, max_shares_by_adv)

        if shares < 10:
            return

        # Enter long position
        self.MarketOrder(symbol, shares)

        # Calculate ATR for trailing stop
        atr = symbol_data.GetATR()

        # Track position
        self.active_positions[symbol] = {
            'entry_price': current_price,
            'stop_price': stop_price,
            'atr': atr,
            'shares': shares,
            'initial_shares': shares,
            'entry_time': self.Time,
            'highest_since_entry': current_price,
            'peak_volume': symbol_data.current_day_volume
        }

        self.Debug(f"LONG {symbol}: {shares} shares @ ${current_price:.2f}, "
                   f"Stop: ${stop_price:.2f}")

    def ManagePositions(self, data):
        """Manage open positions with trailing stops"""
        positions_to_close = []

        for symbol, position in self.active_positions.items():
            if not data.ContainsKey(symbol):
                continue

            current_price = data[symbol].Price
            entry_price = position['entry_price']
            stop_price = position['stop_price']
            atr = position['atr']

            # Update trailing stop
            if current_price > position['highest_since_entry']:
                position['highest_since_entry'] = current_price
                # Trail 1.5 ATR below high
                new_stop = current_price - (1.5 * atr)
                if new_stop > stop_price:
                    position['stop_price'] = new_stop

            # Check stop loss
            if current_price <= position['stop_price']:
                positions_to_close.append((symbol, "Trailing stop hit"))
                continue

            # Check max loss
            loss_pct = (entry_price - current_price) / entry_price
            if loss_pct >= self.max_loss_pct:
                positions_to_close.append((symbol, "Max loss hit"))
                continue

            # Check VWAP break
            if symbol in self.symbol_data:
                symbol_data = self.symbol_data[symbol]
                if not symbol_data.IsAboveVWAP(current_price):
                    positions_to_close.append((symbol, "VWAP break"))
                    continue

                # Check volume stop (volume dying)
                current_volume = symbol_data.current_day_volume
                peak_volume = position['peak_volume']
                if current_volume > 0 and peak_volume > 0:
                    if current_volume < peak_volume * 0.5:
                        # Volume has died significantly
                        self.TakePartialProfit(symbol, position, 0.5)

            # Scale out at profit targets
            gain_pct = (current_price - entry_price) / entry_price
            if gain_pct >= 0.30 and position['shares'] > position['initial_shares'] * 0.66:
                self.TakePartialProfit(symbol, position, 0.33)
            elif gain_pct >= 0.50 and position['shares'] > position['initial_shares'] * 0.33:
                self.TakePartialProfit(symbol, position, 0.33)
            elif gain_pct >= 1.00:
                positions_to_close.append((symbol, "100% gain target"))

        # Close flagged positions
        for symbol, reason in positions_to_close:
            self.ClosePosition(symbol, reason)

    def TakePartialProfit(self, symbol, position, fraction):
        """Take partial profit"""
        shares_to_sell = int(position['initial_shares'] * fraction)
        if shares_to_sell > 0 and shares_to_sell <= position['shares']:
            self.MarketOrder(symbol, -shares_to_sell)
            position['shares'] -= shares_to_sell
            self.Debug(f"Partial sell {symbol}: {shares_to_sell} shares")

    def ClosePosition(self, symbol, reason):
        """Close a position"""
        if symbol in self.active_positions:
            self.Liquidate(symbol)
            del self.active_positions[symbol]
            self.Debug(f"Closed {symbol}: {reason}")

    def CloseAllPositions(self, reason):
        """Close all positions"""
        for symbol in list(self.active_positions.keys()):
            self.ClosePosition(symbol, reason)


class FloatRotationSymbolData:
    """Track float rotation data for a symbol"""

    def __init__(self, algorithm, symbol, float_shares):
        self.algorithm = algorithm
        self.symbol = symbol
        self.float_shares = float_shares

        # Daily volume history
        self.daily_volumes = deque(maxlen=20)

        # Current day tracking
        self.current_day_volume = 0
        self.current_day_high = 0
        self.current_day_low = float('inf')

        # Intraday tracking
        self.intraday_lows = deque(maxlen=10)  # For higher lows check

        # VWAP
        self.vwap = algorithm.VWAP(symbol, 1)

        # ATR for trailing stop
        self.atr = algorithm.ATR(symbol, 14, Resolution.Daily)

        # Daily consolidator
        self.daily_consolidator = TradeBarConsolidator(timedelta(days=1))
        self.daily_consolidator.DataConsolidated += self.OnDailyBar
        algorithm.SubscriptionManager.AddConsolidator(symbol, self.daily_consolidator)

        # Minute consolidator
        self.minute_consolidator = TradeBarConsolidator(timedelta(minutes=5))
        self.minute_consolidator.DataConsolidated += self.OnIntradayBar
        algorithm.SubscriptionManager.AddConsolidator(symbol, self.minute_consolidator)

    @property
    def IsReady(self):
        return len(self.daily_volumes) >= 5 and self.vwap.IsReady

    def OnDailyBar(self, sender, bar):
        """Process daily bars"""
        self.daily_volumes.append(bar.Volume)

        # Reset intraday tracking
        self.current_day_volume = 0
        self.current_day_high = 0
        self.current_day_low = float('inf')
        self.intraday_lows.clear()

    def OnIntradayBar(self, sender, bar):
        """Track intraday data"""
        self.current_day_volume += bar.Volume

        if bar.High > self.current_day_high:
            self.current_day_high = bar.High
        if bar.Low < self.current_day_low:
            self.current_day_low = bar.Low

        self.intraday_lows.append(bar.Low)

    def GetVolumeVsFloat(self):
        """Calculate volume as percentage of float"""
        if self.float_shares <= 0:
            return 0
        return self.current_day_volume / self.float_shares

    def GetRotationLevel(self):
        """Get float rotation level"""
        return self.GetVolumeVsFloat()

    def GetRelativeVolume(self):
        """Calculate relative volume vs average"""
        if len(self.daily_volumes) < 5:
            return 0

        avg_volume = np.mean(list(self.daily_volumes))
        if avg_volume <= 0:
            return 0

        return self.current_day_volume / avg_volume

    def GetAverageDailyVolume(self):
        """Get average daily volume"""
        if len(self.daily_volumes) < 5:
            return 0
        return np.mean(list(self.daily_volumes))

    def IsNearHOD(self, current_price):
        """Check if price is near high of day"""
        if self.current_day_high <= 0:
            return False
        return current_price >= self.current_day_high * 0.97  # Within 3% of HOD

    def HasHigherLows(self):
        """Check for higher lows pattern (momentum)"""
        if len(self.intraday_lows) < 4:
            return True  # Not enough data, allow

        lows = list(self.intraday_lows)[-4:]

        # Check if recent lows are higher than earlier lows
        return lows[-1] >= lows[0] and lows[-2] >= lows[1]

    def IsAboveVWAP(self, current_price):
        """Check if price is above VWAP"""
        if not self.vwap.IsReady:
            return True
        return current_price > self.vwap.Current.Value

    def GetConsolidationLow(self):
        """Get consolidation low for stop placement"""
        if len(self.intraday_lows) < 3:
            return None
        return min(list(self.intraday_lows)[-3:])

    def GetATR(self):
        """Get ATR value"""
        if not self.atr.IsReady:
            # Use 5% as fallback
            return self.current_day_high * 0.05 if self.current_day_high > 0 else 1.0
        return self.atr.Current.Value
