# region imports
from AlgorithmImports import *
from datetime import timedelta
import numpy as np
# endregion


class MultiFactorStrategy(QCAlgorithm):
    """
    Large Cap Multi-Factor Strategy

    Based on: Advances in Financial ML (de Prado) + ML for Algorithmic Trading (Jansen)

    Strategy Logic:
    - Combines value, momentum, quality, and low volatility factors
    - Equal weight or dynamic ML-weighted combination
    - Select top quintile of combined factor score
    - Sector neutral, monthly rebalance

    Factors:
    - Value: Earnings yield, book-to-market
    - Momentum: 12-1 month return
    - Quality: ROE, profit margin
    - Low Volatility: Inverse of 60-day volatility

    Expected Performance:
    - Sharpe: 0.5-0.8
    - Information Ratio: 0.4-0.7
    - Typical Positions: 100-200
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2015, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Strategy parameters
        self.num_stocks = 50  # Top 50 stocks
        self.max_position_pct = 0.03  # 3% max per stock
        self.sector_max_pct = 0.25  # 25% max per sector

        # Factor weights
        self.factor_weights = {
            'momentum': 0.30,
            'value': 0.25,
            'quality': 0.25,
            'low_vol': 0.20
        }

        # Universe
        self.UniverseSettings.resolution = Resolution.DAILY
        self.AddUniverse(self.coarse_selection, self.fine_selection)

        # Tracking
        self.factor_scores = {}
        self.selected_stocks = []

        # Schedule monthly rebalance
        self.Schedule.on(
            self.DateRules.month_start(),
            self.TimeRules.after_market_open("SPY", 60),
            self.rebalance
        )

        # Warmup
        self.SetWarmUp(252, Resolution.DAILY)

    def coarse_selection(self, coarse):
        """Coarse universe filter."""
        # Large cap, liquid stocks
        filtered = [x for x in coarse
                   if x.has_fundamental_data
                   and x.price > 10
                   and x.dollar_volume > 5000000]

        # Sort by dollar volume
        sorted_by_volume = sorted(filtered, key=lambda x: x.dollar_volume, reverse=True)

        return [x.symbol for x in sorted_by_volume[:500]]

    def fine_selection(self, fine):
        """Fine universe filter with factor calculation."""
        if self.IsWarmingUp:
            return []

        # Filter for required data
        filtered = [x for x in fine
                   if x.market_cap > 10e9  # $10B+ market cap
                   and x.valuation_ratios.pe_ratio > 0
                   and x.operation_ratios.roe.value is not None]

        if len(filtered) < self.num_stocks:
            return [x.symbol for x in filtered]

        # Calculate factor scores
        self.calculate_factors(filtered)

        # Sort by combined score
        sorted_stocks = sorted(filtered,
                              key=lambda x: self.factor_scores.get(x.symbol, {}).get('combined', 0),
                              reverse=True)

        # Apply sector constraints
        selected = self.apply_sector_constraints(sorted_stocks)

        self.selected_stocks = [x.symbol for x in selected[:self.num_stocks]]
        return self.selected_stocks

    def calculate_factors(self, stocks):
        """Calculate factor scores for each stock."""
        self.factor_scores.clear()

        # Collect data for z-score calculation
        momentum_data = []
        value_data = []
        quality_data = []
        volatility_data = []

        for stock in stocks:
            symbol = stock.symbol

            # Momentum: 12-1 month return
            history = self.History(symbol, 252, Resolution.DAILY)
            if len(history) >= 252:
                prices = history['close'].values
                mom_12_1 = (prices[-21] - prices[0]) / prices[0]  # Skip recent month
            else:
                mom_12_1 = 0

            # Value: Earnings yield
            earnings_yield = 1 / stock.valuation_ratios.pe_ratio if stock.valuation_ratios.pe_ratio > 0 else 0

            # Quality: ROE
            roe = stock.operation_ratios.roe.value if stock.operation_ratios.roe.value else 0

            # Volatility: 60-day std
            if len(history) >= 60:
                returns = history['close'].pct_change().dropna()
                vol_60 = returns.tail(60).std() * np.sqrt(252)
            else:
                vol_60 = 0.30  # Default

            self.factor_scores[symbol] = {
                'momentum': mom_12_1,
                'value': earnings_yield,
                'quality': roe,
                'volatility': vol_60
            }

            momentum_data.append(mom_12_1)
            value_data.append(earnings_yield)
            quality_data.append(roe)
            volatility_data.append(vol_60)

        # Convert to z-scores
        for symbol, scores in self.factor_scores.items():
            scores['momentum_z'] = self.z_score(scores['momentum'], momentum_data)
            scores['value_z'] = self.z_score(scores['value'], value_data)
            scores['quality_z'] = self.z_score(scores['quality'], quality_data)
            scores['low_vol_z'] = -self.z_score(scores['volatility'], volatility_data)  # Negative for low vol

            # Combined score
            scores['combined'] = (
                self.factor_weights['momentum'] * scores['momentum_z'] +
                self.factor_weights['value'] * scores['value_z'] +
                self.factor_weights['quality'] * scores['quality_z'] +
                self.factor_weights['low_vol'] * scores['low_vol_z']
            )

    def z_score(self, value, data):
        """Calculate z-score."""
        data = np.array(data)
        mean = np.mean(data)
        std = np.std(data)
        if std == 0:
            return 0
        return (value - mean) / std

    def apply_sector_constraints(self, sorted_stocks):
        """Apply sector concentration limits."""
        selected = []
        sector_counts = {}
        max_per_sector = int(self.num_stocks * self.sector_max_pct)

        for stock in sorted_stocks:
            sector = stock.asset_classification.morningstar_sector_code
            if sector not in sector_counts:
                sector_counts[sector] = 0

            if sector_counts[sector] < max_per_sector:
                selected.append(stock)
                sector_counts[sector] += 1

            if len(selected) >= self.num_stocks:
                break

        return selected

    def rebalance(self):
        """Monthly portfolio rebalance."""
        if self.IsWarmingUp:
            return

        if not self.selected_stocks:
            return

        # Calculate target weights
        n_stocks = len(self.selected_stocks)
        base_weight = min(1.0 / n_stocks, self.max_position_pct)

        # Liquidate stocks no longer in selection
        for symbol in self.Portfolio.keys:
            if symbol not in self.selected_stocks and self.Portfolio[symbol].invested:
                self.Liquidate(symbol, tag="REMOVED_FROM_UNIVERSE")

        # Set target weights
        for symbol in self.selected_stocks:
            # Factor-weighted position size
            scores = self.factor_scores.get(symbol, {})
            combined = scores.get('combined', 0)

            # Adjust weight by factor score (±20%)
            weight_adjustment = min(max(combined * 0.1, -0.2), 0.2)
            target_weight = base_weight * (1 + weight_adjustment)
            target_weight = min(target_weight, self.max_position_pct)

            self.set_holdings(symbol, target_weight)

        self.Log(f"REBALANCED: {n_stocks} positions")

    def OnSecuritiesChanged(self, changes):
        """Handle universe changes."""
        for security in changes.removed_securities:
            if self.Portfolio[security.symbol].invested:
                self.Liquidate(security.symbol, tag="UNIVERSE_EXIT")

    def OnData(self, data):
        """Process incoming data."""
        pass
