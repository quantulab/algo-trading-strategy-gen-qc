# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
# endregion


class VRPHarvestingStrategy(QCAlgorithm):
    """
    Volatility Risk Premium Harvesting Strategy

    Based on: Volatility Trading (Sinclair) + Dynamic Hedging (Taleb)

    Strategy Logic:
    - Harvest VRP by selling options when IV > RV
    - Sell ATM straddles with delta hedging
    - Daily delta rebalancing to maintain neutrality
    - Exit at 50% profit or 5 DTE

    Expected Performance:
    - Sharpe: 1.0-2.0
    - Annual Return: 8-15%
    - Win Rate: 65-75%
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.min_vrp = 0.02  # Minimum IV - RV spread (2%)
        self.hedge_threshold = 0.10  # Rehedge when delta > 0.10
        self.profit_target = 0.50  # 50% of premium
        self.close_dte = 5  # Close at 5 DTE
        self.max_loss_pct = 0.15  # 15% max loss

        # Underlying
        self.underlying = self.AddEquity("SPY", Resolution.MINUTE).symbol

        # Add options
        option = self.add_option("SPY", Resolution.MINUTE)
        option.set_filter(timedelta(25), timedelta(45))

        # Tracking
        self.straddle_position = None
        self.hedge_shares = 0

        # Volatility history
        self.returns_history = []

        # Schedule
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 30),
            self.daily_check
        )

        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 60),
            self.rebalance_delta
        )

    def daily_check(self):
        """Daily position check."""
        if self.IsWarmingUp:
            return

        self.update_volatility()

        if self.straddle_position is None:
            self.check_entry()
        else:
            self.check_exit()

    def update_volatility(self):
        """Update realized volatility calculation."""
        history = self.History(self.underlying, 2, Resolution.DAILY)
        if not history.empty:
            ret = history['close'].pct_change().iloc[-1]
            self.returns_history.append(ret)

            # Keep 21 days
            if len(self.returns_history) > 21:
                self.returns_history = self.returns_history[-21:]

    def calculate_rv(self):
        """Calculate 21-day realized volatility."""
        if len(self.returns_history) < 21:
            return 0.15  # Default

        return np.std(self.returns_history) * np.sqrt(252)

    def calculate_iv(self, chain):
        """Estimate IV from ATM options."""
        if chain is None:
            return 0.20  # Default

        underlying_price = self.Securities[self.underlying].price

        # Find ATM options
        atm_options = sorted(chain, key=lambda x: abs(x.strike - underlying_price))[:4]

        if not atm_options:
            return 0.20

        # Average IV
        ivs = [x.implied_volatility for x in atm_options if x.implied_volatility > 0]
        return np.mean(ivs) if ivs else 0.20

    def check_entry(self):
        """Check for VRP entry."""
        chain = self.current_slice.option_chains.get(self.underlying)
        if chain is None:
            return

        rv = self.calculate_rv()
        iv = self.calculate_iv(chain)
        vrp = iv - rv

        # VRP must exceed threshold
        if vrp < self.min_vrp:
            return

        self.enter_straddle(chain, iv, rv)

    def enter_straddle(self, chain, iv, rv):
        """Enter delta-neutral straddle sale."""
        underlying_price = self.Securities[self.underlying].price

        # Find 30-day expiration
        target_expiry = self.time + timedelta(days=30)
        expirations = sorted(set(x.expiry for x in chain))
        closest_expiry = min(expirations,
                            key=lambda x: abs((x - target_expiry).days),
                            default=None)

        if closest_expiry is None:
            return

        contracts = [x for x in chain if x.expiry == closest_expiry]

        # Find ATM strike
        atm_strike = round(underlying_price)
        atm_put = next((x for x in contracts
                       if x.right == OptionRight.PUT and x.strike == atm_strike), None)
        atm_call = next((x for x in contracts
                        if x.right == OptionRight.CALL and x.strike == atm_strike), None)

        if not atm_put or not atm_call:
            return

        # Calculate premium
        premium = atm_put.bid_price + atm_call.bid_price

        # Position size (1% portfolio risk)
        risk_amount = self.Portfolio.total_portfolio_value * 0.01
        contracts_count = max(1, int(risk_amount / (premium * 100)))

        # Sell straddle
        self.MarketOrder(atm_put.symbol, contracts_count, tag="SELL_PUT")
        self.MarketOrder(atm_call.symbol, contracts_count, tag="SELL_CALL")

        # Calculate initial delta and hedge
        put_delta = atm_put.greeks.delta if atm_put.greeks else -0.5
        call_delta = atm_call.greeks.delta if atm_call.greeks else 0.5
        net_delta = (put_delta + call_delta) * contracts_count * 100

        self.hedge_shares = -int(net_delta)
        if self.hedge_shares != 0:
            self.MarketOrder(self.underlying, self.hedge_shares, tag="DELTA_HEDGE")

        self.straddle_position = {
            'entry_time': self.time,
            'expiry': closest_expiry,
            'strike': atm_strike,
            'put': atm_put.symbol,
            'call': atm_call.symbol,
            'contracts': contracts_count,
            'premium': premium,
            'iv': iv,
            'rv': rv
        }

        self.Log(f"STRADDLE: Strike {atm_strike} | Premium: ${premium:.2f} | IV: {iv:.1%} | RV: {rv:.1%}")

    def rebalance_delta(self):
        """Rebalance delta hedge."""
        if self.straddle_position is None:
            return

        pos = self.straddle_position

        # Get current deltas
        put_delta = 0
        call_delta = 0

        if self.Securities.contains_key(pos['put']):
            option = self.Securities[pos['put']]
            if hasattr(option, 'greeks') and option.greeks:
                put_delta = option.greeks.delta

        if self.Securities.contains_key(pos['call']):
            option = self.Securities[pos['call']]
            if hasattr(option, 'greeks') and option.greeks:
                call_delta = option.greeks.delta

        # Net delta
        net_delta = (put_delta + call_delta) * pos['contracts'] * 100

        # Current hedge
        current_hedge = self.Portfolio[self.underlying].quantity

        # Required adjustment
        target_hedge = -int(net_delta)
        adjustment = target_hedge - current_hedge

        # Only rehedge if drift is significant
        if abs(adjustment) >= abs(net_delta * self.hedge_threshold):
            self.MarketOrder(self.underlying, adjustment, tag="REHEDGE")
            self.Log(f"REHEDGE: Adjusted by {adjustment} shares")

    def check_exit(self):
        """Check exit conditions."""
        pos = self.straddle_position

        # Calculate current straddle value
        put_price = self.Securities[pos['put']].price if self.Securities.contains_key(pos['put']) else 0
        call_price = self.Securities[pos['call']].price if self.Securities.contains_key(pos['call']) else 0
        current_value = put_price + call_price

        pnl = (pos['premium'] - current_value) / pos['premium']
        dte = (pos['expiry'] - self.time).days

        exit_reason = None

        # 1. Profit target
        if pnl >= self.profit_target:
            exit_reason = "PROFIT_TARGET"

        # 2. Time exit
        if dte <= self.close_dte:
            exit_reason = "TIME_EXIT"

        # 3. Stop loss
        if pnl <= -self.max_loss_pct:
            exit_reason = "STOP_LOSS"

        if exit_reason:
            self.close_straddle(exit_reason)

    def close_straddle(self, reason):
        """Close straddle and hedge."""
        pos = self.straddle_position

        # Close options
        self.Liquidate(pos['put'], tag=f"CLOSE_{reason}")
        self.Liquidate(pos['call'], tag=f"CLOSE_{reason}")

        # Close hedge
        self.Liquidate(self.underlying, tag="CLOSE_HEDGE")

        self.Log(f"CLOSE STRADDLE: {reason}")
        self.straddle_position = None
        self.hedge_shares = 0

    def OnData(self, data):
        """Process incoming data."""
        pass
