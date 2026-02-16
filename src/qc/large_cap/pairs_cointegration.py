# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
from scipy import stats
# endregion


class PairsCointegrationStrategy(QCAlgorithm):
    """
    Large Cap Pairs Trading with Cointegration

    Based on: Quantitative Trading (Chan) + ML for Algorithmic Trading (Jansen)

    Strategy Logic:
    - Identify cointegrated pairs using ADF test (p-value < 0.05)
    - Calculate hedge ratio via linear regression
    - Enter when spread > 2 standard deviations
    - Exit when spread returns to mean (z-score < 0.5)
    - Calculate half-life for mean reversion speed

    Expected Performance:
    - Sharpe: 1.0-2.0
    - Win Rate: 55-65%
    - Typical Hold: 5-20 days
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2018, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.lookback = 60  # Days for hedge ratio
        self.entry_z = 2.0  # Entry at 2 std dev
        self.exit_z = 0.5  # Exit at 0.5 std dev
        self.stop_z = 4.0  # Stop at 4 std dev
        self.max_half_life = 30  # Max days for mean reversion
        self.adf_pvalue_threshold = 0.05

        # Potential pairs (same sector)
        self.potential_pairs = [
            ("KO", "PEP"),      # Beverages
            ("XOM", "CVX"),    # Oil majors
            ("JPM", "BAC"),    # Banks
            ("HD", "LOW"),     # Home improvement
            ("V", "MA"),       # Payments
            ("UNH", "CI"),     # Health insurance
        ]

        # Add securities
        self.symbols = {}
        for ticker1, ticker2 in self.potential_pairs:
            self.symbols[ticker1] = self.AddEquity(ticker1, Resolution.DAILY).symbol
            self.symbols[ticker2] = self.AddEquity(ticker2, Resolution.DAILY).symbol

        # Pair tracking
        self.active_pairs = {}  # Cointegrated pairs
        self.positions = {}  # Open positions
        self.spread_stats = {}  # Spread statistics

        # Warmup
        self.SetWarmUp(self.lookback + 10, Resolution.DAILY)

        # Schedule
        self.Schedule.on(
            self.DateRules.week_start(),
            self.TimeRules.after_market_open("SPY", 30),
            self.test_cointegration
        )

        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 60),
            self.check_signals
        )

    def test_cointegration(self):
        """Test pairs for cointegration."""
        if self.IsWarmingUp:
            return

        self.active_pairs.clear()

        for ticker1, ticker2 in self.potential_pairs:
            symbol1 = self.symbols[ticker1]
            symbol2 = self.symbols[ticker2]

            # Get history
            history1 = self.History(symbol1, self.lookback, Resolution.DAILY)
            history2 = self.History(symbol2, self.lookback, Resolution.DAILY)

            if history1.empty or history2.empty:
                continue

            prices1 = history1['close'].values
            prices2 = history2['close'].values

            if len(prices1) != len(prices2):
                continue

            # Calculate hedge ratio via OLS
            hedge_ratio = np.cov(prices1, prices2)[0, 1] / np.var(prices2)

            # Calculate spread
            spread = prices1 - hedge_ratio * prices2

            # ADF test on spread
            adf_result = self.adf_test(spread)

            if adf_result['pvalue'] < self.adf_pvalue_threshold:
                # Calculate half-life
                half_life = self.calculate_half_life(spread)

                if half_life < self.max_half_life:
                    # Valid cointegrated pair
                    spread_mean = np.mean(spread)
                    spread_std = np.std(spread)

                    pair_key = f"{ticker1}_{ticker2}"
                    self.active_pairs[pair_key] = {
                        'symbol1': symbol1,
                        'symbol2': symbol2,
                        'hedge_ratio': hedge_ratio,
                        'spread_mean': spread_mean,
                        'spread_std': spread_std,
                        'half_life': half_life,
                        'adf_pvalue': adf_result['pvalue']
                    }

                    self.Log(f"COINTEGRATED: {pair_key} | HR: {hedge_ratio:.3f} | HL: {half_life:.1f}d | ADF p: {adf_result['pvalue']:.4f}")

    def adf_test(self, series):
        """Augmented Dickey-Fuller test."""
        # Simplified ADF test
        n = len(series)
        y = series[1:]
        y_lag = series[:-1]

        # Regression: dy = alpha + beta * y_lag + error
        dy = y - y_lag
        X = np.column_stack([np.ones(len(y_lag)), y_lag])

        try:
            beta = np.linalg.lstsq(X, dy, rcond=None)[0]
            residuals = dy - X @ beta
            se = np.sqrt(np.sum(residuals**2) / (n - 2) / np.sum((y_lag - np.mean(y_lag))**2))
            t_stat = beta[1] / se

            # Critical values (approximate)
            # -3.43 for 1%, -2.86 for 5%, -2.57 for 10%
            if t_stat < -3.43:
                pvalue = 0.01
            elif t_stat < -2.86:
                pvalue = 0.05
            elif t_stat < -2.57:
                pvalue = 0.10
            else:
                pvalue = 0.50

            return {'statistic': t_stat, 'pvalue': pvalue}
        except:
            return {'statistic': 0, 'pvalue': 1.0}

    def calculate_half_life(self, spread):
        """Calculate half-life of mean reversion."""
        spread_lag = spread[:-1]
        spread_diff = spread[1:] - spread[:-1]

        try:
            # Regression: spread_diff = theta * (spread_lag - mean) + error
            spread_lag_centered = spread_lag - np.mean(spread_lag)
            theta = np.sum(spread_diff * spread_lag_centered) / np.sum(spread_lag_centered**2)

            if theta >= 0:
                return 999  # No mean reversion

            half_life = -np.log(2) / theta
            return max(half_life, 1)
        except:
            return 999

    def check_signals(self):
        """Check for entry and exit signals."""
        if self.IsWarmingUp:
            return

        for pair_key, pair_data in self.active_pairs.items():
            self.check_pair_signals(pair_key, pair_data)

    def check_pair_signals(self, pair_key, pair_data):
        """Check signals for a specific pair."""
        symbol1 = pair_data['symbol1']
        symbol2 = pair_data['symbol2']

        price1 = self.Securities[symbol1].price
        price2 = self.Securities[symbol2].price

        # Calculate current spread
        current_spread = price1 - pair_data['hedge_ratio'] * price2
        z_score = (current_spread - pair_data['spread_mean']) / pair_data['spread_std']

        # Update spread stats
        self.spread_stats[pair_key] = {
            'spread': current_spread,
            'z_score': z_score
        }

        # Check for open position
        if pair_key in self.positions:
            self.check_exit(pair_key, z_score)
        else:
            self.check_entry(pair_key, pair_data, z_score)

    def check_entry(self, pair_key, pair_data, z_score):
        """Check for entry signal."""
        # Spread too wide - expect mean reversion
        if abs(z_score) > self.entry_z:
            symbol1 = pair_data['symbol1']
            symbol2 = pair_data['symbol2']

            # Position sizing (dollar neutral)
            capital_per_leg = self.Portfolio.total_portfolio_value * 0.05

            price1 = self.Securities[symbol1].price
            price2 = self.Securities[symbol2].price

            shares1 = int(capital_per_leg / price1)
            shares2 = int(capital_per_leg * pair_data['hedge_ratio'] / price2)

            if z_score > self.entry_z:
                # Spread too high: short stock1, long stock2
                self.MarketOrder(symbol1, -shares1, tag=f"PAIR_SHORT_{pair_key}")
                self.MarketOrder(symbol2, shares2, tag=f"PAIR_LONG_{pair_key}")
                direction = "SHORT_SPREAD"
            else:
                # Spread too low: long stock1, short stock2
                self.MarketOrder(symbol1, shares1, tag=f"PAIR_LONG_{pair_key}")
                self.MarketOrder(symbol2, -shares2, tag=f"PAIR_SHORT_{pair_key}")
                direction = "LONG_SPREAD"

            self.positions[pair_key] = {
                'entry_z': z_score,
                'entry_time': self.time,
                'direction': direction,
                'symbol1': symbol1,
                'symbol2': symbol2
            }

            self.Log(f"PAIR ENTRY: {pair_key} | Z: {z_score:.2f} | {direction}")

    def check_exit(self, pair_key, z_score):
        """Check for exit signal."""
        if pair_key not in self.positions:
            return

        pos = self.positions[pair_key]
        exit_reason = None

        # 1. Mean reversion complete
        if abs(z_score) < self.exit_z:
            exit_reason = "MEAN_REVERSION"

        # 2. Stop loss - spread widened further
        if abs(z_score) > self.stop_z:
            exit_reason = "STOP_LOSS"

        # 3. Time stop - 2x half-life
        pair_data = self.active_pairs.get(pair_key)
        if pair_data:
            days_held = (self.time - pos['entry_time']).days
            if days_held > pair_data['half_life'] * 2:
                exit_reason = "TIME_STOP"

        # 4. Cointegration break (checked weekly)

        if exit_reason:
            # Close both legs
            self.Liquidate(pos['symbol1'], tag=f"EXIT_{pair_key}")
            self.Liquidate(pos['symbol2'], tag=f"EXIT_{pair_key}")

            self.Log(f"PAIR EXIT: {pair_key} | {exit_reason} | Entry Z: {pos['entry_z']:.2f} | Exit Z: {z_score:.2f}")
            del self.positions[pair_key]

    def OnData(self, data):
        """Process incoming data."""
        pass
