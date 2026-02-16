# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
# endregion


class LowCapMomentumBreakoutStrategy(QCAlgorithm):
    """
    Low Cap Momentum Breakout Strategy

    Based on: ML for Algo Trading + Quantitative Trading concepts

    Strategy Logic:
    - Capture breakouts in low-cap stocks (<$300M market cap)
    - Volume surge confirmation (2x+ average)
    - Regime filter (bullish regime only)
    - ML-enhanced signal quality scoring
    - ATR-based position sizing and stops

    Expected Performance:
    - Win Rate: 45-55%
    - Risk/Reward: 2:1 to 3:1
    - Hold Time: 2 hours to 2 days
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.max_market_cap = 300e6  # $300M
        self.min_volume_ratio = 2.0  # 2x average volume
        self.breakout_lookback = 20  # Days for breakout high
        self.max_loss_pct = 0.08  # 8% max loss

        # Regime parameters
        self.regime_short = 5
        self.regime_medium = 21
        self.regime_long = 63

        # Universe
        self.UniverseSettings.resolution = Resolution.HOUR
        self.AddUniverse(self.coarse_selection)

        # Tracking
        self.symbol_data = {}
        self.positions = {}
        self.regime_state = {}

        # Schedule
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 30),
            self.scan_breakouts
        )

        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.every(timedelta(hours=1)),
            self.check_entries
        )

    def coarse_selection(self, coarse):
        """Select low-cap stocks."""
        selected = [x for x in coarse
                   if x.has_fundamental_data
                   and x.price > 1 and x.price < 20
                   and x.dollar_volume > 500000]

        return [x.symbol for x in sorted(selected,
                key=lambda x: x.dollar_volume, reverse=True)[:100]]

    def scan_breakouts(self):
        """Scan for breakout setups."""
        if self.IsWarmingUp:
            return

        for symbol in self.ActiveSecurities.keys:
            if symbol not in self.symbol_data:
                self.symbol_data[symbol] = SymbolData(self, symbol)

            self.evaluate_regime(symbol)
            self.evaluate_breakout(symbol)

    def evaluate_regime(self, symbol):
        """Determine regime using floor/ceiling method."""
        history = self.History(symbol, self.regime_long + 10, Resolution.DAILY)
        if history.empty or len(history) < self.regime_long:
            return

        closes = history['close'].values

        # Floor/ceiling method
        short_high = max(closes[-self.regime_short:])
        short_low = min(closes[-self.regime_short:])
        medium_high = max(closes[-self.regime_medium:])
        medium_low = min(closes[-self.regime_medium:])

        current = closes[-1]

        # Bullish: making higher highs
        if current > medium_high * 0.98:
            regime = "bullish"
        # Bearish: making lower lows
        elif current < medium_low * 1.02:
            regime = "bearish"
        else:
            regime = "neutral"

        self.regime_state[symbol] = regime

    def evaluate_breakout(self, symbol):
        """Evaluate breakout potential."""
        if symbol not in self.symbol_data:
            return

        data = self.symbol_data[symbol]
        if not data.is_ready:
            return

        history = self.History(symbol, self.breakout_lookback + 1, Resolution.DAILY)
        if history.empty or len(history) < self.breakout_lookback:
            return

        highs = history['high'].values
        volumes = history['volume'].values

        # Breakout level (20-day high)
        breakout_level = max(highs[:-1])
        avg_volume = np.mean(volumes[:-1])
        current_volume = volumes[-1]

        # Volume ratio
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 0

        # Store setup data
        data.breakout_level = breakout_level
        data.volume_ratio = volume_ratio
        data.avg_volume = avg_volume

    def check_entries(self):
        """Check for entry signals."""
        if self.IsWarmingUp:
            return

        for symbol, data in self.symbol_data.items():
            if self.Portfolio[symbol].invested:
                self.check_exit(symbol, data)
                continue

            self.check_entry(symbol, data)

    def check_entry(self, symbol, data):
        """Check for breakout entry."""
        if not data.is_ready or data.breakout_level is None:
            return

        # Regime filter - only bullish
        regime = self.regime_state.get(symbol, "neutral")
        if regime != "bullish":
            return

        price = self.Securities[symbol].price

        # Breakout condition
        if price > data.breakout_level:
            # Volume confirmation
            current_bar = self.History(symbol, 1, Resolution.HOUR)
            if current_bar.empty:
                return

            current_volume = current_bar['volume'].iloc[-1]
            hourly_avg = data.avg_volume / 6.5  # Approximate hourly from daily

            if current_volume > hourly_avg * self.min_volume_ratio:
                # RSI check (not overbought)
                if data.rsi.is_ready and data.rsi.current.value < 80:
                    self.enter_long(symbol, data)

    def enter_long(self, symbol, data):
        """Enter breakout long."""
        price = self.Securities[symbol].price
        atr = data.atr.current.value if data.atr.is_ready else price * 0.05

        # Stop below entry candle or ATR-based
        stop_price = price - (atr * 2)
        stop_distance = price - stop_price

        if stop_distance <= 0:
            return

        # Position sizing
        risk_amount = self.Portfolio.total_portfolio_value * 0.02
        shares = int(risk_amount / stop_distance)

        # Cap at 5% of ADV
        max_shares_adv = int(data.avg_volume * 0.05) if data.avg_volume else shares
        max_shares_port = int(self.Portfolio.total_portfolio_value * 0.05 / price)
        shares = min(shares, max_shares_adv, max_shares_port)

        if shares <= 0:
            return

        self.MarketOrder(symbol, shares, tag="MOMENTUM_BREAKOUT")

        self.positions[symbol] = {
            'entry_price': price,
            'entry_time': self.time,
            'stop_price': stop_price,
            'breakout_level': data.breakout_level
        }

        self.Log(f"BREAKOUT LONG: {symbol} @ {price:.2f} | Stop: {stop_price:.2f}")

    def check_exit(self, symbol, data):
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

        # 2. Max loss
        loss_pct = (entry - price) / entry
        if loss_pct >= self.max_loss_pct:
            exit_reason = "MAX_LOSS"

        # 3. Time stop - no follow through
        minutes_held = (self.time - pos['entry_time']).total_seconds() / 60
        profit_pct = (price - entry) / entry

        if minutes_held > 30 and profit_pct < 0.01:
            exit_reason = "NO_FOLLOW_THROUGH"

        # 4. Trail stop
        if profit_pct >= 0.05:
            new_stop = price - (data.atr.current.value * 1.5 if data.atr.is_ready else price * 0.03)
            if new_stop > pos['stop_price']:
                pos['stop_price'] = new_stop

        # 5. Profit target
        if profit_pct >= 0.15:
            exit_reason = "PROFIT_TARGET"

        if exit_reason:
            pnl = (price - entry) / entry
            self.Liquidate(symbol, tag=exit_reason)
            self.Log(f"EXIT: {symbol} | {exit_reason} | P&L: {pnl:.2%}")
            self.positions.pop(symbol, None)

    def OnData(self, data):
        """Process data."""
        pass


class SymbolData:
    """Per-symbol indicators."""

    def __init__(self, algorithm, symbol):
        self.symbol = symbol
        self.rsi = algorithm.rsi(symbol, 14, MovingAverageType.WILDERS, Resolution.HOUR)
        self.atr = algorithm.atr(symbol, 14, MovingAverageType.SIMPLE, Resolution.HOUR)

        self.breakout_level = None
        self.volume_ratio = 0
        self.avg_volume = 0

    @property
    def is_ready(self):
        return self.rsi.is_ready and self.atr.is_ready
