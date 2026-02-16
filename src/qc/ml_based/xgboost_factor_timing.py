# XGBoost Factor Timing Strategy
# ML-enhanced factor timing using gradient boosting
#
# Prerequisites:
# - Factor return data available
# - Macro and market features calculated
# - Cross-validation framework in place
#
# Entry: Overweight factors predicted to outperform
# Exit: Monthly rebalance based on new predictions

from AlgorithmImports import *
from collections import deque
import numpy as np


class XGBoostFactorTimingStrategy(QCAlgorithm):
    """
    XGBoost Factor Timing Strategy

    Uses XGBoost gradient boosting to predict which factors (value, momentum,
    quality, low-vol) will outperform in upcoming periods. Dynamically allocates
    to factors based on ML predictions and market conditions.

    Note: In production, XGBoost model would be trained offline.
    This implementation uses a simplified feature-based allocation.
    """

    def Initialize(self):
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2024, 1, 1)
        self.SetCash(100000)

        # Factor ETFs
        self.factors = {
            'value': self.AddEquity("VTV", Resolution.Daily).Symbol,      # Vanguard Value
            'momentum': self.AddEquity("MTUM", Resolution.Daily).Symbol,  # iShares Momentum
            'quality': self.AddEquity("QUAL", Resolution.Daily).Symbol,   # iShares Quality
            'low_vol': self.AddEquity("USMV", Resolution.Daily).Symbol,   # iShares Low Vol
            'size': self.AddEquity("IWM", Resolution.Daily).Symbol,       # Small cap
        }

        # Benchmark
        self.spy = self.AddEquity("SPY", Resolution.Daily).Symbol

        # Market features
        self.vix = self.AddEquity("VIXY", Resolution.Daily).Symbol  # VIX proxy
        self.tlt = self.AddEquity("TLT", Resolution.Daily).Symbol   # Treasury proxy

        # Strategy parameters
        self.base_allocation = 0.20          # 20% base per factor
        self.max_tilt = 0.20                 # Max +/- 20% tilt
        self.max_factor_weight = 0.40        # Max 40% in any factor
        self.min_factor_weight = 0.10        # Min 10% in any factor
        self.rebalance_threshold = 0.05      # 5% drift before rebalance
        self.max_drawdown_trigger = 0.15     # 15% drawdown reduces exposure

        # Feature tracking
        self.feature_data = FactorFeatureData(self)

        # Current allocations
        self.target_weights = {factor: self.base_allocation for factor in self.factors}

        # Warm-up
        self.SetWarmUp(timedelta(days=252))

        # Schedule monthly rebalance
        self.Schedule.On(
            self.DateRules.MonthStart("SPY"),
            self.TimeRules.AfterMarketOpen("SPY", 30),
            self.MonthlyRebalance
        )

        # Schedule weekly feature update
        self.Schedule.On(
            self.DateRules.WeekStart("SPY"),
            self.TimeRules.AfterMarketOpen("SPY", 30),
            self.UpdateFeatures
        )

    def UpdateFeatures(self):
        """Update feature data for prediction"""
        if self.IsWarmingUp:
            return

        self.feature_data.Update()

    def MonthlyRebalance(self):
        """Monthly rebalance based on factor predictions"""
        if self.IsWarmingUp:
            return

        # Get predictions (simulated XGBoost output)
        predictions = self.GetFactorPredictions()

        # Calculate target weights
        self.target_weights = self.CalculateTargetWeights(predictions)

        # Check for regime change (crisis mode)
        if self.IsHighRiskRegime():
            self.Debug("High risk regime detected - reducing exposure")
            self.target_weights = {
                factor: weight * 0.5 for factor, weight in self.target_weights.items()
            }

        # Execute rebalance
        self.ExecuteRebalance()

    def GetFactorPredictions(self):
        """
        Get factor predictions using features.

        In production, this would run XGBoost model inference.
        Here we use a simplified rule-based system based on
        the features that XGBoost would learn to weight.
        """
        if not self.feature_data.IsReady:
            return {factor: 0 for factor in self.factors}

        features = self.feature_data.GetFeatures()

        predictions = {}

        # Value factor prediction
        # Value does well: high credit spreads, low VIX, steep yield curve
        value_score = (
            features.get('credit_spread_high', 0) * 0.3 +
            features.get('vix_low', 0) * 0.2 +
            features.get('yield_curve_steep', 0) * 0.2 +
            features.get('value_momentum', 0) * 0.3
        )
        predictions['value'] = value_score

        # Momentum factor prediction
        # Momentum does well: low VIX, trending market, sector dispersion
        momentum_score = (
            features.get('vix_low', 0) * 0.3 +
            features.get('market_trending', 0) * 0.3 +
            features.get('momentum_momentum', 0) * 0.4
        )
        predictions['momentum'] = momentum_score

        # Quality factor prediction
        # Quality does well: market stress, flight to quality
        quality_score = (
            features.get('vix_high', 0) * 0.3 +
            features.get('credit_spread_widening', 0) * 0.3 +
            features.get('quality_momentum', 0) * 0.4
        )
        predictions['quality'] = quality_score

        # Low-vol factor prediction
        # Low-vol does well: high/rising VIX, late cycle
        low_vol_score = (
            features.get('vix_high', 0) * 0.4 +
            features.get('vix_rising', 0) * 0.2 +
            features.get('low_vol_momentum', 0) * 0.4
        )
        predictions['low_vol'] = low_vol_score

        # Size factor prediction
        # Small caps do well: risk-on, steepening yield curve
        size_score = (
            features.get('vix_low', 0) * 0.3 +
            features.get('yield_curve_steep', 0) * 0.3 +
            features.get('size_momentum', 0) * 0.4
        )
        predictions['size'] = size_score

        self.Debug(f"Factor predictions: {predictions}")

        return predictions

    def CalculateTargetWeights(self, predictions):
        """Calculate target weights from predictions"""
        weights = {}

        # Convert predictions to tilts
        # Normalize predictions to sum to 0 (market neutral tilts)
        mean_pred = np.mean(list(predictions.values()))
        tilts = {factor: pred - mean_pred for factor, pred in predictions.items()}

        # Apply tilts with constraints
        for factor, tilt in tilts.items():
            # Scale tilt
            scaled_tilt = np.clip(tilt * self.max_tilt, -self.max_tilt, self.max_tilt)

            # Apply to base allocation
            weight = self.base_allocation + scaled_tilt

            # Constrain weights
            weight = np.clip(weight, self.min_factor_weight, self.max_factor_weight)

            weights[factor] = weight

        # Normalize to sum to 1
        total = sum(weights.values())
        if total > 0:
            weights = {factor: w / total for factor, w in weights.items()}

        self.Debug(f"Target weights: {weights}")

        return weights

    def IsHighRiskRegime(self):
        """Check for high risk regime requiring reduced exposure"""
        if not self.feature_data.IsReady:
            return False

        features = self.feature_data.GetFeatures()

        # High VIX and widening spreads
        if features.get('vix_extreme', 0) > 0:
            return True

        # Check drawdown
        spy_history = self.History(self.spy, 63, Resolution.Daily)
        if not spy_history.empty:
            prices = spy_history['close'].values
            peak = np.max(prices)
            current = prices[-1]
            drawdown = (peak - current) / peak
            if drawdown > self.max_drawdown_trigger:
                return True

        return False

    def ExecuteRebalance(self):
        """Execute rebalance to target weights"""
        portfolio_value = self.Portfolio.TotalPortfolioValue

        for factor, symbol in self.factors.items():
            target_weight = self.target_weights.get(factor, self.base_allocation)

            current_holding = self.Portfolio[symbol]
            current_weight = current_holding.HoldingsValue / portfolio_value if portfolio_value > 0 else 0

            # Check if rebalance needed
            if abs(current_weight - target_weight) > self.rebalance_threshold:
                self.SetHoldings(symbol, target_weight)
                self.Debug(f"Rebalanced {factor}: {current_weight:.1%} -> {target_weight:.1%}")

    def OnData(self, data):
        """Process daily data"""
        if self.IsWarmingUp:
            return

        # Update feature data with new prices
        self.feature_data.OnData(data)


class FactorFeatureData:
    """Track and calculate features for factor timing"""

    def __init__(self, algorithm):
        self.algorithm = algorithm

        # Price history for factor momentum
        self.factor_returns = {factor: deque(maxlen=252) for factor in algorithm.factors}
        self.spy_returns = deque(maxlen=252)
        self.vix_history = deque(maxlen=63)
        self.tlt_history = deque(maxlen=63)

        # Previous prices
        self.prev_prices = {}

        # Indicators
        self.spy_sma_50 = algorithm.SMA(algorithm.spy, 50, Resolution.Daily)
        self.spy_sma_200 = algorithm.SMA(algorithm.spy, 200, Resolution.Daily)

    @property
    def IsReady(self):
        return (len(self.spy_returns) >= 63 and
                self.spy_sma_50.IsReady and
                self.spy_sma_200.IsReady)

    def OnData(self, data):
        """Update with new data"""
        # Update factor returns
        for factor, symbol in self.algorithm.factors.items():
            if data.ContainsKey(symbol):
                current = data[symbol].Price
                if symbol in self.prev_prices and self.prev_prices[symbol] > 0:
                    ret = (current - self.prev_prices[symbol]) / self.prev_prices[symbol]
                    self.factor_returns[factor].append(ret)
                self.prev_prices[symbol] = current

        # Update SPY returns
        spy = self.algorithm.spy
        if data.ContainsKey(spy):
            current = data[spy].Price
            if spy in self.prev_prices and self.prev_prices[spy] > 0:
                ret = (current - self.prev_prices[spy]) / self.prev_prices[spy]
                self.spy_returns.append(ret)
            self.prev_prices[spy] = current

        # Update VIX history
        vix = self.algorithm.vix
        if data.ContainsKey(vix):
            self.vix_history.append(data[vix].Price)

        # Update TLT history
        tlt = self.algorithm.tlt
        if data.ContainsKey(tlt):
            self.tlt_history.append(data[tlt].Price)

    def Update(self):
        """Weekly feature update"""
        pass  # Features are updated in OnData

    def GetFeatures(self):
        """Calculate features for prediction"""
        features = {}

        # VIX features
        if len(self.vix_history) >= 21:
            vix = list(self.vix_history)
            current_vix = vix[-1]
            avg_vix = np.mean(vix)

            features['vix_low'] = 1 if current_vix < avg_vix * 0.8 else 0
            features['vix_high'] = 1 if current_vix > avg_vix * 1.2 else 0
            features['vix_extreme'] = 1 if current_vix > avg_vix * 1.5 else 0
            features['vix_rising'] = 1 if current_vix > vix[-5] else 0

        # Yield curve proxy (TLT trend)
        if len(self.tlt_history) >= 21:
            tlt = list(self.tlt_history)
            features['yield_curve_steep'] = 1 if tlt[-1] < np.mean(tlt) else 0

        # Credit spread proxy (inverse of SPY strength in down markets)
        # Simplified: high credit spread = weak SPY with high VIX
        features['credit_spread_high'] = features.get('vix_high', 0)
        features['credit_spread_widening'] = features.get('vix_rising', 0)

        # Market trending (SPY above 50 SMA)
        if self.spy_sma_50.IsReady and self.spy_sma_200.IsReady:
            spy_price = self.prev_prices.get(self.algorithm.spy, 0)
            if spy_price > 0:
                above_50 = spy_price > self.spy_sma_50.Current.Value
                above_200 = spy_price > self.spy_sma_200.Current.Value
                features['market_trending'] = 1 if above_50 and above_200 else 0

        # Factor momentum (12-1 month return)
        for factor, returns in self.factor_returns.items():
            if len(returns) >= 252:
                ret_list = list(returns)
                # 12-month return minus 1-month return
                ret_12m = np.sum(ret_list[-252:-21])
                ret_1m = np.sum(ret_list[-21:])
                momentum = ret_12m - ret_1m
                features[f'{factor}_momentum'] = np.sign(momentum)

        return features
