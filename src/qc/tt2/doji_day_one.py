# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
# endregion


class DojiDayOneStrategy(QCAlgorithm):
    """
    TT2 Doji Day One Short Strategy

    Based on: Trading Tickers 2 (Tim Grittani)

    Strategy Logic:
    - Short stocks that gap up 40%+ on Day 1 but close below their open
    - This doji/bearish reversal pattern has 84% historical gap down rate
    - Entry into close on Day 1 or gap down open Day 2
    - Stop at previous day high, max 12% loss
    - Overnight hold with reduced position size

    Expected Performance:
    - Gap Down Rate: 84%
    - Win Rate: 70-75%
    - Risk/Reward: 2:1 to 4:1
    - Hold Time: Overnight to 1-2 days
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)
        self.SetBrokerageModel(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)

        # Strategy parameters
        self.min_gap_pct = 0.40  # 40%+ gapper
        self.max_loss_pct = 0.12  # 12% max loss
        self.overnight_size_reduction = 0.50  # 50% of normal size overnight

        # Universe
        self.UniverseSettings.resolution = Resolution.DAILY
        self.AddUniverse(self.coarse_selection)

        # Tracking
        self.doji_candidates = {}  # Stocks meeting criteria today
        self.positions = {}

        # Schedule - scan near close
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.before_market_close("SPY", 30),
            self.scan_for_doji
        )

        # Check Day 2 opens
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 15),
            self.check_day2_entries
        )

    def coarse_selection(self, coarse):
        """Select liquid stocks with high volume."""
        selected = [x for x in coarse
                   if x.has_fundamental_data
                   and x.price > 1
                   and x.dollar_volume > 500000]

        return [x.symbol for x in sorted(selected,
                key=lambda x: x.dollar_volume, reverse=True)[:200]]

    def scan_for_doji(self):
        """Scan for doji day one candidates."""
        if self.IsWarmingUp:
            return

        self.doji_candidates.clear()

        for symbol in self.ActiveSecurities.keys:
            if self.Portfolio[symbol].invested:
                continue

            self.evaluate_doji_setup(symbol)

    def evaluate_doji_setup(self, symbol):
        """Check if stock has doji day one setup."""
        # Get today's bar
        history = self.History(symbol, 5, Resolution.DAILY)
        if history.empty or len(history) < 2:
            return

        today = history.iloc[-1]
        yesterday = history.iloc[-2]

        # Calculate gap up percentage
        gap_pct = (today['open'] - yesterday['close']) / yesterday['close']

        # Check criteria
        # 1. Gapped up 40%+
        if gap_pct < self.min_gap_pct:
            return

        # 2. Close below open (red candle or doji)
        if today['close'] >= today['open']:
            return

        # 3. Additional: long upper wick (rejection)
        upper_wick = today['high'] - max(today['open'], today['close'])
        body = abs(today['close'] - today['open'])
        range_size = today['high'] - today['low']

        # Close in bottom 25% of range
        close_position = (today['close'] - today['low']) / range_size if range_size > 0 else 0.5
        if close_position > 0.25:
            return

        # Volume check
        avg_volume = history['volume'][:-1].mean()
        volume_ratio = today['volume'] / avg_volume if avg_volume > 0 else 0

        if volume_ratio < 2.0:  # Need elevated volume
            return

        # This is a valid setup
        self.doji_candidates[symbol] = {
            'gap_pct': gap_pct,
            'day_high': today['high'],
            'day_low': today['low'],
            'close': today['close'],
            'open': today['open'],
            'volume_ratio': volume_ratio,
            'upper_wick_ratio': upper_wick / range_size if range_size > 0 else 0
        }

        self.Log(f"DOJI CANDIDATE: {symbol} | Gap: {gap_pct:.1%} | Close below open")

        # Enter into close (last 30 min)
        self.enter_short_day1(symbol)

    def enter_short_day1(self, symbol):
        """Enter short into close on Day 1."""
        if symbol not in self.doji_candidates:
            return

        setup = self.doji_candidates[symbol]
        price = self.Securities[symbol].price

        # Reduced size for overnight hold
        base_risk = 0.02  # 2% base risk
        adjusted_risk = base_risk * self.overnight_size_reduction

        # Stop at day high
        stop_price = setup['day_high']
        stop_distance = stop_price - price

        if stop_distance <= 0:
            return

        # Position sizing
        risk_amount = self.Portfolio.total_portfolio_value * adjusted_risk
        shares = int(risk_amount / stop_distance)

        # Cap at max loss percentage
        max_shares_for_loss = int(self.Portfolio.total_portfolio_value * 0.03 / price)  # 3% position
        shares = min(shares, max_shares_for_loss)

        if shares <= 0:
            return

        # Short
        self.MarketOrder(symbol, -shares, tag="DOJI_DAY1_SHORT")

        self.positions[symbol] = {
            'entry_price': price,
            'entry_time': self.time,
            'stop_price': stop_price,
            'target_gap_fill': setup['open'] * 0.95,  # Below open
            'day_high': setup['day_high'],
            'gap_pct': setup['gap_pct']
        }

        self.Log(f"DOJI SHORT: {symbol} @ {price:.2f} | Gap: {setup['gap_pct']:.1%} | Stop: {stop_price:.2f}")

    def check_day2_entries(self):
        """Check for Day 2 gap down entries."""
        # For stocks we didn't enter on Day 1
        for symbol in list(self.doji_candidates.keys()):
            if self.Portfolio[symbol].invested:
                continue

            setup = self.doji_candidates[symbol]
            price = self.Securities[symbol].price

            # Check if gapped down
            if price < setup['close'] * 0.95:  # 5%+ gap down
                # Enter on bounce to VWAP or just short the gap
                self.enter_short_day2(symbol, setup)

    def enter_short_day2(self, symbol, setup):
        """Enter short on Day 2 gap down."""
        price = self.Securities[symbol].price

        # Stop at Day 1 high
        stop_price = setup['day_high']
        stop_distance = stop_price - price

        if stop_distance <= 0 or stop_distance / price > self.max_loss_pct:
            return

        # Position sizing (normal size for day trade)
        risk_amount = self.Portfolio.total_portfolio_value * 0.02
        shares = int(risk_amount / stop_distance)

        max_shares = int(self.Portfolio.total_portfolio_value * 0.05 / price)
        shares = min(shares, max_shares)

        if shares <= 0:
            return

        self.MarketOrder(symbol, -shares, tag="DOJI_DAY2_SHORT")

        self.positions[symbol] = {
            'entry_price': price,
            'entry_time': self.time,
            'stop_price': stop_price,
            'target_gap_fill': setup['open'] * 0.90,
            'day_high': setup['day_high'],
            'gap_pct': setup['gap_pct']
        }

        self.Log(f"DOJI DAY2 SHORT: {symbol} @ {price:.2f}")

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

        # 1. Stop loss at day high
        if price >= pos['stop_price']:
            exit_reason = "STOP_LOSS"

        # 2. Max loss percentage
        loss_pct = (price - entry) / entry
        if loss_pct >= self.max_loss_pct:
            exit_reason = "MAX_LOSS"

        # 3. Profit targets
        profit_pct = (entry - price) / entry
        if profit_pct >= 0.15:  # 15%+ profit - take it
            exit_reason = "PROFIT_TARGET"
        elif profit_pct >= 0.08:  # 8%+ and held 2+ days
            days_held = (self.time - pos['entry_time']).days
            if days_held >= 2:
                exit_reason = "TIME_PROFIT"

        # 4. Trail stop after profit
        if profit_pct >= 0.05:
            # Move stop to breakeven
            pos['stop_price'] = entry

        if exit_reason:
            pnl = (entry - price) / entry
            self.Liquidate(symbol, tag=exit_reason)
            self.Log(f"EXIT: {symbol} | {exit_reason} | P&L: {pnl:.2%}")
            self.cleanup(symbol)

    def cleanup(self, symbol):
        """Clean up tracking."""
        self.positions.pop(symbol, None)
        self.doji_candidates.pop(symbol, None)
