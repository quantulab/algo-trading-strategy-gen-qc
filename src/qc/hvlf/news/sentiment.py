"""
Sentiment Analyzer

Rule-based sentiment analysis for news headlines and articles.
"""

import re
from typing import Tuple


class SentimentAnalyzer:
    """
    Rule-based sentiment analyzer for financial news.

    Uses keyword matching with weighted scoring for
    bullish/bearish sentiment classification.
    """

    # Bullish keywords with weights
    BULLISH_KEYWORDS = {
        # Strong bullish
        "soars": 0.9,
        "surges": 0.9,
        "skyrockets": 0.9,
        "explodes": 0.8,
        "rockets": 0.8,
        "jumps": 0.7,
        "spikes": 0.7,
        "rallies": 0.7,
        "beats": 0.7,
        "exceeds": 0.6,
        "tops": 0.6,
        "outperforms": 0.6,
        # Moderate bullish
        "rises": 0.5,
        "gains": 0.5,
        "climbs": 0.5,
        "advances": 0.5,
        "increases": 0.4,
        "grows": 0.4,
        "improves": 0.4,
        "upgrades": 0.6,
        "upgrade": 0.6,
        "buy": 0.5,
        "bullish": 0.6,
        "positive": 0.4,
        "strong": 0.4,
        "record": 0.5,
        "breakthrough": 0.7,
        "approved": 0.7,
        "approval": 0.7,
        "fda approval": 0.9,
        "contract": 0.5,
        "partnership": 0.5,
        "deal": 0.4,
        "acquisition": 0.5,
        "merger": 0.4,
        "dividend": 0.4,
        "buyback": 0.5,
        "profit": 0.5,
        "profitable": 0.5,
        "revenue growth": 0.6,
        "beat expectations": 0.7,
        "exceeds expectations": 0.7,
    }

    # Bearish keywords with weights
    BEARISH_KEYWORDS = {
        # Strong bearish
        "plunges": -0.9,
        "crashes": -0.9,
        "collapses": -0.9,
        "tanks": -0.8,
        "plummets": -0.8,
        "tumbles": -0.7,
        "sinks": -0.7,
        "dives": -0.7,
        "misses": -0.6,
        "fails": -0.6,
        "fraud": -0.9,
        "investigation": -0.7,
        "sec investigation": -0.9,
        "lawsuit": -0.6,
        "sued": -0.6,
        # Moderate bearish
        "falls": -0.5,
        "drops": -0.5,
        "declines": -0.5,
        "slips": -0.4,
        "decreases": -0.4,
        "weakens": -0.4,
        "downgrades": -0.6,
        "downgrade": -0.6,
        "sell": -0.5,
        "bearish": -0.6,
        "negative": -0.4,
        "weak": -0.4,
        "concerns": -0.4,
        "warning": -0.5,
        "dilution": -0.7,
        "offering": -0.5,
        "secondary offering": -0.7,
        "shelf offering": -0.6,
        "loss": -0.5,
        "losses": -0.5,
        "deficit": -0.5,
        "bankruptcy": -0.9,
        "default": -0.8,
        "layoffs": -0.5,
        "restructuring": -0.4,
        "miss expectations": -0.6,
        "below expectations": -0.6,
        "disappointing": -0.5,
        "recall": -0.6,
        "delisting": -0.8,
    }

    def __init__(self):
        """Initialize the sentiment analyzer."""
        # Compile regex patterns for efficiency
        self._bullish_patterns = {
            re.compile(r'\b' + re.escape(kw) + r'\b', re.IGNORECASE): weight
            for kw, weight in self.BULLISH_KEYWORDS.items()
        }
        self._bearish_patterns = {
            re.compile(r'\b' + re.escape(kw) + r'\b', re.IGNORECASE): weight
            for kw, weight in self.BEARISH_KEYWORDS.items()
        }

    def analyze(self, text: str) -> Tuple[float, float]:
        """
        Analyze text sentiment.

        Args:
            text: The text to analyze (headline or article)

        Returns:
            Tuple of (sentiment_score, confidence)
            sentiment_score: -1.0 (bearish) to 1.0 (bullish)
            confidence: 0.0 to 1.0
        """
        if not text:
            return 0.0, 0.0

        text_lower = text.lower()

        # Calculate bullish score
        bullish_score = 0.0
        bullish_matches = 0
        for pattern, weight in self._bullish_patterns.items():
            if pattern.search(text_lower):
                bullish_score += weight
                bullish_matches += 1

        # Calculate bearish score
        bearish_score = 0.0
        bearish_matches = 0
        for pattern, weight in self._bearish_patterns.items():
            if pattern.search(text_lower):
                bearish_score += weight  # Already negative
                bearish_matches += 1

        # Combine scores
        total_score = bullish_score + bearish_score
        total_matches = bullish_matches + bearish_matches

        # Normalize score to -1 to 1 range
        if total_matches > 0:
            # Average the matched weights
            sentiment_score = total_score / total_matches
            # Clamp to range
            sentiment_score = max(-1.0, min(1.0, sentiment_score))
        else:
            sentiment_score = 0.0

        # Calculate confidence based on matches and strength
        if total_matches == 0:
            confidence = 0.0
        elif total_matches == 1:
            confidence = 0.5
        elif total_matches == 2:
            confidence = 0.7
        else:
            confidence = min(0.9, 0.7 + (total_matches - 2) * 0.1)

        # Boost confidence for strong sentiment
        if abs(sentiment_score) > 0.7:
            confidence = min(1.0, confidence + 0.1)

        return sentiment_score, confidence

    def is_bullish(self, text: str, threshold: float = 0.3) -> bool:
        """Check if text has bullish sentiment above threshold."""
        score, _ = self.analyze(text)
        return score >= threshold

    def is_bearish(self, text: str, threshold: float = -0.3) -> bool:
        """Check if text has bearish sentiment below threshold."""
        score, _ = self.analyze(text)
        return score <= threshold


__all__ = ["SentimentAnalyzer"]
