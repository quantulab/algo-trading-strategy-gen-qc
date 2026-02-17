"""
Feature Engineering

Extracts features for ML models from technical indicators, news, and price data.
"""

from datetime import datetime
from typing import Dict, List, Optional, TYPE_CHECKING

from AlgorithmImports import Symbol

from models.candidate import Candidate
from models.indicator import Indicator
from models.news import NewsSummary

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from indicators.technical import TechnicalIndicators


class FeatureEngineering:
    """
    Extracts and normalizes features for ML model input.

    Feature categories:
    - Technical indicators (RSI, MACD, BB, etc.)
    - Volume metrics (relative volume, volume rate)
    - Price action (percent change, gap, range)
    - News sentiment (if available)
    - Time features (hour of day, day of week)
    """

    # Feature names for model compatibility
    TECHNICAL_FEATURES = [
        "rsi_14",
        "macd_histogram",
        "bb_percent_b",
        "ema_ratio",  # ema_9 / ema_21
        "price_vs_vwap",  # price / vwap - 1
        "atr_percent",
    ]

    VOLUME_FEATURES = [
        "relative_volume",
        "float_rotation",
    ]

    PRICE_FEATURES = [
        "percent_change",
        "gap_percent",
        "range_percent",  # (high - low) / low
    ]

    NEWS_FEATURES = [
        "news_sentiment",
        "news_velocity",
        "has_catalyst",
    ]

    TIME_FEATURES = [
        "hour_sin",
        "hour_cos",
        "minutes_since_open",
    ]

    def __init__(
        self,
        algorithm: "QCAlgorithm",
        technical_indicators: Optional["TechnicalIndicators"] = None,
    ):
        """
        Initialize feature engineering.

        Args:
            algorithm: The QCAlgorithm instance
            technical_indicators: Technical indicators manager
        """
        self._algorithm = algorithm
        self._technical = technical_indicators

    def extract_features(
        self,
        candidate: Candidate,
        news: Optional[NewsSummary] = None,
        indicators: Optional[Indicator] = None,
    ) -> Dict[str, float]:
        """
        Extract features for ML model.

        Args:
            candidate: HVLF candidate
            news: News summary (optional)
            indicators: Technical indicators (optional)

        Returns:
            Dictionary of feature name -> value
        """
        features: Dict[str, float] = {}

        # Technical features
        if indicators:
            features.update(self._extract_technical_features(indicators, candidate.price))
        else:
            # Use default/neutral values
            features.update(self._get_default_technical_features())

        # Volume features
        features.update(self._extract_volume_features(candidate))

        # Price features
        features.update(self._extract_price_features(candidate))

        # News features
        features.update(self._extract_news_features(news))

        # Time features
        features.update(self._extract_time_features())

        return features

    def _extract_technical_features(
        self, indicators: Indicator, price: float
    ) -> Dict[str, float]:
        """Extract technical indicator features."""
        features = {}

        # RSI normalized to 0-1
        features["rsi_14"] = indicators.rsi_14 / 100.0

        # MACD histogram (already normalized relative to price)
        features["macd_histogram"] = indicators.macd_histogram

        # Bollinger Band %B (0-1, can exceed bounds)
        features["bb_percent_b"] = max(-0.5, min(1.5, indicators.bb_percent_b))

        # EMA ratio (trend indicator)
        if indicators.ema_21 > 0:
            features["ema_ratio"] = indicators.ema_9 / indicators.ema_21 - 1.0
        else:
            features["ema_ratio"] = 0.0

        # Price vs VWAP
        if indicators.vwap > 0:
            features["price_vs_vwap"] = price / indicators.vwap - 1.0
        else:
            features["price_vs_vwap"] = 0.0

        # ATR percent (already in decimal form)
        if price > 0 and indicators.atr_14 > 0:
            features["atr_percent"] = indicators.atr_14 / price
        else:
            features["atr_percent"] = 0.05

        return features

    def _get_default_technical_features(self) -> Dict[str, float]:
        """Get neutral default values for technical features."""
        return {
            "rsi_14": 0.5,
            "macd_histogram": 0.0,
            "bb_percent_b": 0.5,
            "ema_ratio": 0.0,
            "price_vs_vwap": 0.0,
            "atr_percent": 0.05,
        }

    def _extract_volume_features(self, candidate: Candidate) -> Dict[str, float]:
        """Extract volume-based features."""
        return {
            # Relative volume capped at 10x
            "relative_volume": min(10.0, candidate.relative_volume) / 10.0,
            # Float rotation capped at 5x
            "float_rotation": min(5.0, candidate.float_rotation) / 5.0,
        }

    def _extract_price_features(self, candidate: Candidate) -> Dict[str, float]:
        """Extract price action features."""
        features = {}

        # Percent change (capped at +/- 50%)
        features["percent_change"] = max(-0.5, min(0.5, candidate.percent_change))

        # Gap percent (capped at +/- 30%)
        gap = candidate.gap_percent if candidate.gap_percent else 0.0
        features["gap_percent"] = max(-0.3, min(0.3, gap))

        # Range percent (estimate from ATR)
        features["range_percent"] = candidate.atr_percent

        return features

    def _extract_news_features(self, news: Optional[NewsSummary]) -> Dict[str, float]:
        """Extract news-based features."""
        if news is None or news.article_count == 0:
            return {
                "news_sentiment": 0.0,
                "news_velocity": 0.0,
                "has_catalyst": 0.0,
            }

        return {
            # Sentiment already in -1 to 1 range
            "news_sentiment": news.aggregate_sentiment,
            # Velocity capped at 10 articles/hour
            "news_velocity": min(1.0, news.mention_velocity / 10.0),
            # Binary catalyst indicator
            "has_catalyst": 1.0 if (news.has_positive_catalyst or news.has_negative_catalyst) else 0.0,
        }

    def _extract_time_features(self) -> Dict[str, float]:
        """Extract time-based features."""
        import math

        current_time = self._algorithm.Time

        # Hour of day (cyclical encoding)
        hour = current_time.hour + current_time.minute / 60.0
        features = {
            "hour_sin": math.sin(2 * math.pi * hour / 24),
            "hour_cos": math.cos(2 * math.pi * hour / 24),
        }

        # Minutes since market open (9:30 AM)
        market_open_minutes = 9 * 60 + 30
        current_minutes = current_time.hour * 60 + current_time.minute
        minutes_since_open = max(0, current_minutes - market_open_minutes)

        # Normalize to 0-1 (390 minutes in trading day)
        features["minutes_since_open"] = min(1.0, minutes_since_open / 390.0)

        return features

    def get_feature_names(self) -> List[str]:
        """Get list of all feature names in order."""
        return (
            self.TECHNICAL_FEATURES
            + self.VOLUME_FEATURES
            + self.PRICE_FEATURES
            + self.NEWS_FEATURES
            + self.TIME_FEATURES
        )

    def features_to_array(self, features: Dict[str, float]) -> List[float]:
        """Convert feature dict to ordered array for model input."""
        return [features.get(name, 0.0) for name in self.get_feature_names()]


__all__ = ["FeatureEngineering"]
