"""
News Models

Data models for news items, summaries, and catalyst classification.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional

from AlgorithmImports import Symbol


class CatalystType(Enum):
    """Types of news catalysts."""

    EARNINGS = "earnings"
    FDA_APPROVAL = "fda_approval"
    CONTRACT_WIN = "contract_win"
    OFFERING = "offering"  # Dilutive
    SEC_INVESTIGATION = "sec_investigation"
    INSIDER_TRADING = "insider_trading"
    MERGER_ACQUISITION = "merger_acquisition"
    PARTNERSHIP = "partnership"
    PRODUCT_LAUNCH = "product_launch"
    LEGAL = "legal"
    ANALYST_UPGRADE = "analyst_upgrade"
    ANALYST_DOWNGRADE = "analyst_downgrade"
    BANKRUPTCY = "bankruptcy"
    UNKNOWN = "unknown"

    @property
    def is_positive(self) -> bool:
        """Check if catalyst is typically positive."""
        return self in {
            CatalystType.EARNINGS,  # Can be positive or negative
            CatalystType.FDA_APPROVAL,
            CatalystType.CONTRACT_WIN,
            CatalystType.MERGER_ACQUISITION,
            CatalystType.PARTNERSHIP,
            CatalystType.PRODUCT_LAUNCH,
            CatalystType.ANALYST_UPGRADE,
        }

    @property
    def is_negative(self) -> bool:
        """Check if catalyst is typically negative."""
        return self in {
            CatalystType.OFFERING,
            CatalystType.SEC_INVESTIGATION,
            CatalystType.INSIDER_TRADING,
            CatalystType.LEGAL,
            CatalystType.ANALYST_DOWNGRADE,
            CatalystType.BANKRUPTCY,
        }


@dataclass
class NewsItem:
    """Individual news article or SEC filing."""

    item_id: str
    symbol: Symbol
    headline: str
    source: str  # "Tiingo", "SEC", "Benzinga"
    published_at: datetime
    url: Optional[str] = None

    # Analysis
    sentiment_score: float = 0.0  # -1.0 (bearish) to 1.0 (bullish)
    sentiment_confidence: float = 0.0  # 0.0 to 1.0
    relevance_score: float = 1.0  # 0.0 to 1.0
    catalyst_type: Optional[CatalystType] = None

    # Flags
    is_breaking: bool = False  # First mention / high novelty
    is_sec_filing: bool = False

    @property
    def is_positive(self) -> bool:
        """Check if news item has positive sentiment."""
        return self.sentiment_score > 0.2

    @property
    def is_negative(self) -> bool:
        """Check if news item has negative sentiment."""
        return self.sentiment_score < -0.2

    @property
    def is_high_impact(self) -> bool:
        """Check if this is a high-impact news item."""
        return (
            self.is_breaking
            or self.is_sec_filing
            or (self.catalyst_type is not None and self.catalyst_type != CatalystType.UNKNOWN)
        )


@dataclass
class NewsSummary:
    """Aggregated news intelligence for a symbol."""

    symbol: Symbol
    period_start: datetime
    period_end: datetime

    # Aggregated metrics
    article_count: int = 0
    aggregate_sentiment: float = 0.0  # Weighted average sentiment
    sentiment_std: float = 0.0  # Sentiment volatility
    catalyst_types: List[CatalystType] = field(default_factory=list)
    mention_velocity: float = 0.0  # Articles per hour

    # Flags
    has_negative_catalyst: bool = False  # Dilution, SEC investigation
    has_positive_catalyst: bool = False  # Earnings beat, FDA approval
    news_risk_score: float = 0.0  # 0.0 (safe) to 1.0 (high risk)

    # Top headlines for reference
    top_headlines: List[str] = field(default_factory=list)

    @property
    def is_news_driven(self) -> bool:
        """High news activity detected."""
        return self.article_count >= 3 or self.mention_velocity > 1.0

    @property
    def sentiment_direction(self) -> str:
        """Get sentiment direction as string."""
        if self.aggregate_sentiment > 0.2:
            return "bullish"
        elif self.aggregate_sentiment < -0.2:
            return "bearish"
        return "neutral"

    @property
    def should_block_long(self) -> bool:
        """Check if news should block long entry."""
        return self.has_negative_catalyst or self.aggregate_sentiment < -0.5

    @property
    def should_block_short(self) -> bool:
        """Check if news should block short entry."""
        return self.has_positive_catalyst or self.aggregate_sentiment > 0.5


__all__ = ["CatalystType", "NewsItem", "NewsSummary"]
