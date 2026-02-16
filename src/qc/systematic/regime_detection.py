# region imports
from AlgorithmImports import *
from datetime import timedelta
from collections import deque
import numpy as np
# endregion


class RegimeDetectionStrategy(QCAlgorithm):
    """
    Market Regime Detection and Adaptation Strategy

    Based on: Advances in Financial ML (de Prado) + ML for Algo Trading (Jansen)

    Strategy Logic:
    - Detects 4 market regimes: bullish trending, bearish trending, mean-reverting, crisis
    - Uses volatility percentile, momentum, and correlation for regime classification
    - Adapts strategy allocation based on detected regime
    - Requires 70%+ confidence for regime call

    Regime Allocations:
    - Bullish: 60% trend following, 30% momentum, 10% cash
    - Bearish: 40% short bias, 40% defensive, 20% cash
    - Mean-reverting: 50% mean reversion, 30% premium selling, 20% cash
    - Crisis: 20% hedges, 30% defensive, 50% cash
    """

    def Initialize(self):
        # Basic setup
        self.SetStartDate(2015, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Regime detection parameters
        self.lookback_short = 21  # 1 month
        self.lookback_medium = 63  # 3 months
        self.lookback_long = 252  # 1 year
        self.regime_confidence_threshold = 0.70
        self.regime_smoothing_days = 3

        # Risk parameters
        self.max_drawdown_override = 0.15  # Shift to crisis if DD > 15%

        # Add market indicators
        self.spy = self.AddEquity("SPY", Resolution.DAILY).symbol
        self.vix = self.add_data(CBOE, "VIX", Resolution.DAILY).symbol

        # Trend following assets
        self.trend_assets = ["SPY", "QQQ", "IWM"]
        # Defensive assets
        self.defensive_assets = ["TLT", "IEF", "GLD"]
        # Mean reversion assets
        self.mr_assets = ["XLF", "XLE", "XLU"]

        # Add all assets
        self.all_symbols = {}
        for ticker in self.trend_assets + self.defensive_assets + self.mr_assets:
            if ticker != "SPY":  # Already added
                security = self.AddEquity(ticker, Resolution.DAILY)
                self.all_symbols[ticker] = security.symbol

        self.all_symbols["SPY"] = self.spy

        # Indicators
        self.spy_sma_short = self.sma(self.spy, self.lookback_short, Resolution.DAILY)
        self.spy_sma_medium = self.sma(self.spy, self.lookback_medium, Resolution.DAILY)
        self.spy_sma_long = self.sma(self.spy, self.lookback_long, Resolution.DAILY)
        self.spy_roc = self.roc(self.spy, self.lookback_medium, Resolution.DAILY)

        # Regime tracking
        self.current_regime = "unknown"
        self.regime_history = deque(maxlen=self.regime_smoothing_days)
        self.Portfolio_high = self.Portfolio.total_portfolio_value

        # Volatility history for percentile
        self.volatility_history = deque(maxlen=252)

        # Warmup
        self.SetWarmUp(self.lookback_long + 10, Resolution.DAILY)

        # Schedule regime check
        self.Schedule.on(
            self.DateRules.every_day(),
            self.TimeRules.after_market_open("SPY", 30),
            self.update_regime
        )

        # Weekly rebalance
        self.Schedule.on(
            self.DateRules.every(DayOfWeek.MONDAY),
            self.TimeRules.after_market_open("SPY", 60),
            self.rebalance_portfolio
        )

    def update_regime(self):
        """Detect and update market regime."""
        if self.IsWarmingUp:
            return

        # Check drawdown override
        current_value = self.Portfolio.total_portfolio_value
        if current_value > self.Portfolio_high:
            self.Portfolio_high = current_value

        drawdown = (self.Portfolio_high - current_value) / self.Portfolio_high
        if drawdown > self.max_drawdown_override:
            self.current_regime = "crisis"
            self.Log(f"REGIME: Crisis (Drawdown Override: {drawdown:.2%})")
            return

        # Calculate regime signals
        regime_scores = self.calculate_regime_scores()

        # Get highest confidence regime
        max_regime = max(regime_scores, key=regime_scores.get)
        max_confidence = regime_scores[max_regime]

        # Apply smoothing
        self.regime_history.append(max_regime)

        if len(self.regime_history) >= self.regime_smoothing_days:
            # Most common regime in recent history
            from collections import Counter
            regime_counts = Counter(self.regime_history)
            smoothed_regime = regime_counts.most_common(1)[0][0]

            if max_confidence >= self.regime_confidence_threshold:
                if smoothed_regime != self.current_regime:
                    self.Log(f"REGIME CHANGE: {self.current_regime} -> {smoothed_regime} (Confidence: {max_confidence:.2%})")
                    self.current_regime = smoothed_regime

    def calculate_regime_scores(self):
        """Calculate confidence scores for each regime."""
        scores = {
            "bullish_trending": 0.0,
            "bearish_trending": 0.0,
            "mean_reverting": 0.0,
            "crisis": 0.0
        }

        # Get current values
        price = self.Securities[self.spy].price
        sma_short = self.spy_sma_short.current.value
        sma_medium = self.spy_sma_medium.current.value
        sma_long = self.spy_sma_long.current.value
        momentum = self.spy_roc.current.value

        # Get VIX for volatility regime
        vix_value = 20  # Default
        if self.Securities.contains_key(self.vix):
            vix_value = self.Securities[self.vix].price

        # Calculate recent volatility
        history = self.History(self.spy, 21, Resolution.DAILY)
        if not history.empty:
            returns = history['close'].pct_change().dropna()
            current_vol = returns.std() * np.sqrt(252) * 100
            self.volatility_history.append(current_vol)

        # Volatility percentile
        vol_percentile = 0.5
        if len(self.volatility_history) > 50:
            vol_array = np.array(self.volatility_history)
            vol_percentile = np.sum(vol_array < current_vol) / len(vol_array)

        # ---- BULLISH TRENDING ----
        bullish_signals = 0
        if price > sma_short > sma_medium > sma_long:  # All MAs aligned up
            bullish_signals += 3
        elif price > sma_medium > sma_long:
            bullish_signals += 2
        elif price > sma_long:
            bullish_signals += 1

        if momentum > 0:
            bullish_signals += 1
        if momentum > 0.10:  # 10%+ momentum
            bullish_signals += 1

        if vol_percentile < 0.6:  # Low to medium volatility
            bullish_signals += 1

        scores["bullish_trending"] = min(bullish_signals / 7, 1.0)

        # ---- BEARISH TRENDING ----
        bearish_signals = 0
        if price < sma_short < sma_medium < sma_long:  # All MAs aligned down
            bearish_signals += 3
        elif price < sma_medium < sma_long:
            bearish_signals += 2
        elif price < sma_long:
            bearish_signals += 1

        if momentum < 0:
            bearish_signals += 1
        if momentum < -0.10:
            bearish_signals += 1

        if vol_percentile > 0.5:  # Rising volatility
            bearish_signals += 1

        scores["bearish_trending"] = min(bearish_signals / 7, 1.0)

        # ---- MEAN REVERTING ----
        mr_signals = 0
        # Price oscillating around MAs
        if abs(price - sma_medium) / sma_medium < 0.03:  # Within 3%
            mr_signals += 2

        if abs(momentum) < 0.05:  # Low momentum
            mr_signals += 2

        if vol_percentile < 0.4:  # Low volatility
            mr_signals += 2

        if vix_value < 20:  # Low VIX
            mr_signals += 1

        scores["mean_reverting"] = min(mr_signals / 7, 1.0)

        # ---- CRISIS ----
        crisis_signals = 0
        if vix_value > 30:
            crisis_signals += 2
        if vix_value > 40:
            crisis_signals += 2

        if momentum < -0.15:  # Severe negative momentum
            crisis_signals += 2

        if vol_percentile > 0.8:  # Very high volatility
            crisis_signals += 2

        if price < sma_long * 0.9:  # Price 10%+ below 200 SMA
            crisis_signals += 1

        scores["crisis"] = min(crisis_signals / 9, 1.0)

        return scores

    def rebalance_portfolio(self):
        """Rebalance based on current regime."""
        if self.IsWarmingUp or self.current_regime == "unknown":
            return

        allocations = self.get_regime_allocations()

        self.Log(f"REBALANCE: Regime={self.current_regime}")

        # Execute allocations
        for ticker, weight in allocations.items():
            if ticker in self.all_symbols:
                symbol = self.all_symbols[ticker]
                self.set_holdings(symbol, weight)

    def get_regime_allocations(self):
        """Get target allocations based on regime."""

        if self.current_regime == "bullish_trending":
            return {
                "SPY": 0.30,
                "QQQ": 0.20,
                "IWM": 0.10,
                "TLT": 0.05,
                "GLD": 0.05,
                # 30% cash
            }

        elif self.current_regime == "bearish_trending":
            return {
                "SPY": -0.15,  # Short
                "TLT": 0.25,
                "IEF": 0.15,
                "GLD": 0.15,
                # 30% cash/short
            }

        elif self.current_regime == "mean_reverting":
            return {
                "XLF": 0.15,
                "XLE": 0.15,
                "XLU": 0.15,
                "TLT": 0.10,
                "GLD": 0.10,
                # 35% cash
            }

        elif self.current_regime == "crisis":
            return {
                "TLT": 0.20,
                "GLD": 0.15,
                "IEF": 0.10,
                # 55% cash
            }

        return {}  # Unknown regime - stay in cash

    def OnData(self, data):
        """Process incoming data."""
        pass
