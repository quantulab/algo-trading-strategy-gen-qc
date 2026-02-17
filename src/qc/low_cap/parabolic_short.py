# Low Cap Parabolic Short Strategy
# Shorting stocks that have gone parabolic (100%+) and show exhaustion
#
# Prerequisites:
# - Stock has run 100%+ in recent days
# - Day 2+ of the parabolic move
# - Showing relative weakness vs sector/benchmark
# - Borrow available
#
# Entry: Break below prior day low, failed breakout, or VWAP break
# Exit: Stop at HOD/PDH, 12% max loss, target 50% retracement

from AlgorithmImports import *
from collections import deque
import numpy as np


class LowCapParabolicShortStrategy(QCAlgorithm):
    """
    Low Cap Parabolic Short Strategy

    Short stocks that have gone parabolic (100%+ gains) and show
    exhaustion signals. Uses relative weakness methodology and
    regime detection to time entries on Day 2+ of the move.
    """

    def Initialize(self):
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2024, 1, 1)
        self.SetCash(100000)

        # Add benchmark for relative strength
        self.benchmark = self.AddEquity("QQQ", Resolution.Minute).Symbol

        # Universe settings
        self.UniverseSettings.Resolution = Resolution.Minute
        self.AddUniverse(self.CoarseSelectionFunction)

        # Strategy parameters
        self.min_recent_gain_pct = 1.00    # 100% gain minimum
        self.min_day_of_move = 2           # Day 2+ only
        self.lookback_days = 5             # Days to measure gain
        self.max_loss_pct = 0.12           # 12% hard stop

        # Relative weakness parameters
        self.relative_lookback = 10        # Days for relative comparison

        # Position management
        self.max_positions = 4
        self.position_risk_pct = 0.02      # 2% risk per trade

        # Track securities
        self.Symbol_data = {}
        self.active_positions = {}

        # Trading window (avoid first 30 minutes)
        self.entry_start_time = time(10, 0)
        self.close_all_time = time(15, 45)

        # Warm-up
        self.SetWarmUp(timedelta(days=30))

    def CoarseSelectionFunction(self, coarse):
        """Select low-cap stocks with recent large gains"""
        if self.IsWarmingUp:
            return []

        # Filter for low-cap stocks
        filtered = [x for x in coarse
                   if x.HasFundamentalData
                   and x.Price > 1
                   and x.Price < 30
                   and x.DollarVolume > 3000000
                   and x.DollarVolume < 100000000]

        # Sort by dollar volume
        sorted_by_volume = sorted(filtered,
                                  key=lambda x: x.DollarVolume,
                                  reverse=True)

        return [x.Symbol for x in sorted_by_volume[:75]]

    def OnSecuritiesChanged(self, changes):
        """Handle universe changes"""
        for security in changes.RemovedSecurities:
            symbol = security.Symbol
            if symbol in self.Symbol_data:
                del self.Symbol_data[symbol]

        for security in changes.AddedSecurities:
            symbol = security.Symbol
            if symbol not in self.Symbol_data and symbol != self.benchmark:
                self.Symbol_data[symbol] = ParabolicSymbolData(self, symbol, self.benchmark)

    def OnData(self, data):
        """Process market data"""
        if self.IsWarmingUp:
            return

        current_time = self.Time.time()

        # Close positions before EOD
        if current_time >= self.close_all_time:
            self.CloseAllPositions("EOD close")
            return

        # Scan for setups after first 30 minutes
        if current_time >= self.entry_start_time:
            self.ScanForParabolicSetups(data)

        # Manage existing positions
        self.ManagePositions(data)

    def ScanForParabolicSetups(self, data):
        """Scan for parabolic shorts showing exhaustion"""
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

            # Check for valid parabolic short setup
            if self.IsValidParabolicSetup(symbol, symbol_data, current_price, data):
                self.EnterShortPosition(symbol, symbol_data, current_price)

    def IsValidParabolicSetup(self, symbol, symbol_data, current_price, data):
        """Check if stock meets parabolic short criteria"""

        # 1. Check for 100%+ recent gain
        recent_gain = symbol_data.GetRecentGain()
        if recent_gain < self.min_recent_gain_pct:
            return False

        # 2. Check day of move (Day 2+)
        day_of_move = symbol_data.GetDayOfMove()
        if day_of_move < self.min_day_of_move:
            return False

        # 3. Check for relative weakness vs benchmark
        if not symbol_data.HasRelativeWeakness():
            return False

        # 4. Check for exhaustion signals
        if not symbol_data.ShowsExhaustion():
            return False

        # 5. Check for regime turning bearish (5 MA below 21 MA)
        if not symbol_data.IsBearishRegime():
            return False

        # 6. Check for entry trigger
        entry_trigger = symbol_data.GetEntryTrigger(current_price)
        if entry_trigger is None:
            return False

        # 7. Check if shortable
        if not self.Securities[symbol].Shortable:
            return False

        # 8. Avoid squeeze conditions
        if symbol_data.HasSqueezeRisk():
            return False

        self.Debug(f"{symbol}: Parabolic setup - Gain: {recent_gain:.0%}, "
                   f"Day: {day_of_move}, Trigger: {entry_trigger}")

        return True

    def EnterShortPosition(self, symbol, symbol_data, current_price):
        """Enter short position with defined risk"""
        # Stop at prior day high or new HOD
        stop_price = max(symbol_data.previous_day_high, symbol_data.current_day_high)
        stop_distance = stop_price - current_price

        if stop_distance <= 0:
            return

        # Calculate position size based on risk
        portfolio_value = self.Portfolio.TotalPortfolioValue
        risk_amount = portfolio_value * self.position_risk_pct
        shares = int(risk_amount / stop_distance)

        if shares < 10:
            return

        # Enter short position
        self.MarketOrder(symbol, -shares)

        # Calculate targets
        move_size = symbol_data.GetMoveSize()
        target_1 = current_price - (move_size * 0.50)  # 50% retracement

        # Track position
        self.active_positions[symbol] = {
            'entry_price': current_price,
            'stop_price': stop_price,
            'target_1': target_1,
            'shares': shares,
            'initial_shares': shares,
            'entry_time': self.Time,
            'highest_since_entry': current_price
        }

        self.Debug(f"SHORT {symbol}: {shares} shares @ ${current_price:.2f}, "
                   f"Stop: ${stop_price:.2f}, Target: ${target_1:.2f}")

    def ManagePositions(self, data):
        """Manage open positions"""
        positions_to_close = []

        for symbol, position in self.active_positions.items():
            if not data.ContainsKey(symbol):
                continue

            current_price = data[symbol].Price
            entry_price = position['entry_price']
            stop_price = position['stop_price']

            # Track highest since entry (for new HOD stop)
            if current_price > position['highest_since_entry']:
                position['highest_since_entry'] = current_price
                position['stop_price'] = current_price  # Trail stop to new HOD

            # Check stop loss (new HOD)
            if current_price >= position['stop_price']:
                positions_to_close.append((symbol, "Stop loss - new HOD"))
                continue

            # Check max loss (12%)
            loss_pct = (current_price - entry_price) / entry_price
            if loss_pct >= self.max_loss_pct:
                positions_to_close.append((symbol, "Max loss 12%"))
                continue

            # Check profit target 1 (50% retracement)
            if current_price <= position['target_1'] and position['shares'] == position['initial_shares']:
                # Take partial profit
                shares_to_cover = int(position['initial_shares'] * 0.5)
                if shares_to_cover > 0:
                    self.MarketOrder(symbol, shares_to_cover)
                    position['shares'] -= shares_to_cover
                    # Trail stop to breakeven
                    position['stop_price'] = entry_price
                    self.Debug(f"Partial cover {symbol} at 50% retracement")

            # Trail stop below prior candle highs for remainder
            if position['shares'] < position['initial_shares']:
                if symbol in self.Symbol_data:
                    symbol_data = self.Symbol_data[symbol]
                    new_stop = symbol_data.GetTrailingStop()
                    if new_stop and new_stop < position['stop_price']:
                        position['stop_price'] = new_stop

        # Close flagged positions
        for symbol, reason in positions_to_close:
            self.ClosePosition(symbol, reason)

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


class ParabolicSymbolData:
    """Track data for parabolic short candidates"""

    def __init__(self, algorithm, symbol, benchmark):
        self.algorithm = algorithm
        self.Symbol = symbol
        self.benchmark = benchmark

        # Daily data
        self.daily_closes = deque(maxlen=30)
        self.daily_highs = deque(maxlen=30)
        self.daily_lows = deque(maxlen=30)
        self.daily_opens = deque(maxlen=30)
        self.daily_volumes = deque(maxlen=30)

        # Benchmark data for relative strength
        self.benchmark_closes = deque(maxlen=30)

        # Current day tracking
        self.previous_day_high = 0
        self.previous_day_low = 0
        self.previous_day_close = 0
        self.current_day_high = 0
        self.current_day_low = float('inf')

        # Intraday bars for trailing stop
        self.recent_highs = deque(maxlen=5)

        # Moving averages for regime
        self.sma_5 = algorithm.SMA(symbol, 5, Resolution.Daily)
        self.sma_21 = algorithm.SMA(symbol, 21, Resolution.Daily)

        # VWAP
        self.vwap = algorithm.VWAP(symbol, 1)

        # Daily consolidator
        self.daily_consolidator = TradeBarConsolidator(timedelta(days=1))
        self.daily_consolidator.DataConsolidated += self.OnDailyBar
        algorithm.SubscriptionManager.AddConsolidator(symbol, self.daily_consolidator)

        # Benchmark consolidator
        self.benchmark_consolidator = TradeBarConsolidator(timedelta(days=1))
        self.benchmark_consolidator.DataConsolidated += self.OnBenchmarkDailyBar
        algorithm.SubscriptionManager.AddConsolidator(benchmark, self.benchmark_consolidator)

        # Minute consolidator for intraday tracking
        self.minute_consolidator = TradeBarConsolidator(timedelta(minutes=5))
        self.minute_consolidator.DataConsolidated += self.OnIntradayBar
        algorithm.SubscriptionManager.AddConsolidator(symbol, self.minute_consolidator)

    @property
    def IsReady(self):
        return len(self.daily_closes) >= 10 and self.sma_5.IsReady

    def OnDailyBar(self, sender, bar):
        """Process daily bars"""
        self.daily_closes.append(bar.Close)
        self.daily_highs.append(bar.High)
        self.daily_lows.append(bar.Low)
        self.daily_opens.append(bar.Open)
        self.daily_volumes.append(bar.Volume)

        self.previous_day_high = bar.High
        self.previous_day_low = bar.Low
        self.previous_day_close = bar.Close

        # Reset current day tracking
        self.current_day_high = 0
        self.current_day_low = float('inf')
        self.recent_highs.clear()

    def OnBenchmarkDailyBar(self, sender, bar):
        """Track benchmark for relative strength"""
        self.benchmark_closes.append(bar.Close)

    def OnIntradayBar(self, sender, bar):
        """Track intraday data"""
        if bar.High > self.current_day_high:
            self.current_day_high = bar.High
        if bar.Low < self.current_day_low:
            self.current_day_low = bar.Low

        self.recent_highs.append(bar.High)

    def GetRecentGain(self):
        """Calculate gain over recent days from lowest point"""
        if len(self.daily_closes) < 5:
            return 0

        closes = list(self.daily_closes)
        recent_low = min(closes[-5:])
        if recent_low <= 0:
            return 0

        current = closes[-1]
        return (current - recent_low) / recent_low

    def GetDayOfMove(self):
        """Determine day of the parabolic move"""
        if len(self.daily_closes) < 10:
            return 0

        closes = list(self.daily_closes)

        # Find start of move (look for significant acceleration)
        day = 1
        for i in range(len(closes) - 2, -1, -1):
            if closes[i] <= closes[i+1]:
                day += 1
            else:
                break

        return day

    def GetMoveSize(self):
        """Calculate size of the recent move"""
        if len(self.daily_closes) < 5:
            return 0

        closes = list(self.daily_closes)
        recent_low = min(closes[-5:])
        current = closes[-1]

        return current - recent_low

    def HasRelativeWeakness(self):
        """Check for relative weakness vs benchmark"""
        if len(self.daily_closes) < 10 or len(self.benchmark_closes) < 10:
            return False

        stock_closes = list(self.daily_closes)[-10:]
        bench_closes = list(self.benchmark_closes)[-10:]

        # Calculate relative series (stock / benchmark - 1)
        stock_return = (stock_closes[-1] / stock_closes[0]) - 1
        bench_return = (bench_closes[-1] / bench_closes[0]) - 1

        # Check if stock outperformed but now lagging
        stock_recent = (stock_closes[-1] / stock_closes[-3]) - 1
        bench_recent = (bench_closes[-1] / bench_closes[-3]) - 1

        # Relative weakness: was outperforming, now underperforming
        return stock_recent < bench_recent

    def ShowsExhaustion(self):
        """Check for exhaustion signals"""
        if len(self.daily_highs) < 3:
            return False

        highs = list(self.daily_highs)
        opens = list(self.daily_opens)
        closes = list(self.daily_closes)
        volumes = list(self.daily_volumes)

        # Check for doji (small body with wicks)
        body = abs(closes[-1] - opens[-1])
        range_ = highs[-1] - list(self.daily_lows)[-1]
        doji = body < range_ * 0.3 if range_ > 0 else False

        # Check for upper wick (selling pressure)
        upper_wick = highs[-1] - max(closes[-1], opens[-1])
        has_upper_wick = upper_wick > body * 0.5 if body > 0 else upper_wick > 0

        # Check for volume decline
        volume_declining = len(volumes) >= 3 and volumes[-1] < volumes[-2]

        return doji or has_upper_wick or volume_declining

    def IsBearishRegime(self):
        """Check if regime is turning bearish"""
        if not self.sma_5.IsReady or not self.sma_21.IsReady:
            return False

        # 5 MA below 21 MA indicates bearish regime
        return self.sma_5.Current.Value < self.sma_21.Current.Value

    def GetEntryTrigger(self, current_price):
        """Determine entry trigger"""
        # Trigger 1: Break below prior day's low
        if current_price < self.previous_day_low:
            return "PDL break"

        # Trigger 2: Below VWAP after morning bounce
        if self.vwap.IsReady:
            vwap = self.vwap.Current.Value
            if current_price < vwap * 0.99:  # 1% below VWAP
                return "VWAP break"

        # Trigger 3: Failed breakout (was above PDH, now below)
        if self.current_day_high > self.previous_day_high and current_price < self.previous_day_high:
            return "Failed breakout"

        return None

    def HasSqueezeRisk(self):
        """Check for short squeeze warning indicators"""
        # In production, would check:
        # - Short interest > 30%
        # - Cost to borrow > 50%
        # - Tiny float with high demand
        # For now, use volume as proxy

        if len(self.daily_volumes) < 5:
            return False

        volumes = list(self.daily_volumes)
        avg_volume = np.mean(volumes[-5:])

        # Extreme volume could indicate squeeze
        return volumes[-1] > avg_volume * 5

    def GetTrailingStop(self):
        """Get trailing stop based on prior candle highs"""
        if len(self.recent_highs) < 2:
            return None

        # Trail above the prior candle high
        return max(list(self.recent_highs)[-2:]) * 1.005  # Small buffer
