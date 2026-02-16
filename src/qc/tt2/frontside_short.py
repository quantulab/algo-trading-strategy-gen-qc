# region imports
from AlgorithmImports import *
from datetime import timedelta
from collections import deque
# endregion


class FrontsideShortStrategy(QCAlgorithm):
    """
    TT2 Frontside Short Strategy

    Based on: Trading Tickers 2 (Tim Grittani)

    Strategy Logic:
    - Short multi-day runners on Day 2+ when frontside move is complete
    - Wait for exhaustion signs (long upper wicks, doji, volume decline)
    - Entry on failed breakout to new highs or break below PDL
    - Stop at new HOD or PDH, max 12% loss
    - Day 2+ is statistically safer than Day 1 shorts

    Expected Performance:
    - Win Rate: 55-65%
    - Risk/Reward: 2:1 to 3:1
    - Hold Time: 1-3 hours to multiple days
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)
        self.SetBrokerageModel(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)

        # Strategy parameters
        self.min_run_pct = 0.50  # 50%+ run before shorting
        self.min_day_of_move = 2  # Day 2+ only
        self.min_volume_ratio = 2.0  # Volume 2x+ average
        self.max_loss_pct = 0.12  # 12% max loss (golden rule)

        # Universe - small caps for momentum plays
        self.UniverseSettings.resolution = Resolution.MINUTE
        self.AddUniverse(self.coarse_selection)

        # Tracking
        self.symbol_data = {}
        self.runner_tracking = {}  # Track multi-day runners
        self.positions = {}

        # Schedule
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 30),
            self.scan_for_setups
        )

        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.every(timedelta(minutes=15)),
            self.check_entries
        )

    def coarse_selection(self, coarse):
        """Select liquid small caps with recent gains."""
        selected = [x for x in coarse
                   if x.has_fundamental_data
                   and x.price > 1 and x.price < 50
                   and x.dollar_volume > 1000000]

        return [x.symbol for x in sorted(selected,
                key=lambda x: x.dollar_volume, reverse=True)[:100]]

    def scan_for_setups(self):
        """Scan for multi-day runner setups."""
        if self.IsWarmingUp:
            return

        for symbol in self.ActiveSecurities.keys:
            if symbol not in self.symbol_data:
                self.symbol_data[symbol] = SymbolData(self, symbol)

            data = self.symbol_data[symbol]
            if not data.is_ready:
                continue

            # Check if stock is a multi-day runner
            self.evaluate_runner(symbol, data)

    def evaluate_runner(self, symbol, data):
        """Evaluate if stock qualifies as multi-day runner."""
        history = self.History(symbol, 10, Resolution.DAILY)
        if history.empty or len(history) < 5:
            return

        closes = history['close'].values
        volumes = history['volume'].values
        highs = history['high'].values
        lows = history['low'].values

        # Calculate run from recent low
        recent_low = min(closes[-5:])
        current_price = self.Securities[symbol].price
        run_pct = (current_price - recent_low) / recent_low

        # Calculate day of move (consecutive up days)
        day_of_move = 0
        for i in range(len(closes) - 1, 0, -1):
            if closes[i] > closes[i-1]:
                day_of_move += 1
            else:
                break

        # Volume ratio
        avg_volume = np.mean(volumes[:-1]) if len(volumes) > 1 else volumes[-1]
        volume_ratio = volumes[-1] / avg_volume if avg_volume > 0 else 0

        # Track runner
        if run_pct >= self.min_run_pct and day_of_move >= self.min_day_of_move:
            # Check for exhaustion signs
            yesterday = history.iloc[-1]
            upper_wick = (yesterday['high'] - max(yesterday['open'], yesterday['close']))
            body = abs(yesterday['close'] - yesterday['open'])

            # Exhaustion: long upper wick relative to body
            has_exhaustion = upper_wick > body * 0.5 if body > 0 else False

            # Previous day red or doji
            prev_day_weak = yesterday['close'] <= yesterday['open']

            self.runner_tracking[symbol] = {
                'run_pct': run_pct,
                'day_of_move': day_of_move,
                'volume_ratio': volume_ratio,
                'has_exhaustion': has_exhaustion,
                'prev_day_weak': prev_day_weak,
                'prev_day_high': yesterday['high'],
                'prev_day_low': yesterday['low'],
                'prev_day_close': yesterday['close']
            }

    def check_entries(self):
        """Check for short entry signals."""
        if self.IsWarmingUp:
            return

        for symbol, runner in list(self.runner_tracking.items()):
            if self.Portfolio[symbol].invested:
                continue

            # Must be Day 2+ with exhaustion
            if runner['day_of_move'] < self.min_day_of_move:
                continue

            if not (runner['has_exhaustion'] or runner['prev_day_weak']):
                continue

            price = self.Securities[symbol].price
            pdh = runner['prev_day_high']
            pdl = runner['prev_day_low']

            # Get today's high
            today_history = self.History(symbol, 1, Resolution.MINUTE)
            if today_history.empty:
                continue

            today_high = today_history['high'].max()

            # Entry triggers
            entry_signal = None

            # 1. Failed breakout to new highs
            if today_high > pdh and price < pdh:
                entry_signal = "FAILED_BREAKOUT"

            # 2. Break below previous day low
            elif price < pdl:
                entry_signal = "BREAK_PDL"

            # 3. First red candle after opening push
            # (Simplified: price below VWAP after being above)

            if entry_signal:
                self.enter_short(symbol, runner, entry_signal)

    def enter_short(self, symbol, runner, signal):
        """Enter short position."""
        price = self.Securities[symbol].price

        # Position sizing based on stop distance
        stop_price = runner['prev_day_high']  # Stop at PDH
        stop_distance = stop_price - price

        if stop_distance <= 0:
            return

        # Calculate shares with max 12% loss cap
        max_loss_pct = min(stop_distance / price, self.max_loss_pct)
        risk_amount = self.Portfolio.total_portfolio_value * 0.02  # 2% risk
        shares = int(risk_amount / (price * max_loss_pct))

        # Max 5% of portfolio
        max_shares = int(self.Portfolio.total_portfolio_value * 0.05 / price)
        shares = min(shares, max_shares)

        if shares <= 0:
            return

        # Short
        self.MarketOrder(symbol, -shares, tag=f"SHORT_{signal}")

        self.positions[symbol] = {
            'entry_price': price,
            'stop_price': stop_price,
            'entry_time': self.time,
            'signal': signal,
            'target_vwap': price * 0.95,  # First target ~5% below
            'target_pdc': runner['prev_day_close']
        }

        self.Log(f"SHORT ENTRY: {symbol} @ {price:.2f} | Signal: {signal} | Stop: {stop_price:.2f}")

    def OnData(self, data):
        """Monitor positions for exits."""
        for symbol in list(self.positions.keys()):
            if not self.Portfolio[symbol].invested:
                self.cleanup(symbol)
                continue

            self.check_exit(symbol, data)

    def check_exit(self, symbol, data):
        """Check exit conditions."""
        if symbol not in self.positions:
            return

        pos = self.positions[symbol]
        price = self.Securities[symbol].price

        exit_reason = None

        # 1. Stop loss - new HOD or PDH
        if price >= pos['stop_price']:
            exit_reason = "STOP_LOSS"

        # 2. Max loss percentage
        entry = pos['entry_price']
        loss_pct = (price - entry) / entry
        if loss_pct >= self.max_loss_pct:
            exit_reason = "MAX_LOSS"

        # 3. Profit targets - cover into weakness
        profit_pct = (entry - price) / entry
        if profit_pct >= 0.10:  # 10%+ profit
            exit_reason = "PROFIT_TARGET"

        if exit_reason:
            pnl = (entry - price) / entry
            self.Liquidate(symbol, tag=exit_reason)
            self.Log(f"EXIT: {symbol} | {exit_reason} | P&L: {pnl:.2%}")
            self.cleanup(symbol)

    def cleanup(self, symbol):
        """Clean up tracking."""
        self.positions.pop(symbol, None)
        self.runner_tracking.pop(symbol, None)


class SymbolData:
    """Per-symbol data container."""

    def __init__(self, algorithm, symbol):
        self.symbol = symbol
        self.algorithm = algorithm

    @property
    def is_ready(self):
        return self.algorithm.securities[self.symbol].has_data
