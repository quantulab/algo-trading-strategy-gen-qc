# Delta-Neutral Gamma Scalping Strategy
# Profit from volatility through dynamic delta hedging
#
# Prerequisites:
# - Expected realized vol > implied vol
# - Very liquid underlying for frequent hedging
# - Tight bid-ask on options
# - Volatility catalyst expected
#
# Entry: Buy ATM straddle when RV > IV expected, delta hedge immediately
# Exit: After event, vol crush, theta burn, or time exit

from AlgorithmImports import *
from collections import deque
import numpy as np
from datetime import datetime, timedelta


class GammaScalpingStrategy(QCAlgorithm):
    """
    Delta-Neutral Gamma Scalping Strategy

    Buy options to acquire positive gamma, then profit by dynamically
    delta hedging as the underlying moves. Makes money from realized
    volatility exceeding implied volatility paid.
    """

    def Initialize(self):
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2024, 1, 1)
        self.SetCash(100000)

        # Add underlying - focus on liquid underlyings
        self.underlying = self.AddEquity("SPY", Resolution.Minute)
        self.underlying_symbol = self.underlying.Symbol

        # Add options
        option = self.AddOption("SPY", Resolution.Minute)
        option.SetFilter(self.OptionFilter)
        self.option_symbol = option.Symbol

        # Strategy parameters
        self.rv_iv_threshold = 1.20          # RV > IV by 20%
        self.delta_rehedge_band = 0.10       # Rehedge when delta drifts 0.10
        self.time_rehedge_hours = 2          # Or rehedge every 2 hours
        self.min_dte = 10                    # Minimum DTE
        self.target_dte = 30                 # Target DTE
        self.max_theta_budget_pct = 0.005    # Max 0.5% portfolio per day in theta

        # Risk management
        self.max_position_risk_pct = 0.03    # 3% portfolio risk per position
        self.max_gamma_dollar = 5000         # $5000 per 1% move
        self.theta_loss_exit_pct = 0.50      # Exit if down 50% from theta

        # Position tracking
        self.straddle_position = None
        self.hedge_shares = 0
        self.last_hedge_time = None
        self.entry_premium = 0
        self.entry_date = None

        # Volatility tracking
        self.rv_window = 21
        self.returns = deque(maxlen=self.rv_window)
        self.previous_price = None

        # Greeks tracking
        self.position_delta = 0
        self.position_gamma = 0
        self.position_theta = 0
        self.position_vega = 0

        # Schedule volatility analysis
        self.Schedule.On(
            self.DateRules.EveryDay("SPY"),
            self.TimeRules.AfterMarketOpen("SPY", 30),
            self.AnalyzeVolatility
        )

        # Schedule rehedge check
        self.Schedule.On(
            self.DateRules.EveryDay("SPY"),
            self.TimeRules.Every(timedelta(minutes=30)),
            self.CheckRehedge
        )

        # Warm-up for volatility calculation
        self.SetWarmUp(timedelta(days=30))

    def OptionFilter(self, universe):
        """Filter options for ATM straddles"""
        return universe.IncludeWeeklys() \
                      .Strikes(-2, 2) \
                      .Expiration(timedelta(days=self.min_dte),
                                 timedelta(days=45))

    def OnData(self, data):
        """Process market data"""
        if self.IsWarmingUp:
            return

        # Track returns for RV calculation
        if data.ContainsKey(self.underlying_symbol):
            current_price = data[self.underlying_symbol].Price
            if self.previous_price is not None and self.previous_price > 0:
                daily_return = np.log(current_price / self.previous_price)
                self.returns.append(daily_return)
            self.previous_price = current_price

        # Manage existing position
        if self.straddle_position is not None:
            self.ManagePosition(data)

    def AnalyzeVolatility(self):
        """Analyze RV vs IV for entry signals"""
        if self.IsWarmingUp:
            return

        if self.straddle_position is not None:
            return  # Already have position

        # Calculate realized volatility
        rv = self.CalculateRealizedVol()
        if rv is None:
            return

        # Get implied volatility from ATM options
        iv = self.GetImpliedVolatility()
        if iv is None:
            return

        self.Debug(f"Vol Analysis - RV: {rv:.1%}, IV: {iv:.1%}, Ratio: {rv/iv:.2f}")

        # Check entry condition: RV > IV
        if rv / iv >= self.rv_iv_threshold:
            self.EnterGammaPosition()

    def CalculateRealizedVol(self):
        """Calculate annualized realized volatility"""
        if len(self.returns) < self.rv_window:
            return None

        returns_array = np.array(list(self.returns))
        daily_vol = np.std(returns_array)
        annual_vol = daily_vol * np.sqrt(252)

        return annual_vol

    def GetImpliedVolatility(self):
        """Get ATM implied volatility"""
        chain = self.OptionChainProvider.GetOptionContractList(
            self.underlying_symbol, self.Time
        )

        if not chain:
            return None

        underlying_price = self.Securities[self.underlying_symbol].Price

        # Find ATM options with target DTE
        target_expiry = self.Time + timedelta(days=self.target_dte)
        best_call = None
        best_distance = float('inf')

        for contract in chain:
            option = self.AddOptionContract(contract, Resolution.Minute)

            # Filter by expiry
            days_to_expiry = (contract.ID.Date - self.Time).days
            if days_to_expiry < self.min_dte or days_to_expiry > 45:
                continue

            # Find ATM
            distance = abs(contract.ID.StrikePrice - underlying_price)
            if distance < best_distance and contract.ID.OptionRight == OptionRight.Call:
                best_distance = distance
                best_call = contract

        if best_call is None:
            return None

        # Get IV from the option
        if best_call in self.Securities:
            security = self.Securities[best_call]
            if hasattr(security, 'ImpliedVolatility'):
                return security.ImpliedVolatility

        # Fallback: estimate from price using simple approximation
        return 0.20  # Default fallback

    def EnterGammaPosition(self):
        """Enter gamma scalping position - buy ATM straddle"""
        underlying_price = self.Securities[self.underlying_symbol].Price

        # Find ATM call and put
        chain = self.CurrentSlice.OptionChains.get(self.option_symbol)
        if chain is None:
            return

        # Filter for target expiry
        filtered = [c for c in chain
                   if self.min_dte <= (c.Expiry - self.Time).days <= 45]

        if not filtered:
            return

        # Find ATM strike
        atm_strike = min(filtered, key=lambda x: abs(x.Strike - underlying_price)).Strike

        # Get ATM call and put
        atm_call = next((c for c in filtered
                        if c.Strike == atm_strike and c.Right == OptionRight.Call), None)
        atm_put = next((c for c in filtered
                       if c.Strike == atm_strike and c.Right == OptionRight.Put), None)

        if atm_call is None or atm_put is None:
            return

        # Calculate position size based on gamma dollar limit
        call_gamma = atm_call.Greeks.Gamma if hasattr(atm_call, 'Greeks') else 0.05
        put_gamma = atm_put.Greeks.Gamma if hasattr(atm_put, 'Greeks') else 0.05
        total_gamma = call_gamma + put_gamma

        if total_gamma <= 0:
            total_gamma = 0.10  # Fallback

        # Gamma dollar = gamma * underlying_price^2 / 100 * contracts
        # Solve for contracts
        contracts = int(self.max_gamma_dollar / (total_gamma * underlying_price * underlying_price / 100))
        contracts = max(1, min(contracts, 10))  # Limit position

        # Check theta budget
        call_theta = atm_call.Greeks.Theta if hasattr(atm_call, 'Greeks') else -0.10
        put_theta = atm_put.Greeks.Theta if hasattr(atm_put, 'Greeks') else -0.10
        daily_theta = abs(call_theta + put_theta) * contracts * 100

        max_daily_theta = self.Portfolio.TotalPortfolioValue * self.max_theta_budget_pct
        if daily_theta > max_daily_theta:
            contracts = int(max_daily_theta / (abs(call_theta + put_theta) * 100))
            contracts = max(1, contracts)

        # Buy straddle
        self.MarketOrder(atm_call.Symbol, contracts)
        self.MarketOrder(atm_put.Symbol, contracts)

        # Calculate initial delta and hedge
        call_delta = atm_call.Greeks.Delta if hasattr(atm_call, 'Greeks') else 0.50
        put_delta = atm_put.Greeks.Delta if hasattr(atm_put, 'Greeks') else -0.50
        net_delta = (call_delta + put_delta) * contracts * 100

        # Hedge delta with shares
        self.hedge_shares = -int(net_delta)
        if self.hedge_shares != 0:
            self.MarketOrder(self.underlying_symbol, self.hedge_shares)

        # Track position
        straddle_cost = (atm_call.AskPrice + atm_put.AskPrice) * contracts * 100
        self.straddle_position = {
            'call_symbol': atm_call.Symbol,
            'put_symbol': atm_put.Symbol,
            'contracts': contracts,
            'strike': atm_strike,
            'expiry': atm_call.Expiry
        }
        self.entry_premium = straddle_cost
        self.entry_date = self.Time
        self.last_hedge_time = self.Time

        # Store greeks
        self.position_gamma = total_gamma * contracts
        self.position_theta = (call_theta + put_theta) * contracts
        self.position_delta = 0  # Hedged to neutral

        self.Debug(f"Entered gamma position: {contracts} straddles @ ${atm_strike}, "
                   f"Premium: ${straddle_cost:.2f}, Hedge shares: {self.hedge_shares}")

    def CheckRehedge(self):
        """Check if rehedging is needed"""
        if self.straddle_position is None:
            return

        # Time-based rehedge
        if self.last_hedge_time is not None:
            hours_since_hedge = (self.Time - self.last_hedge_time).total_seconds() / 3600
            if hours_since_hedge >= self.time_rehedge_hours:
                self.Rehedge("Time-based")
                return

    def ManagePosition(self, data):
        """Manage gamma scalping position"""
        if self.straddle_position is None:
            return

        call_symbol = self.straddle_position['call_symbol']
        put_symbol = self.straddle_position['put_symbol']
        contracts = self.straddle_position['contracts']

        # Get current option prices and greeks
        if call_symbol not in self.Securities or put_symbol not in self.Securities:
            return

        call_security = self.Securities[call_symbol]
        put_security = self.Securities[put_symbol]

        if not call_security.IsTradable or not put_security.IsTradable:
            return

        # Calculate current delta
        call_delta = 0.50  # Fallback
        put_delta = -0.50
        if hasattr(call_security, 'Greeks') and call_security.Greeks is not None:
            call_delta = call_security.Greeks.Delta
        if hasattr(put_security, 'Greeks') and put_security.Greeks is not None:
            put_delta = put_security.Greeks.Delta

        net_delta = (call_delta + put_delta) * contracts * 100 + self.hedge_shares

        # Check delta band for rehedge
        if abs(net_delta / 100) > self.delta_rehedge_band * contracts:
            self.Rehedge("Delta-band")

        # Check exit conditions
        self.CheckExitConditions(data)

    def Rehedge(self, reason):
        """Rehedge delta to neutral"""
        if self.straddle_position is None:
            return

        call_symbol = self.straddle_position['call_symbol']
        put_symbol = self.straddle_position['put_symbol']
        contracts = self.straddle_position['contracts']

        call_security = self.Securities[call_symbol]
        put_security = self.Securities[put_symbol]

        # Get current deltas
        call_delta = call_security.Greeks.Delta if hasattr(call_security, 'Greeks') and call_security.Greeks else 0.50
        put_delta = put_security.Greeks.Delta if hasattr(put_security, 'Greeks') and put_security.Greeks else -0.50

        # Calculate target hedge
        option_delta = (call_delta + put_delta) * contracts * 100
        target_hedge = -int(option_delta)

        # Adjust share position
        hedge_adjustment = target_hedge - self.hedge_shares
        if abs(hedge_adjustment) >= 10:  # Minimum adjustment
            self.MarketOrder(self.underlying_symbol, hedge_adjustment)
            self.hedge_shares = target_hedge
            self.last_hedge_time = self.Time

            self.Debug(f"Rehedged ({reason}): Adjusted {hedge_adjustment} shares, "
                      f"Net hedge: {self.hedge_shares}")

    def CheckExitConditions(self, data):
        """Check exit conditions for gamma position"""
        if self.straddle_position is None:
            return

        call_symbol = self.straddle_position['call_symbol']
        put_symbol = self.straddle_position['put_symbol']
        contracts = self.straddle_position['contracts']
        expiry = self.straddle_position['expiry']

        # Get current option values
        call_price = self.Securities[call_symbol].Price
        put_price = self.Securities[put_symbol].Price
        current_value = (call_price + put_price) * contracts * 100

        # Exit condition 1: Time exit (10 DTE remaining)
        days_to_expiry = (expiry - self.Time).days
        if days_to_expiry <= self.min_dte:
            self.ExitPosition("Time exit - approaching expiry")
            return

        # Exit condition 2: Theta burn (down 50% from entry)
        if current_value < self.entry_premium * (1 - self.theta_loss_exit_pct):
            self.ExitPosition("Theta burn - max loss")
            return

        # Exit condition 3: Vol crush (check if IV dropped significantly)
        # Would need to track entry IV vs current IV
        # Simplified: exit if position has large profit from gamma
        if current_value > self.entry_premium * 1.5:
            self.ExitPosition("Profit target - gamma capture")
            return

    def ExitPosition(self, reason):
        """Exit gamma scalping position"""
        if self.straddle_position is None:
            return

        call_symbol = self.straddle_position['call_symbol']
        put_symbol = self.straddle_position['put_symbol']

        # Close options
        self.Liquidate(call_symbol)
        self.Liquidate(put_symbol)

        # Close hedge
        if self.hedge_shares != 0:
            self.MarketOrder(self.underlying_symbol, -self.hedge_shares)

        # Calculate P&L
        self.Debug(f"Closed gamma position: {reason}")

        # Reset tracking
        self.straddle_position = None
        self.hedge_shares = 0
        self.entry_premium = 0
        self.entry_date = None
        self.last_hedge_time = None

    def OnEndOfDay(self, symbol):
        """End of day processing"""
        if symbol == self.underlying_symbol and self.straddle_position is not None:
            # Log daily P&L
            call_symbol = self.straddle_position['call_symbol']
            put_symbol = self.straddle_position['put_symbol']
            contracts = self.straddle_position['contracts']

            if call_symbol in self.Securities and put_symbol in self.Securities:
                call_price = self.Securities[call_symbol].Price
                put_price = self.Securities[put_symbol].Price
                current_value = (call_price + put_price) * contracts * 100
                pnl = current_value - self.entry_premium

                self.Debug(f"EOD Gamma Position - Value: ${current_value:.2f}, "
                          f"Entry: ${self.entry_premium:.2f}, P&L: ${pnl:.2f}")
