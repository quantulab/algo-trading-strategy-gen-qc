"""
ML Predictor

Loads and runs ML models for price direction prediction.
"""

import pickle
from datetime import datetime
from typing import Dict, List, Optional, TYPE_CHECKING

from AlgorithmImports import Symbol

from models.candidate import Candidate
from models.indicator import Indicator
from models.news import NewsSummary
from models.prediction import MLPrediction
from ml.features import FeatureEngineering

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from indicators.technical import TechnicalIndicators


class MLPredictor:
    """
    ML-based price direction predictor.

    Supports:
    - 1-hour and 4-hour prediction horizons
    - XGBoost/LightGBM models loaded from ObjectStore
    - Graceful fallback when models unavailable
    """

    MODEL_KEYS = {
        60: "hvlf_model_1h.pkl",
        240: "hvlf_model_4h.pkl",
    }

    def __init__(
        self,
        algorithm: "QCAlgorithm",
        technical_indicators: Optional["TechnicalIndicators"] = None,
    ):
        """
        Initialize the ML predictor.

        Args:
            algorithm: The QCAlgorithm instance
            technical_indicators: Technical indicators manager
        """
        self._algorithm = algorithm
        self._feature_engineering = FeatureEngineering(algorithm, technical_indicators)

        # Model storage
        self._models: Dict[int, object] = {}
        self._model_versions: Dict[int, str] = {}

        # Tracking
        self._is_available = False
        self._prediction_count = 0
        self._prediction_log: List[Dict] = []

        # Try to load models
        self._load_models()

    def _load_models(self) -> None:
        """Load ML models from ObjectStore."""
        for horizon, key in self.MODEL_KEYS.items():
            try:
                if self._algorithm.ObjectStore.ContainsKey(key):
                    model_bytes = self._algorithm.ObjectStore.ReadBytes(key)
                    self._models[horizon] = pickle.loads(model_bytes)
                    self._model_versions[horizon] = "v1.0.0"
                    self._algorithm.Debug(f"Loaded ML model: {key}")
                else:
                    self._algorithm.Debug(f"ML model not found: {key}")
            except Exception as e:
                self._algorithm.Debug(f"Failed to load ML model {key}: {e}")

        self._is_available = len(self._models) > 0

    @property
    def is_available(self) -> bool:
        """Check if ML model is loaded and ready."""
        return self._is_available

    def predict(
        self,
        candidate: Candidate,
        horizon: int = 60,
        news: Optional[NewsSummary] = None,
        indicators: Optional[Indicator] = None,
    ) -> Optional[MLPrediction]:
        """
        Generate ML prediction for candidate.

        Args:
            candidate: HVLF candidate
            horizon: Prediction horizon in minutes (60 or 240)
            news: News summary (optional)
            indicators: Technical indicators (optional)

        Returns:
            ML prediction or None if model unavailable
        """
        if horizon not in self._models:
            return self._create_fallback_prediction(candidate, horizon)

        model = self._models[horizon]

        try:
            # Extract features
            features = self._feature_engineering.extract_features(
                candidate, news, indicators
            )
            feature_array = self._feature_engineering.features_to_array(features)

            # Make prediction
            # Assumes model has predict_proba method (sklearn interface)
            if hasattr(model, "predict_proba"):
                proba = model.predict_proba([feature_array])[0]
                # Assume classes are [down, neutral, up] or [down, up]
                if len(proba) == 3:
                    direction_idx = proba.argmax()
                    directions = ["down", "neutral", "up"]
                    direction = directions[direction_idx]
                    probability = proba[direction_idx]
                else:
                    # Binary classification
                    direction = "up" if proba[1] > 0.5 else "down"
                    probability = max(proba)
            elif hasattr(model, "predict"):
                # Simple predict
                pred = model.predict([feature_array])[0]
                direction = "up" if pred > 0 else "down"
                probability = 0.6  # Default confidence
            else:
                return self._create_fallback_prediction(candidate, horizon)

            # Estimate magnitude (simplified)
            magnitude_estimate = abs(candidate.atr_percent) * probability

            # Get feature importance if available
            feature_importance = {}
            if hasattr(model, "feature_importances_"):
                feature_names = self._feature_engineering.get_feature_names()
                importances = model.feature_importances_
                feature_importance = dict(zip(feature_names, importances))

            prediction = MLPrediction(
                symbol=candidate.symbol,
                model_id=f"model_{horizon}m",
                model_version=self._model_versions.get(horizon, "unknown"),
                direction=direction,
                probability=probability,
                magnitude_estimate=magnitude_estimate,
                horizon_minutes=horizon,
                predicted_at=self._algorithm.Time,
                features_used=len(features),
                feature_importance=feature_importance,
            )

            # Log prediction
            self._log_prediction(prediction, candidate)

            return prediction

        except Exception as e:
            self._algorithm.Debug(f"ML prediction failed: {e}")
            return self._create_fallback_prediction(candidate, horizon)

    def _create_fallback_prediction(
        self, candidate: Candidate, horizon: int
    ) -> MLPrediction:
        """
        Create a fallback prediction based on technical signals.

        Used when ML model is unavailable.
        """
        # Simple heuristic based on percent change and relative volume
        if candidate.percent_change > 0.02 and candidate.relative_volume > 2.0:
            direction = "up"
            probability = min(0.65, 0.5 + candidate.percent_change)
        elif candidate.percent_change < -0.02 and candidate.relative_volume > 2.0:
            direction = "down"
            probability = min(0.65, 0.5 + abs(candidate.percent_change))
        else:
            direction = "neutral"
            probability = 0.5

        return MLPrediction(
            symbol=candidate.symbol,
            model_id="fallback_technical",
            model_version="v0.0.0",
            direction=direction,
            probability=probability,
            magnitude_estimate=candidate.atr_percent * 0.5,
            horizon_minutes=horizon,
            predicted_at=self._algorithm.Time,
            features_used=2,  # percent_change and relative_volume
            feature_importance={
                "percent_change": 0.6,
                "relative_volume": 0.4,
            },
        )

    def _log_prediction(self, prediction: MLPrediction, candidate: Candidate) -> None:
        """Log prediction for tracking."""
        self._prediction_count += 1

        log_entry = {
            "time": self._algorithm.Time.isoformat(),
            "symbol": str(candidate.symbol),
            "direction": prediction.direction,
            "probability": prediction.probability,
            "horizon": prediction.horizon_minutes,
            "price_at_prediction": candidate.price,
        }

        self._prediction_log.append(log_entry)

        # Keep log bounded
        if len(self._prediction_log) > 1000:
            self._prediction_log = self._prediction_log[-500:]

        # Debug log for high confidence predictions
        if prediction.is_high_confidence:
            self._algorithm.Debug(
                f"ML Prediction: {candidate.symbol} -> {prediction.direction} "
                f"({prediction.probability:.1%}) @ {prediction.horizon_minutes}m"
            )

    def get_prediction_stats(self) -> Dict:
        """Get prediction statistics."""
        if not self._prediction_log:
            return {"count": 0}

        directions = [p["direction"] for p in self._prediction_log]
        return {
            "count": len(self._prediction_log),
            "up_pct": directions.count("up") / len(directions),
            "down_pct": directions.count("down") / len(directions),
            "neutral_pct": directions.count("neutral") / len(directions),
        }


__all__ = ["MLPredictor"]
