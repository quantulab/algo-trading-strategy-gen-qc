"""
Confluence Scorer

Combines technical, news, and ML signals into unified confidence score.
"""

from typing import List, Optional, Tuple

from models import SignalDirection
from models.indicator import Indicator
from models.news import NewsSummary
from models.prediction import MLPrediction


class ConfluenceScorer:
    """
    Calculates confluence score from multiple signal sources.

    Weighting:
    - Technical: Baseline signal strength
    - News: Sentiment alignment
    - ML: Directional confidence

    Confluence is higher when sources agree.
    """

    def __init__(
        self,
        technical_weight: float = 0.4,
        news_weight: float = 0.3,
        ml_weight: float = 0.3,
    ):
        """
        Initialize confluence scorer.

        Args:
            technical_weight: Weight for technical signals (default 0.4)
            news_weight: Weight for news sentiment (default 0.3)
            ml_weight: Weight for ML predictions (default 0.3)
        """
        self.technical_weight = technical_weight
        self.news_weight = news_weight
        self.ml_weight = ml_weight

        # Normalize weights
        total = technical_weight + news_weight + ml_weight
        if total > 0:
            self.technical_weight /= total
            self.news_weight /= total
            self.ml_weight /= total

    def score(
        self,
        technical: Optional[Indicator],
        news: Optional[NewsSummary],
        ml: Optional[MLPrediction],
    ) -> Tuple[SignalDirection, float, List[str]]:
        """
        Calculate confluence score.

        Args:
            technical: Technical indicator values
            news: News summary
            ml: ML prediction

        Returns:
            Tuple of (direction, confidence, trigger_reasons)
        """
        trigger_reasons: List[str] = []

        # Calculate individual scores (-1 to 1 scale)
        technical_score = self._score_technical(technical)
        news_score = self._score_news(news) if news else 0.0
        ml_score = self._score_ml(ml) if ml else 0.0

        # Track available sources
        sources_available = 0
        active_weights = []

        if technical:
            sources_available += 1
            active_weights.append(("technical", self.technical_weight, technical_score))

        if news and news.article_count > 0:
            sources_available += 1
            active_weights.append(("news", self.news_weight, news_score))

        if ml:
            sources_available += 1
            active_weights.append(("ml", self.ml_weight, ml_score))

        if sources_available == 0:
            return SignalDirection.HOLD, 0.0, ["No signal sources available"]

        # Renormalize weights for available sources
        total_weight = sum(w for _, w, _ in active_weights)
        if total_weight == 0:
            return SignalDirection.HOLD, 0.0, ["Zero weight"]

        # Calculate weighted score
        weighted_score = sum(
            (w / total_weight) * s for _, w, s in active_weights
        )

        # Determine direction
        if weighted_score > 0.15:
            direction = SignalDirection.BUY
        elif weighted_score < -0.15:
            direction = SignalDirection.SELL
        else:
            direction = SignalDirection.HOLD

        # Calculate confidence (0 to 1)
        base_confidence = abs(weighted_score)

        # Boost confidence for source agreement
        agreement_boost = self._calculate_agreement_boost(active_weights, direction)
        confidence = min(1.0, base_confidence + agreement_boost)

        # Generate trigger reasons
        trigger_reasons = self._generate_reasons(
            technical, technical_score,
            news, news_score,
            ml, ml_score,
            direction,
        )

        return direction, confidence, trigger_reasons

    def _score_technical(self, indicators: Optional[Indicator]) -> float:
        """
        Score technical indicators.

        Returns: -1.0 (bearish) to 1.0 (bullish)
        """
        if not indicators:
            return 0.0

        score = 0.0
        factors = 0

        # RSI
        if indicators.rsi_14 < 30:
            score += 0.5  # Oversold = bullish
            factors += 1
        elif indicators.rsi_14 > 70:
            score -= 0.5  # Overbought = bearish
            factors += 1
        else:
            # Neutral zone, slight momentum bias
            score += (indicators.rsi_14 - 50) / 100
            factors += 1

        # MACD
        if indicators.macd_histogram > 0:
            score += min(0.5, indicators.macd_histogram * 10)
        else:
            score += max(-0.5, indicators.macd_histogram * 10)
        factors += 1

        # Bollinger Band position
        if indicators.bb_percent_b < 0.2:
            score += 0.3  # Near lower band = bullish
        elif indicators.bb_percent_b > 0.8:
            score -= 0.3  # Near upper band = bearish
        factors += 1

        # EMA trend
        if indicators.ema_9 > indicators.ema_21:
            score += 0.3  # Bullish trend
        else:
            score -= 0.3  # Bearish trend
        factors += 1

        # Normalize to -1 to 1
        if factors > 0:
            score = score / factors
            score = max(-1.0, min(1.0, score * 2))

        return score

    def _score_news(self, news: Optional[NewsSummary]) -> float:
        """
        Score news sentiment.

        Returns: -1.0 (bearish) to 1.0 (bullish)
        """
        if not news or news.article_count == 0:
            return 0.0

        score = news.aggregate_sentiment

        # Boost for catalysts
        if news.has_positive_catalyst:
            score = min(1.0, score + 0.3)
        if news.has_negative_catalyst:
            score = max(-1.0, score - 0.3)

        return score

    def _score_ml(self, ml: Optional[MLPrediction]) -> float:
        """
        Score ML prediction.

        Returns: -1.0 (bearish) to 1.0 (bullish)
        """
        if not ml:
            return 0.0

        # Convert direction and probability to score
        if ml.direction == "up":
            score = ml.probability
        elif ml.direction == "down":
            score = -ml.probability
        else:
            score = 0.0

        return score

    def _calculate_agreement_boost(
        self,
        weights: List[Tuple[str, float, float]],
        direction: SignalDirection,
    ) -> float:
        """
        Calculate confidence boost based on source agreement.
        """
        if len(weights) < 2:
            return 0.0

        # Check how many sources agree with direction
        agreeing = 0
        for _, _, score in weights:
            if direction == SignalDirection.BUY and score > 0:
                agreeing += 1
            elif direction == SignalDirection.SELL and score < 0:
                agreeing += 1

        agreement_ratio = agreeing / len(weights)

        # Boost based on agreement
        if agreement_ratio >= 0.9:
            return 0.15
        elif agreement_ratio >= 0.66:
            return 0.10
        elif agreement_ratio >= 0.5:
            return 0.05
        return 0.0

    def _generate_reasons(
        self,
        technical: Optional[Indicator],
        technical_score: float,
        news: Optional[NewsSummary],
        news_score: float,
        ml: Optional[MLPrediction],
        ml_score: float,
        direction: SignalDirection,
    ) -> List[str]:
        """Generate human-readable trigger reasons."""
        reasons = []

        if technical:
            if technical_score > 0.3:
                reasons.append("Technical bullish")
                if technical.rsi_14 < 35:
                    reasons.append("RSI oversold")
                if technical.is_macd_bullish:
                    reasons.append("MACD bullish")
            elif technical_score < -0.3:
                reasons.append("Technical bearish")
                if technical.rsi_14 > 65:
                    reasons.append("RSI overbought")
                if technical.is_macd_bearish:
                    reasons.append("MACD bearish")

        if news and news.article_count > 0:
            if news_score > 0.3:
                reasons.append(f"News bullish ({news.article_count} articles)")
                if news.has_positive_catalyst:
                    reasons.append("Positive catalyst")
            elif news_score < -0.3:
                reasons.append(f"News bearish ({news.article_count} articles)")
                if news.has_negative_catalyst:
                    reasons.append("Negative catalyst")

        if ml:
            if ml.is_high_confidence:
                reasons.append(f"ML {ml.direction} ({ml.probability:.0%})")

        if not reasons:
            reasons.append(f"Weak {direction.value} signal")

        return reasons


__all__ = ["ConfluenceScorer"]
