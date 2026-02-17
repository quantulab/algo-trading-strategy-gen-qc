# LSTM Price Direction Prediction Strategy
# Deep learning for price direction prediction using LSTM networks
#
# Prerequisites:
# - Sufficient training data (5+ years)
# - GPU recommended for training
# - Feature engineering complete (technical indicators)
#
# Entry: Model predicts direction with >60% confidence
# Exit: Model reversal, triple barrier hit, or time exit

from AlgorithmImports import *
from collections import deque
import numpy as np


class LSTMPricePredictionStrategy(QCAlgorithm):
    """
    LSTM Price Direction Prediction Strategy

    Uses Long Short-Term Memory neural networks to predict price direction
    based on historical price patterns and technical features. Implements
    triple barrier labeling and confidence-weighted position sizing.

    Note: In production, the LSTM model would be trained offline and loaded.
    This implementation uses a simplified signal generation approach that
    mimics LSTM-style pattern recognition.
    """

    def Initialize(self):
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2024, 1, 1)
        self.SetCash(100000)

        # Add liquid symbols for trading
        self.Symbols = [
            self.AddEquity("SPY", Resolution.Daily).Symbol,
            self.AddEquity("QQQ", Resolution.Daily).Symbol,
            self.AddEquity("IWM", Resolution.Daily).Symbol,
        ]

        # Strategy parameters
        self.sequence_length = 60            # 60 days input sequence
        self.confidence_threshold = 0.60     # 60% min confidence
        self.max_holding_days = 10           # Triple barrier time
        self.profit_barrier = 0.02           # 2% profit target
        self.loss_barrier = 0.02             # 2% stop loss

        # Position management
        self.max_position_pct = 0.05         # 5% max per position
        self.max_daily_trades = 3

        # Track data and positions
        self.Symbol_data = {}
        self.active_positions = {}
        self.daily_trades = 0

        # Warm-up for indicators
        self.SetWarmUp(timedelta(days=100))

        # Initialize symbol data
        for symbol in self.Symbols:
            self.Symbol_data[symbol] = LSTMSymbolData(self, symbol)

        # Schedule daily prediction
        self.Schedule.On(
            self.DateRules.EveryDay("SPY"),
            self.TimeRules.AfterMarketOpen("SPY", 30),
            self.GeneratePredictions
        )

        # Reset daily trade counter
        self.Schedule.On(
            self.DateRules.EveryDay("SPY"),
            self.TimeRules.AfterMarketOpen("SPY", 1),
            self.ResetDailyCounter
        )

    def ResetDailyCounter(self):
        """Reset daily trade counter"""
        self.daily_trades = 0

    def GeneratePredictions(self):
        """Generate predictions using LSTM-style features"""
        if self.IsWarmingUp:
            return

        for symbol in self.Symbols:
            if symbol in self.active_positions:
                continue

            if self.daily_trades >= self.max_daily_trades:
                break

            symbol_data = self.Symbol_data[symbol]
            if not symbol_data.IsReady:
                continue

            # Generate prediction (simulated LSTM output)
            prediction, confidence = symbol_data.GetPrediction()

            self.Debug(f"{symbol}: Prediction={prediction}, Confidence={confidence:.2%}")

            # Check confidence threshold
            if confidence >= self.confidence_threshold:
                self.EnterPosition(symbol, prediction, confidence)

    def EnterPosition(self, symbol, prediction, confidence):
        """Enter position based on prediction"""
        current_price = self.Securities[symbol].Price

        # Calculate position size (confidence-weighted)
        portfolio_value = self.Portfolio.TotalPortfolioValue
        base_position = portfolio_value * self.max_position_pct
        position_value = base_position * confidence  # Scale by confidence

        shares = int(position_value / current_price)
        if shares < 1:
            return

        # Enter position
        if prediction == 1:  # Long
            self.MarketOrder(symbol, shares)
        elif prediction == -1:  # Short
            if self.Securities[symbol].Shortable:
                self.MarketOrder(symbol, -shares)
            else:
                return

        # Track position with triple barrier
        self.active_positions[symbol] = {
            'entry_price': current_price,
            'direction': prediction,
            'shares': shares,
            'entry_date': self.Time,
            'upper_barrier': current_price * (1 + self.profit_barrier),
            'lower_barrier': current_price * (1 - self.loss_barrier),
        }

        self.daily_trades += 1
        self.Debug(f"Entered {symbol}: {'LONG' if prediction == 1 else 'SHORT'} "
                   f"{shares} shares @ ${current_price:.2f}, Confidence: {confidence:.1%}")

    def OnData(self, data):
        """Process daily data"""
        if self.IsWarmingUp:
            return

        # Update symbol data
        for symbol, symbol_data in self.Symbol_data.items():
            if data.ContainsKey(symbol):
                bar = data[symbol]
                symbol_data.Update(bar)

        # Manage positions
        self.ManagePositions(data)

    def ManagePositions(self, data):
        """Manage positions with triple barrier"""
        positions_to_close = []

        for symbol, position in self.active_positions.items():
            if not data.ContainsKey(symbol):
                continue

            current_price = data[symbol].Price
            entry_price = position['entry_price']
            direction = position['direction']
            entry_date = position['entry_date']

            # Check time barrier
            days_held = (self.Time - entry_date).days
            if days_held >= self.max_holding_days:
                positions_to_close.append((symbol, "Time barrier"))
                continue

            # Check price barriers (adjusted for direction)
            if direction == 1:  # Long position
                if current_price >= position['upper_barrier']:
                    positions_to_close.append((symbol, "Profit barrier (long)"))
                elif current_price <= position['lower_barrier']:
                    positions_to_close.append((symbol, "Loss barrier (long)"))
            else:  # Short position
                if current_price <= entry_price * (1 - self.profit_barrier):
                    positions_to_close.append((symbol, "Profit barrier (short)"))
                elif current_price >= entry_price * (1 + self.loss_barrier):
                    positions_to_close.append((symbol, "Loss barrier (short)"))

            # Check for prediction reversal
            if symbol in self.Symbol_data:
                symbol_data = self.Symbol_data[symbol]
                if symbol_data.IsReady:
                    new_prediction, confidence = symbol_data.GetPrediction()
                    if new_prediction != 0 and new_prediction != direction and confidence > 0.55:
                        positions_to_close.append((symbol, "Prediction reversal"))

        # Close positions
        for symbol, reason in positions_to_close:
            self.ClosePosition(symbol, reason)

    def ClosePosition(self, symbol, reason):
        """Close a position"""
        if symbol in self.active_positions:
            entry_price = self.active_positions[symbol]['entry_price']
            current_price = self.Securities[symbol].Price
            pnl_pct = (current_price - entry_price) / entry_price

            self.Liquidate(symbol)
            del self.active_positions[symbol]
            self.Debug(f"Closed {symbol}: {reason}, P&L: {pnl_pct:.2%}")


class LSTMSymbolData:
    """
    Track features and generate predictions for a symbol.

    In production, this would load a trained LSTM model.
    Here we simulate the model using technical features.
    """

    def __init__(self, algorithm, symbol):
        self.algorithm = algorithm
        self.Symbol = symbol

        # Feature storage (simulating LSTM sequence input)
        self.sequence_length = 60
        self.returns = deque(maxlen=self.sequence_length)
        self.log_returns = deque(maxlen=self.sequence_length)

        # Technical indicators (LSTM features)
        self.rsi = algorithm.RSI(symbol, 14, Resolution.Daily)
        self.macd = algorithm.MACD(symbol, 12, 26, 9, Resolution.Daily)
        self.bb = algorithm.BB(symbol, 20, 2, Resolution.Daily)
        self.atr = algorithm.ATR(symbol, 14, Resolution.Daily)
        self.sma_20 = algorithm.SMA(symbol, 20, Resolution.Daily)
        self.sma_50 = algorithm.SMA(symbol, 50, Resolution.Daily)

        # Track prices
        self.previous_close = None

        # Rolling momentum features
        self.momentum_1d = deque(maxlen=self.sequence_length)
        self.momentum_5d = deque(maxlen=self.sequence_length)
        self.momentum_10d = deque(maxlen=self.sequence_length)

        # Price history for momentum
        self.close_history = deque(maxlen=30)

    @property
    def IsReady(self):
        return (len(self.returns) >= self.sequence_length and
                self.rsi.IsReady and
                self.macd.IsReady and
                self.bb.IsReady)

    def Update(self, bar):
        """Update features with new data"""
        current_close = bar.Close

        # Calculate returns
        if self.previous_close is not None and self.previous_close > 0:
            ret = (current_close - self.previous_close) / self.previous_close
            log_ret = np.log(current_close / self.previous_close)
            self.returns.append(ret)
            self.log_returns.append(log_ret)

        # Update price history
        self.close_history.append(current_close)

        # Calculate momentum features
        if len(self.close_history) >= 10:
            closes = list(self.close_history)
            self.momentum_1d.append((closes[-1] / closes[-2] - 1) if len(closes) >= 2 else 0)
            self.momentum_5d.append((closes[-1] / closes[-5] - 1) if len(closes) >= 5 else 0)
            self.momentum_10d.append((closes[-1] / closes[-10] - 1) if len(closes) >= 10 else 0)

        self.previous_close = current_close

    def GetPrediction(self):
        """
        Generate prediction using feature analysis.

        In production, this would run the LSTM model inference.
        Here we use a simplified rule-based system that mimics
        the patterns an LSTM would learn.
        """
        if not self.IsReady:
            return 0, 0.0

        # Feature extraction (z-score normalized)
        features = self.ExtractFeatures()

        # Simplified prediction logic (mimicking LSTM)
        signal_strength = self.CalculateSignalStrength(features)

        # Convert to prediction (-1, 0, 1) and confidence
        if signal_strength > 0.2:
            prediction = 1
            confidence = min(0.5 + signal_strength, 0.85)
        elif signal_strength < -0.2:
            prediction = -1
            confidence = min(0.5 + abs(signal_strength), 0.85)
        else:
            prediction = 0
            confidence = 0.5

        return prediction, confidence

    def ExtractFeatures(self):
        """Extract normalized features for prediction"""
        features = {}

        # RSI feature (normalized to -1, 1)
        rsi = self.rsi.Current.Value
        features['rsi'] = (rsi - 50) / 50

        # MACD signal (sign of histogram)
        macd_histogram = self.macd.Histogram.Current.Value
        macd_signal = self.macd.Signal.Current.Value
        features['macd_hist'] = np.sign(macd_histogram)
        features['macd_cross'] = 1 if self.macd.Current.Value > macd_signal else -1

        # Bollinger Band position
        current_price = self.close_history[-1] if self.close_history else 0
        bb_upper = self.bb.UpperBand.Current.Value
        bb_lower = self.bb.LowerBand.Current.Value
        bb_middle = self.bb.MiddleBand.Current.Value

        if bb_upper - bb_lower > 0:
            bb_pct = (current_price - bb_lower) / (bb_upper - bb_lower)
            features['bb_pct'] = (bb_pct - 0.5) * 2  # Normalize to -1, 1
        else:
            features['bb_pct'] = 0

        # Trend (price vs MAs)
        if self.sma_20.IsReady and self.sma_50.IsReady:
            features['above_sma20'] = 1 if current_price > self.sma_20.Current.Value else -1
            features['above_sma50'] = 1 if current_price > self.sma_50.Current.Value else -1
            features['ma_trend'] = 1 if self.sma_20.Current.Value > self.sma_50.Current.Value else -1

        # Recent momentum
        if len(self.momentum_5d) > 0:
            features['momentum_5d'] = np.sign(self.momentum_5d[-1])
        if len(self.momentum_10d) > 0:
            features['momentum_10d'] = np.sign(self.momentum_10d[-1])

        # Volatility regime
        if len(self.returns) >= 20:
            recent_vol = np.std(list(self.returns)[-20:]) * np.sqrt(252)
            features['vol_regime'] = -1 if recent_vol > 0.25 else 1  # Prefer low vol

        return features

    def CalculateSignalStrength(self, features):
        """
        Calculate signal strength from features.

        This simulates the output layer of an LSTM model.
        Weights would be learned during training.
        """
        weights = {
            'rsi': -0.15,           # Contrarian RSI signal
            'macd_hist': 0.20,      # MACD histogram direction
            'macd_cross': 0.15,     # MACD crossover
            'bb_pct': -0.15,        # Mean reversion from bands
            'above_sma20': 0.10,    # Short-term trend
            'above_sma50': 0.10,    # Medium-term trend
            'ma_trend': 0.15,       # MA crossover trend
            'momentum_5d': 0.10,    # Recent momentum
            'momentum_10d': 0.10,   # Longer momentum
            'vol_regime': 0.05,     # Volatility preference
        }

        signal = 0
        for feature_name, weight in weights.items():
            if feature_name in features:
                signal += features[feature_name] * weight

        return signal
