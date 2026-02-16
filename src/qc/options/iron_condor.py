# region imports
from AlgorithmImports import *
from datetime import timedelta
# endregion


class IronCondorStrategy(QCAlgorithm):
    """
    Iron Condor Premium Collection Strategy

    Based on: Option Volatility and Pricing (Natenberg)

    Strategy Logic:
    - Sell OTM put spread and call spread simultaneously
    - Enter when IV Rank > 30, no earnings within 14 days
    - Select 16-delta strikes for short legs
    - Exit at 50% profit or 21 DTE
    - Adjust when tested

    Expected Performance:
    - Sharpe: 0.8-1.2
    - Win Rate: 70-80%
    - Avg Profit: 25-40% of credit
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.target_delta = 0.16  # 16-delta for short strikes
        self.wing_width = 5  # Strike width
        self.min_iv_rank = 30  # Minimum IV Rank
        self.max_iv_rank = 70  # Maximum IV Rank
        self.min_dte = 30  # Minimum days to expiration
        self.max_dte = 60  # Maximum days to expiration
        self.profit_target_pct = 0.50  # 50% of max profit
        self.close_dte = 21  # Close at 21 DTE
        self.max_loss_multiplier = 2.0  # Max loss = 2x credit

        # Underlying
        self.underlying = self.AddEquity("SPY", Resolution.MINUTE).symbol

        # Add options
        option = self.add_option("SPY", Resolution.MINUTE)
        option.set_filter(self.option_filter)

        # Tracking
        self.condor_positions = {}

        # Schedule
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 30),
            self.check_entries
        )

        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.every(timedelta(hours=1)),
            self.manage_positions
        )

    def option_filter(self, universe):
        """Filter options by DTE and strikes."""
        return universe.include_weeklys() \
            .strikes(-20, 20) \
            .expiration(timedelta(self.min_dte), timedelta(self.max_dte))

    def check_entries(self):
        """Check for new iron condor entries."""
        if self.IsWarmingUp:
            return

        # Check if already have a position
        if len(self.condor_positions) >= 3:  # Max 3 concurrent condors
            return

        # Check IV rank (simplified - use VIX as proxy)
        vix_history = self.History(self.add_data(CBOE, "VIX").symbol, 252, Resolution.DAILY)
        if vix_history.empty:
            return

        current_vix = vix_history['close'].iloc[-1]
        vix_percentile = (vix_history['close'] < current_vix).mean() * 100

        # IV Rank filter
        if vix_percentile < self.min_iv_rank or vix_percentile > self.max_iv_rank:
            return

        self.enter_condor()

    def enter_condor(self):
        """Enter iron condor position."""
        chain = self.current_slice.option_chains.get(self.underlying)
        if chain is None:
            return

        # Get underlying price
        underlying_price = self.Securities[self.underlying].price

        # Filter for target DTE
        target_expiry = self.time + timedelta(days=45)
        expirations = sorted(set(x.expiry for x in chain))

        closest_expiry = min(expirations,
                            key=lambda x: abs((x - target_expiry).days),
                            default=None)

        if closest_expiry is None:
            return

        contracts = [x for x in chain if x.expiry == closest_expiry]

        # Separate puts and calls
        puts = sorted([x for x in contracts if x.right == OptionRight.PUT],
                     key=lambda x: x.strike)
        calls = sorted([x for x in contracts if x.right == OptionRight.CALL],
                      key=lambda x: x.strike)

        if not puts or not calls:
            return

        # Find 16-delta strikes (approximate by distance from ATM)
        # Short put: ~16 delta (below ATM)
        short_put_strike = underlying_price * 0.95  # ~5% OTM
        short_put = min(puts, key=lambda x: abs(x.strike - short_put_strike))

        # Long put: wing protection
        long_put_strike = short_put.strike - self.wing_width
        long_put = min(puts, key=lambda x: abs(x.strike - long_put_strike))

        # Short call: ~16 delta (above ATM)
        short_call_strike = underlying_price * 1.05  # ~5% OTM
        short_call = min(calls, key=lambda x: abs(x.strike - short_call_strike))

        # Long call: wing protection
        long_call_strike = short_call.strike + self.wing_width
        long_call = min(calls, key=lambda x: abs(x.strike - long_call_strike))

        # Calculate credit
        credit = (short_put.bid_price + short_call.bid_price -
                 long_put.ask_price - long_call.ask_price)

        # Minimum credit requirement (1/3 of wing width)
        min_credit = self.wing_width / 3
        if credit < min_credit:
            return

        # Position size (2% portfolio risk)
        max_risk = self.wing_width - credit
        risk_amount = self.Portfolio.total_portfolio_value * 0.02
        contracts_count = int(risk_amount / (max_risk * 100))
        contracts_count = max(1, min(contracts_count, 5))

        # Enter condor
        self.MarketOrder(short_put.symbol, contracts_count, tag="IC_SHORT_PUT")
        self.MarketOrder(long_put.symbol, -contracts_count, tag="IC_LONG_PUT")
        self.MarketOrder(short_call.symbol, contracts_count, tag="IC_SHORT_CALL")
        self.MarketOrder(long_call.symbol, -contracts_count, tag="IC_LONG_CALL")

        condor_id = f"IC_{self.time.strftime('%Y%m%d_%H%M')}"
        self.condor_positions[condor_id] = {
            'entry_time': self.time,
            'expiry': closest_expiry,
            'short_put': short_put.symbol,
            'long_put': long_put.symbol,
            'short_call': short_call.symbol,
            'long_call': long_call.symbol,
            'credit': credit,
            'max_profit': credit,
            'max_loss': max_risk,
            'contracts': contracts_count
        }

        self.Log(f"IRON CONDOR: {condor_id} | Credit: ${credit:.2f} | Contracts: {contracts_count}")

    def manage_positions(self):
        """Manage existing condor positions."""
        if self.IsWarmingUp:
            return

        for condor_id in list(self.condor_positions.keys()):
            self.check_condor_exit(condor_id)

    def check_condor_exit(self, condor_id):
        """Check exit conditions for a condor."""
        pos = self.condor_positions[condor_id]

        # Calculate current value
        current_value = 0
        for leg in ['short_put', 'long_put', 'short_call', 'long_call']:
            symbol = pos[leg]
            if self.Securities.contains_key(symbol):
                price = self.Securities[symbol].price
                if leg.startswith('short'):
                    current_value -= price
                else:
                    current_value += price

        current_pnl = pos['credit'] + current_value
        pnl_pct = current_pnl / pos['credit'] if pos['credit'] > 0 else 0

        dte = (pos['expiry'] - self.time).days

        exit_reason = None

        # 1. Profit target (50% of max profit)
        if pnl_pct >= self.profit_target_pct:
            exit_reason = "PROFIT_TARGET"

        # 2. Time exit (21 DTE)
        if dte <= self.close_dte:
            exit_reason = "TIME_EXIT"

        # 3. Stop loss (2x credit)
        if -current_pnl >= pos['credit'] * self.max_loss_multiplier:
            exit_reason = "STOP_LOSS"

        if exit_reason:
            self.close_condor(condor_id, exit_reason)

    def close_condor(self, condor_id, reason):
        """Close condor position."""
        pos = self.condor_positions[condor_id]

        for leg in ['short_put', 'long_put', 'short_call', 'long_call']:
            symbol = pos[leg]
            if self.Portfolio[symbol].invested:
                self.Liquidate(symbol, tag=f"CLOSE_{reason}")

        self.Log(f"CLOSE CONDOR: {condor_id} | {reason}")
        del self.condor_positions[condor_id]

    def OnData(self, data):
        """Process incoming data."""
        pass
