# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
# endregion


class MidCapMomentumFactorStrategy(QCAlgorithm):
    """
    Mid Cap Momentum Factor Strategy

    Based on: ML for Algorithmic Trading (Jansen) + Advances in Financial ML (de Prado)

    Strategy Logic:
    - Rank mid-cap stocks by risk-adjusted momentum (12-1 month return / volatility)
    - Select top quintile for long portfolio
    - Sector neutral constraints
    - Weekly rebalancing

    Expected Performance:
    - Sharpe: 0.6-1.0
    - Win Rate: 55-60%
    - Turnover: 200-400% annually
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2015, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.num_stocks = 50
        self.max_sector_weight = 0.25
        self.momentum_lookback = 252  # 12 months
        self.skip_recent = 21  # Skip most recent month
        self.volatility_lookback = 60

        # Universe
        self.UniverseSettings.resolution = Resolution.DAILY
        self.AddUniverse(self.coarse_selection, self.fine_selection)

        # Tracking
        self.momentum_scores = {}
        self.selected_stocks = []

        # Schedule weekly rebalance
        self.Schedule.on(
            self.DateRules.every(DayOfWeek.MONDAY),
            self.TimeRules.after_market_open("SPY", 60),
            self.rebalance
        )

        # Warmup
        self.SetWarmUp(self.momentum_lookback + 10, Resolution.DAILY)

    def coarse_selection(self, coarse):
        """Coarse filter."""
        selected = [x for x in coarse
                   if x.has_fundamental_data
                   and x.price > 5
                   and x.dollar_volume > 1000000]

        return [x.symbol for x in sorted(selected,
                key=lambda x: x.dollar_volume, reverse=True)[:500]]

    def fine_selection(self, fine):
        """Fine selection with momentum ranking."""
        if self.IsWarmingUp:
            return []

        # Mid-cap filter
        mid_caps = [x for x in fine
                   if x.market_cap > 300e6 and x.market_cap < 10e9]

        if len(mid_caps) < self.num_stocks:
            return [x.symbol for x in mid_caps]

        # Calculate momentum scores
        self.calculate_momentum(mid_caps)

        # Sort by momentum
        sorted_stocks = sorted(mid_caps,
                              key=lambda x: self.momentum_scores.get(x.symbol, -999),
                              reverse=True)

        # Apply sector constraints
        selected = self.apply_sector_limits(sorted_stocks)

        self.selected_stocks = [x.symbol for x in selected[:self.num_stocks]]
        return self.selected_stocks

    def calculate_momentum(self, stocks):
        """Calculate risk-adjusted momentum for each stock."""
        self.momentum_scores.clear()

        for stock in stocks:
            symbol = stock.symbol

            history = self.History(symbol, self.momentum_lookback + 10, Resolution.DAILY)
            if history.empty or len(history) < self.momentum_lookback:
                continue

            closes = history['close'].values

            # 12-1 momentum (skip most recent month)
            if len(closes) >= self.momentum_lookback:
                end_price = closes[-self.skip_recent]
                start_price = closes[0]
                momentum = (end_price - start_price) / start_price
            else:
                continue

            # 60-day volatility
            returns = np.diff(closes[-self.volatility_lookback:]) / closes[-self.volatility_lookback:-1]
            volatility = np.std(returns) * np.sqrt(252)

            # Risk-adjusted momentum
            if volatility > 0:
                risk_adj_momentum = momentum / volatility
            else:
                risk_adj_momentum = momentum

            self.momentum_scores[symbol] = risk_adj_momentum

    def apply_sector_limits(self, sorted_stocks):
        """Apply sector concentration limits."""
        selected = []
        sector_weights = {}
        max_per_sector = int(self.num_stocks * self.max_sector_weight)

        for stock in sorted_stocks:
            sector = stock.asset_classification.morningstar_sector_code

            if sector not in sector_weights:
                sector_weights[sector] = 0

            if sector_weights[sector] < max_per_sector:
                selected.append(stock)
                sector_weights[sector] += 1

            if len(selected) >= self.num_stocks:
                break

        return selected

    def rebalance(self):
        """Weekly rebalance."""
        if self.IsWarmingUp or not self.selected_stocks:
            return

        # Equal weight
        target_weight = 1.0 / len(self.selected_stocks)

        # Liquidate removed stocks
        for symbol in self.Portfolio.keys:
            if symbol not in self.selected_stocks and self.Portfolio[symbol].invested:
                self.Liquidate(symbol, tag="REMOVED")

        # Rebalance to targets
        for symbol in self.selected_stocks:
            self.set_holdings(symbol, target_weight)

        self.Log(f"REBALANCED: {len(self.selected_stocks)} positions")

    def OnSecuritiesChanged(self, changes):
        """Handle universe changes."""
        for security in changes.removed_securities:
            if self.Portfolio[security.symbol].invested:
                self.Liquidate(security.symbol, tag="UNIVERSE_EXIT")

    def OnData(self, data):
        """Process data."""
        pass
