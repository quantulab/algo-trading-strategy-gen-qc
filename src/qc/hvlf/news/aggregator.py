"""
News Aggregator

Aggregates news from multiple sources and provides sentiment summaries.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, TYPE_CHECKING
import hashlib

from AlgorithmImports import Symbol

from models.news import CatalystType, NewsItem, NewsSummary
from news.sentiment import SentimentAnalyzer
from news.catalyst import CatalystClassifier

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm


class NewsAggregator:
    """
    Aggregates news from Tiingo and other sources.

    Provides:
    - News retrieval by symbol
    - Sentiment analysis
    - Catalyst classification
    - Aggregated summaries
    """

    def __init__(self, algorithm: "QCAlgorithm"):
        """
        Initialize the news aggregator.

        Args:
            algorithm: The QCAlgorithm instance
        """
        self._algorithm = algorithm
        self._sentiment_analyzer = SentimentAnalyzer()
        self._catalyst_classifier = CatalystClassifier()

        # Cache for news items
        self._news_cache: Dict[Symbol, List[NewsItem]] = {}
        self._summary_cache: Dict[Symbol, NewsSummary] = {}
        self._cache_time: Optional[datetime] = None
        self._cache_duration = timedelta(minutes=5)

        # Track availability
        self._is_available = True
        self._last_error: Optional[str] = None

    @property
    def is_available(self) -> bool:
        """Check if news API is available."""
        return self._is_available

    def _generate_item_id(self, symbol: Symbol, headline: str, published_at: datetime) -> str:
        """Generate unique ID for news item."""
        content = f"{symbol}:{headline}:{published_at.isoformat()}"
        return hashlib.md5(content.encode()).hexdigest()[:12]

    def get_news(self, symbol: Symbol, lookback_hours: int = 24) -> List[NewsItem]:
        """
        Get recent news items for a symbol.

        Args:
            symbol: The symbol to get news for
            lookback_hours: Hours of news history to retrieve

        Returns:
            List of NewsItem objects
        """
        # Check cache
        if self._is_cache_valid() and symbol in self._news_cache:
            return self._news_cache[symbol]

        news_items: List[NewsItem] = []
        current_time = self._algorithm.Time
        cutoff_time = current_time - timedelta(hours=lookback_hours)

        try:
            # Try to get Tiingo news data
            # In QC, Tiingo news is accessed via alternative data
            security = self._algorithm.Securities.get(symbol)
            if security is None:
                return []

            # Check if Tiingo data is subscribed
            # This is a simplified approach - in production, you'd use:
            # self._algorithm.AddData(TiingoNews, symbol)
            # news_data = self._algorithm.Securities[symbol].Data.GetAll(TiingoNews)

            # For now, we'll check if there's any custom data available
            # and process it if found

            # Fallback: Use algorithm's history for any available news
            # This is a placeholder - actual implementation depends on
            # QC's specific news data integration

            self._is_available = True

        except Exception as e:
            self._is_available = False
            self._last_error = str(e)
            self._algorithm.Debug(f"News API error for {symbol}: {e}")

        # Cache results
        self._news_cache[symbol] = news_items
        self._cache_time = current_time

        return news_items

    def get_summary(self, symbol: Symbol, lookback_hours: int = 24) -> Optional[NewsSummary]:
        """
        Get aggregated news summary for a symbol.

        Args:
            symbol: The symbol to get summary for
            lookback_hours: Hours of news history to analyze

        Returns:
            NewsSummary or None if no news available
        """
        # Check cache
        if self._is_cache_valid() and symbol in self._summary_cache:
            return self._summary_cache[symbol]

        news_items = self.get_news(symbol, lookback_hours)

        if not news_items:
            # Return empty summary
            return self._create_empty_summary(symbol, lookback_hours)

        # Calculate aggregate metrics
        current_time = self._algorithm.Time
        period_start = current_time - timedelta(hours=lookback_hours)

        # Sentiment aggregation (weighted by recency and relevance)
        total_weight = 0.0
        weighted_sentiment = 0.0
        sentiments = []

        catalyst_types: List[CatalystType] = []
        has_negative_catalyst = False
        has_positive_catalyst = False
        top_headlines: List[str] = []

        for item in news_items:
            # Recency weight (more recent = higher weight)
            hours_ago = (current_time - item.published_at).total_seconds() / 3600
            recency_weight = max(0.1, 1.0 - (hours_ago / lookback_hours))

            # Combined weight
            weight = recency_weight * item.relevance_score * item.sentiment_confidence
            total_weight += weight
            weighted_sentiment += item.sentiment_score * weight
            sentiments.append(item.sentiment_score)

            # Track catalysts
            if item.catalyst_type and item.catalyst_type != CatalystType.UNKNOWN:
                catalyst_types.append(item.catalyst_type)
                if item.catalyst_type.is_negative:
                    has_negative_catalyst = True
                if item.catalyst_type.is_positive:
                    has_positive_catalyst = True

            # Track top headlines
            if len(top_headlines) < 3:
                top_headlines.append(item.headline)

        # Calculate aggregates
        aggregate_sentiment = weighted_sentiment / total_weight if total_weight > 0 else 0.0

        # Sentiment standard deviation
        if len(sentiments) > 1:
            mean = sum(sentiments) / len(sentiments)
            variance = sum((s - mean) ** 2 for s in sentiments) / len(sentiments)
            sentiment_std = variance ** 0.5
        else:
            sentiment_std = 0.0

        # Mention velocity (articles per hour)
        mention_velocity = len(news_items) / lookback_hours

        # News risk score
        news_risk_score = self._calculate_risk_score(
            aggregate_sentiment,
            sentiment_std,
            has_negative_catalyst,
            mention_velocity,
        )

        summary = NewsSummary(
            symbol=symbol,
            period_start=period_start,
            period_end=current_time,
            article_count=len(news_items),
            aggregate_sentiment=aggregate_sentiment,
            sentiment_std=sentiment_std,
            catalyst_types=list(set(catalyst_types)),
            mention_velocity=mention_velocity,
            has_negative_catalyst=has_negative_catalyst,
            has_positive_catalyst=has_positive_catalyst,
            news_risk_score=news_risk_score,
            top_headlines=top_headlines,
        )

        # Cache result
        self._summary_cache[symbol] = summary

        return summary

    def _create_empty_summary(self, symbol: Symbol, lookback_hours: int) -> NewsSummary:
        """Create an empty summary when no news is available."""
        current_time = self._algorithm.Time
        return NewsSummary(
            symbol=symbol,
            period_start=current_time - timedelta(hours=lookback_hours),
            period_end=current_time,
            article_count=0,
            aggregate_sentiment=0.0,
            sentiment_std=0.0,
            catalyst_types=[],
            mention_velocity=0.0,
            has_negative_catalyst=False,
            has_positive_catalyst=False,
            news_risk_score=0.0,
            top_headlines=[],
        )

    def _calculate_risk_score(
        self,
        sentiment: float,
        sentiment_std: float,
        has_negative_catalyst: bool,
        mention_velocity: float,
    ) -> float:
        """
        Calculate news risk score.

        Args:
            sentiment: Aggregate sentiment
            sentiment_std: Sentiment volatility
            has_negative_catalyst: Whether negative catalyst detected
            mention_velocity: Articles per hour

        Returns:
            Risk score 0.0 (low risk) to 1.0 (high risk)
        """
        risk = 0.0

        # Negative sentiment increases risk
        if sentiment < -0.3:
            risk += 0.3
        elif sentiment < 0:
            risk += 0.1

        # High sentiment volatility increases risk
        if sentiment_std > 0.5:
            risk += 0.2
        elif sentiment_std > 0.3:
            risk += 0.1

        # Negative catalyst is high risk
        if has_negative_catalyst:
            risk += 0.4

        # Very high mention velocity can indicate chaos
        if mention_velocity > 5:
            risk += 0.2
        elif mention_velocity > 2:
            risk += 0.1

        return min(1.0, risk)

    def _is_cache_valid(self) -> bool:
        """Check if cache is still valid."""
        if self._cache_time is None:
            return False
        return (self._algorithm.Time - self._cache_time) < self._cache_duration

    def clear_cache(self) -> None:
        """Clear the news cache."""
        self._news_cache.clear()
        self._summary_cache.clear()
        self._cache_time = None

    def analyze_headline(self, headline: str) -> tuple[float, float, CatalystType]:
        """
        Analyze a single headline.

        Args:
            headline: The headline text

        Returns:
            Tuple of (sentiment_score, confidence, catalyst_type)
        """
        sentiment, confidence = self._sentiment_analyzer.analyze(headline)
        catalyst_type, _ = self._catalyst_classifier.classify(headline)
        return sentiment, confidence, catalyst_type

    def has_negative_catalyst(self, symbol: Symbol) -> bool:
        """Check if symbol has negative news catalyst."""
        summary = self.get_summary(symbol)
        return summary.has_negative_catalyst if summary else False

    def has_positive_catalyst(self, symbol: Symbol) -> bool:
        """Check if symbol has positive news catalyst."""
        summary = self.get_summary(symbol)
        return summary.has_positive_catalyst if summary else False


__all__ = ["NewsAggregator"]
