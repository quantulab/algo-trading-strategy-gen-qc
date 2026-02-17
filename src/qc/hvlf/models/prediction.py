"""
ML Prediction Model

Data model for ML model predictions.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict

from AlgorithmImports import Symbol


@dataclass
class MLPrediction:
    """Machine learning model prediction."""

    symbol: Symbol
    model_id: str  # "xgboost_1h", "lightgbm_4h"
    model_version: str  # "v1.2.0"

    # Predictions
    direction: str  # "up", "down", "neutral"
    probability: float  # 0.0 to 1.0 (confidence)
    magnitude_estimate: float  # Expected % move
    horizon_minutes: int  # 60 or 240

    # Metadata
    predicted_at: datetime = field(default_factory=datetime.utcnow)
    features_used: int = 0
    feature_importance: Dict[str, float] = field(default_factory=dict)

    @property
    def is_high_confidence(self) -> bool:
        """Prediction exceeds confidence threshold (70%)."""
        return self.probability >= 0.70

    @property
    def is_bullish(self) -> bool:
        """Prediction direction is up."""
        return self.direction == "up"

    @property
    def is_bearish(self) -> bool:
        """Prediction direction is down."""
        return self.direction == "down"

    @property
    def is_neutral(self) -> bool:
        """Prediction direction is neutral."""
        return self.direction == "neutral"

    @property
    def confidence_label(self) -> str:
        """Get confidence level label."""
        if self.probability >= 0.85:
            return "very_high"
        elif self.probability >= 0.70:
            return "high"
        elif self.probability >= 0.55:
            return "moderate"
        return "low"

    def get_top_features(self, n: int = 5) -> Dict[str, float]:
        """Get top N contributing features."""
        sorted_features = sorted(
            self.feature_importance.items(),
            key=lambda x: abs(x[1]),
            reverse=True
        )
        return dict(sorted_features[:n])


__all__ = ["MLPrediction"]
