# ML-Based Trading Strategies
#
# Machine learning strategies using deep learning and gradient boosting
#
# - lstm_price_prediction: LSTM neural network for price direction prediction
# - xgboost_factor_timing: XGBoost for factor timing and allocation

from .lstm_price_prediction import LSTMPricePredictionStrategy
from .xgboost_factor_timing import XGBoostFactorTimingStrategy

__all__ = [
    'LSTMPricePredictionStrategy',
    'XGBoostFactorTimingStrategy',
]
