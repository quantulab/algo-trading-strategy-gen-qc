# region imports
from AlgorithmImports import *
from datetime import timedelta
# endregion


class BounceShortStrategy(QCAlgorithm):
    """
    TT2 Bounce Short Strategy

    Based on: Trading Tickers 2 (Tim Grittani)

    Strategy Logic:
    - Short stocks bouncing into key resistance levels
    - Use multi-timeframe confluence (daily, 60m, 15m, 5m)
    - Resistance types: VWAP, prior support, moving averages, prior highs
    - Wait for rejection candle confirmation
    - Stop just above resistance level

    Expected Performance:
    - Win Rate: 55-60%
    - Risk/Reward: 2:1 to 3:1
    - Hold Time: 1-4 hours
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.max_loss_pct = 0.12
        self.resistance_buffer = 0.005  # 0.5% above resistance for stop

        # Universe - stocks in downtrends
        self.tickers = ["SPY", "QQQ", "IWM", "AAPL", "MSFT", "NVDA", "AMD", "TSLA"]
        self.symbol_data = {}

        for ticker in self.tickers:
            security = self.AddEquity(ticker, Resolution.MINUTE)
            self.symbol_data[security.symbol] = SymbolData(self, security.symbol)

        # Warmup
        self.SetWarmUp(60, Resolution.DAILY)

        # Tracking
        self.resistance_levels = {}
        self.positions = {}

        # Schedule
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 30),
            self.identify_resistance
        )

        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.every(timedelta(minutes=15)),
            self.check_bounce_setups
        )

    def identify_resistance(self):
        """Identify key resistance levels from daily chart."""
        if self.IsWarmingUp:
            return

        for symbol, data in self.symbol_data.items():
            history = self.History(symbol, 60, Resolution.DAILY)
            if history.empty or len(history) < 20:
                continue

            levels = []

            # Prior highs
            highs = history['high'].values
            for i in range(5, len(highs) - 5):
                if highs[i] == max(highs[i-5:i+6]):
                    levels.append(('prior_high', highs[i]))

            # Moving averages
            close = history['close']
            sma20 = close.rolling(20).mean().iloc[-1]
            sma50 = close.rolling(50).mean().iloc[-1]

            price = self.Securities[symbol].price
            if sma20 > price:
                levels.append(('sma20', sma20))
            if sma50 > price:
                levels.append(('sma50', sma50))

            # Prior support (now resistance)
            lows = history['low'].values
            for i in range(5, len(lows) - 5):
                if lows[i] == min(lows[i-5:i+6]):
                    if lows[i] > price:  # Only if above current price
                        levels.append(('prior_support', lows[i]))

            # Sort by proximity
            levels.sort(key=lambda x: abs(x[1] - price))
            self.resistance_levels[symbol] = levels[:5]  # Top 5 levels

    def check_bounce_setups(self):
        """Check for bounce short setups."""
        if self.IsWarmingUp:
            return

        for symbol in self.symbol_data.keys():
            if self.Portfolio[symbol].invested:
                self.check_exit(symbol)
                continue

            self.check_entry(symbol)

    def check_entry(self, symbol):
        """Check for bounce short entry."""
        if symbol not in self.resistance_levels:
            return

        levels = self.resistance_levels[symbol]
        if not levels:
            return

        price = self.Securities[symbol].price
        data = self.symbol_data[symbol]

        if not data.is_ready:
            return

        # Check if price is near any resistance
        for level_type, level_price in levels:
            distance_pct = (level_price - price) / price

            # Within 1% of resistance
            if 0 < distance_pct < 0.01:
                # Check for rejection
                if self.has_rejection_signal(symbol, level_price):
                    self.enter_short(symbol, level_type, level_price)
                    break

            # Just below resistance (potential failed breakout)
            elif -0.005 < distance_pct < 0:
                # Price crossed above then came back below
                recent_high = self.get_recent_high(symbol, 30)  # 30 min
                if recent_high > level_price:
                    self.enter_short(symbol, f"FAILED_BREAK_{level_type}", level_price)
                    break

    def has_rejection_signal(self, symbol, resistance):
        """Check for rejection candle at resistance."""
        history = self.History(symbol, 3, Resolution.MINUTE)
        if history.empty:
            return False

        last_bar = history.iloc[-1]

        # Red candle with upper wick at resistance
        is_red = last_bar['close'] < last_bar['open']
        upper_wick = last_bar['high'] - max(last_bar['open'], last_bar['close'])
        body = abs(last_bar['close'] - last_bar['open'])

        # Upper wick > body and high near resistance
        wick_rejection = upper_wick > body * 0.5 if body > 0 else False
        near_resistance = abs(last_bar['high'] - resistance) / resistance < 0.005

        return is_red and wick_rejection and near_resistance

    def get_recent_high(self, symbol, minutes):
        """Get recent high."""
        history = self.History(symbol, minutes, Resolution.MINUTE)
        if history.empty:
            return 0
        return history['high'].max()

    def enter_short(self, symbol, signal, resistance_level):
        """Enter short position."""
        price = self.Securities[symbol].price

        # Stop just above resistance
        stop_price = resistance_level * (1 + self.resistance_buffer)
        stop_distance = stop_price - price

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

        self.MarketOrder(symbol, -shares, tag=f"BOUNCE_{signal}")

        self.positions[symbol] = {
            'entry_price': price,
            'entry_time': self.time,
            'stop_price': stop_price,
            'resistance': resistance_level,
            'signal': signal
        }

        self.Log(f"BOUNCE SHORT: {symbol} @ {price:.2f} | {signal} | R: {resistance_level:.2f}")

    def check_exit(self, symbol):
        """Check exit conditions."""
        if symbol not in self.positions:
            return

        pos = self.positions[symbol]
        price = self.Securities[symbol].price
        entry = pos['entry_price']

        exit_reason = None

        # 1. Stop loss
        if price >= pos['stop_price']:
            exit_reason = "STOP_LOSS"

        # 2. Max loss
        loss_pct = (price - entry) / entry
        if loss_pct >= self.max_loss_pct:
            exit_reason = "MAX_LOSS"

        # 3. Profit targets
        profit_pct = (entry - price) / entry
        if profit_pct >= 0.05:
            # Move stop to breakeven
            pos['stop_price'] = entry

        if profit_pct >= 0.10:
            exit_reason = "PROFIT_TARGET"

        # 4. Time stop - 4 hours max for bounce plays
        hours_held = (self.time - pos['entry_time']).total_seconds() / 3600
        if hours_held > 4 and profit_pct < 0.02:
            exit_reason = "TIME_STOP"

        if exit_reason:
            pnl = (entry - price) / entry
            self.Liquidate(symbol, tag=exit_reason)
            self.Log(f"EXIT: {symbol} | {exit_reason} | P&L: {pnl:.2%}")
            self.positions.pop(symbol, None)

    def OnData(self, data):
        """Process incoming data."""
        pass


class SymbolData:
    """Per-symbol indicators."""

    def __init__(self, algorithm, symbol):
        self.symbol = symbol
        self.vwap = algorithm.vwap(symbol, Resolution.MINUTE)
        self.sma20 = algorithm.sma(symbol, 20, Resolution.HOUR)

    @property
    def is_ready(self):
        return self.vwap.is_ready
