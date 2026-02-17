"""
HVLF Strategy Internal Interfaces (Contracts)

Feature: 001-hvlf-lean-strategy
Date: 2026-02-16

These interfaces define the contracts between vertical slices.
Implementation classes must adhere to these protocols.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Protocol
from AlgorithmImports import Symbol


# =============================================================================
# Core Data Types (shared across slices)
# =============================================================================

class SignalDirection(Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class DivergenceSignal(Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    NONE = "none"


class CatalystType(Enum):
    EARNINGS = "earnings"
    FDA_APPROVAL = "fda_approval"
    CONTRACT_WIN = "contract_win"
    OFFERING = "offering"
    SEC_INVESTIGATION = "sec_investigation"
    INSIDER_TRADING = "insider_trading"
    MERGER_ACQUISITION = "merger_acquisition"
    PARTNERSHIP = "partnership"
    PRODUCT_LAUNCH = "product_launch"
    LEGAL = "legal"
    UNKNOWN = "unknown"


# =============================================================================
# Screening Slice Interface
# =============================================================================

@dataclass
class CandidateDTO:
    """Data transfer object for HVLF candidates."""
    symbol: Symbol
    price: float
    float_shares: int
    volume: int
    avg_volume: int
    relative_volume: float
    atr: float
    atr_percent: float
    market_cap: float
    screened_at: datetime


class IScreener(Protocol):
    """Interface for HVLF stock screener."""

    def screen(self) -> List[CandidateDTO]:
        """
        Screen universe for HVLF candidates.

        Returns:
            List of candidates meeting HVLF criteria, sorted by relative volume.
            Maximum 20 candidates returned.
        """
        ...

    def is_valid_candidate(self, symbol: Symbol) -> bool:
        """Check if symbol meets HVLF criteria."""
        ...


# =============================================================================
# News Slice Interface
# =============================================================================

@dataclass
class NewsItemDTO:
    """Data transfer object for news items."""
    item_id: str
    symbol: Symbol
    headline: str
    source: str
    published_at: datetime
    sentiment_score: float  # -1.0 to 1.0
    sentiment_confidence: float
    relevance_score: float
    catalyst_type: Optional[CatalystType]
    is_breaking: bool
    is_sec_filing: bool


@dataclass
class NewsSummaryDTO:
    """Aggregated news intelligence."""
    symbol: Symbol
    article_count: int
    aggregate_sentiment: float
    catalyst_types: List[CatalystType]
    mention_velocity: float
    has_negative_catalyst: bool
    has_positive_catalyst: bool
    news_risk_score: float


class INewsAggregator(Protocol):
    """Interface for news aggregation."""

    def get_news(self, symbol: Symbol, lookback_hours: int = 24) -> List[NewsItemDTO]:
        """Get recent news items for symbol."""
        ...

    def get_summary(self, symbol: Symbol) -> Optional[NewsSummaryDTO]:
        """Get aggregated news summary for symbol."""
        ...

    @property
    def is_available(self) -> bool:
        """Check if news API is available."""
        ...


class ISentimentAnalyzer(Protocol):
    """Interface for sentiment analysis."""

    def analyze(self, text: str) -> tuple[float, float]:
        """
        Analyze text sentiment.

        Returns:
            Tuple of (sentiment_score, confidence)
            sentiment_score: -1.0 (bearish) to 1.0 (bullish)
            confidence: 0.0 to 1.0
        """
        ...


class ICatalystClassifier(Protocol):
    """Interface for catalyst classification."""

    def classify(self, headline: str, source: str) -> tuple[CatalystType, float]:
        """
        Classify news catalyst type.

        Returns:
            Tuple of (catalyst_type, confidence)
        """
        ...


# =============================================================================
# ML Slice Interface
# =============================================================================

@dataclass
class MLPredictionDTO:
    """ML model prediction output."""
    symbol: Symbol
    model_id: str
    direction: str  # "up", "down", "neutral"
    probability: float  # 0.0 to 1.0
    magnitude_estimate: float  # Expected % move
    horizon_minutes: int  # 60 or 240
    predicted_at: datetime
    feature_importance: Dict[str, float]


class IMLPredictor(Protocol):
    """Interface for ML prediction."""

    def predict(self, candidate: CandidateDTO, horizon: int = 60) -> Optional[MLPredictionDTO]:
        """
        Generate ML prediction for candidate.

        Args:
            candidate: HVLF candidate
            horizon: Prediction horizon in minutes (60 or 240)

        Returns:
            ML prediction or None if model unavailable
        """
        ...

    @property
    def is_available(self) -> bool:
        """Check if ML model is loaded and ready."""
        ...


class IFeatureEngineering(Protocol):
    """Interface for feature engineering."""

    def extract_features(self, candidate: CandidateDTO, news: Optional[NewsSummaryDTO]) -> Dict[str, float]:
        """
        Extract features for ML model.

        Returns:
            Dictionary of feature name -> value
        """
        ...


# =============================================================================
# Indicators Slice Interface
# =============================================================================

@dataclass
class IndicatorDTO:
    """Technical indicator values."""
    symbol: Symbol
    timestamp: datetime
    rsi_14: float
    macd_value: float
    macd_signal: float
    macd_histogram: float
    ema_9: float
    ema_21: float
    vwap: float
    atr_14: float
    bb_upper: float
    bb_middle: float
    bb_lower: float
    bb_percent_b: float
    relative_volume: float


@dataclass
class LeadingIndicatorDTO:
    """Leading indicator values for exit management."""
    symbol: Symbol
    timestamp: datetime
    volume_divergence: DivergenceSignal
    rsi_divergence: DivergenceSignal
    bid_ask_spread: float
    spread_ratio: float
    liquidity_score: float
    composite_leading_score: float
    has_exit_warning: bool


class ITechnicalIndicators(Protocol):
    """Interface for technical indicators."""

    def get_indicators(self, symbol: Symbol) -> Optional[IndicatorDTO]:
        """Get current indicator values for symbol."""
        ...

    def is_ready(self, symbol: Symbol) -> bool:
        """Check if indicators are warmed up for symbol."""
        ...


class ILeadingIndicators(Protocol):
    """Interface for leading indicators."""

    def get_leading(self, symbol: Symbol) -> Optional[LeadingIndicatorDTO]:
        """Get leading indicator values for symbol."""
        ...

    def detect_divergence(self, symbol: Symbol, indicator: str = "volume") -> DivergenceSignal:
        """Detect divergence for specified indicator."""
        ...


# =============================================================================
# Signals Slice Interface
# =============================================================================

@dataclass
class SignalDTO:
    """Trading signal output."""
    symbol: Symbol
    direction: SignalDirection
    confidence: float
    entry_price: float
    stop_loss: float
    take_profit: float
    technical_score: float
    news_score: Optional[float]
    ml_probability: Optional[float]
    generated_at: datetime
    expiry_at: datetime
    trigger_reasons: List[str]


class ISignalGenerator(Protocol):
    """Interface for signal generation."""

    def generate(self, candidate: CandidateDTO) -> Optional[SignalDTO]:
        """
        Generate trading signal for candidate.

        Returns:
            Signal if actionable, None otherwise
        """
        ...

    def set_news_enabled(self, enabled: bool) -> None:
        """Enable/disable news component."""
        ...

    def set_ml_enabled(self, enabled: bool) -> None:
        """Enable/disable ML component."""
        ...


class IConfluenceScorer(Protocol):
    """Interface for confluence scoring."""

    def score(
        self,
        technical: IndicatorDTO,
        news: Optional[NewsSummaryDTO],
        ml: Optional[MLPredictionDTO]
    ) -> tuple[SignalDirection, float, List[str]]:
        """
        Calculate confluence score.

        Returns:
            Tuple of (direction, confidence, trigger_reasons)
        """
        ...


# =============================================================================
# Execution Slice Interface
# =============================================================================

@dataclass
class PositionSizeDTO:
    """Position sizing calculation result."""
    symbol: Symbol
    quantity: int
    entry_price: float
    stop_price: float
    risk_amount: float
    position_value: float
    position_percent: float  # % of portfolio


class IPositionSizer(Protocol):
    """Interface for position sizing."""

    def calculate(
        self,
        signal: SignalDTO,
        confidence_multiplier: float = 1.0
    ) -> PositionSizeDTO:
        """
        Calculate position size based on signal and risk parameters.

        Args:
            signal: Trading signal
            confidence_multiplier: Scale factor (0.5 to 1.5)

        Returns:
            Position sizing details
        """
        ...


class IOrderExecutor(Protocol):
    """Interface for order execution."""

    def execute_entry(self, signal: SignalDTO, size: PositionSizeDTO) -> str:
        """
        Execute entry order.

        Returns:
            Position ID
        """
        ...

    def execute_exit(self, position_id: str, reason: str) -> None:
        """Execute exit for position."""
        ...

    def update_stop(self, position_id: str, new_stop: float) -> None:
        """Update stop price for position."""
        ...


# =============================================================================
# Risk Slice Interface
# =============================================================================

@dataclass
class RiskAssessmentDTO:
    """Risk assessment result."""
    can_trade: bool
    position_allowed: bool
    max_position_size: float
    confidence_multiplier: float
    reasons: List[str]


class IRiskManager(Protocol):
    """Interface for risk management."""

    def assess(self, signal: SignalDTO) -> RiskAssessmentDTO:
        """
        Assess risk before trade.

        Returns:
            Risk assessment with trade permission and constraints
        """
        ...

    def check_daily_loss_limit(self) -> bool:
        """Check if daily loss limit has been reached."""
        ...

    def get_portfolio_exposure(self) -> float:
        """Get current portfolio exposure as percentage."""
        ...

    def get_aggregate_exposure(self) -> float:
        """Get aggregate exposure across all variants (max 50%)."""
        ...

    def can_short(self, symbol: Symbol) -> bool:
        """
        Check if symbol is shortable.

        In live trading, checks IB shortable status.
        In backtesting, returns True for liquid stocks.
        """
        ...

    def get_borrow_rate(self, symbol: Symbol) -> float:
        """Get annualized borrow rate for shorting (0.0 if not applicable)."""
        ...


class IStopManager(Protocol):
    """Interface for stop management."""

    def get_initial_stop(self, signal: SignalDTO) -> float:
        """Calculate initial stop price."""
        ...

    def get_trailing_stop(self, position_id: str, current_price: float) -> float:
        """Calculate trailing stop price."""
        ...

    def should_tighten_stop(self, leading: LeadingIndicatorDTO) -> bool:
        """Check if stop should be tightened based on leading indicators."""
        ...


class IRegimeDetector(Protocol):
    """Interface for market regime detection."""

    def detect(self) -> str:
        """
        Detect current market regime.

        Returns:
            One of: "trending_up", "trending_down", "ranging", "high_volatility"
        """
        ...

    def get_vix_level(self) -> float:
        """Get current VIX level."""
        ...

    def should_reduce_exposure(self) -> bool:
        """Check if exposure should be reduced due to regime."""
        ...


# =============================================================================
# Main Algorithm Interface
# =============================================================================

class IHVLFStrategy(Protocol):
    """Main HVLF strategy interface."""

    def on_market_open(self) -> None:
        """Called at market open."""
        ...

    def on_screening_interval(self) -> None:
        """Called every 15 minutes for screening."""
        ...

    def on_data(self, data) -> None:
        """Called on each data update."""
        ...

    def on_market_close(self) -> None:
        """Called at market close."""
        ...


# =============================================================================
# Feature Flags
# =============================================================================

@dataclass
class FeatureFlags:
    """Feature toggle flags."""
    news_enabled: bool = True
    ml_enabled: bool = True
    leading_indicators_enabled: bool = True
    social_sentiment_enabled: bool = False  # Deferred

    @classmethod
    def from_parameters(cls, algorithm) -> "FeatureFlags":
        """Load flags from algorithm parameters."""
        return cls(
            news_enabled=algorithm.GetParameter("news_enabled", True),
            ml_enabled=algorithm.GetParameter("ml_enabled", True),
            leading_indicators_enabled=algorithm.GetParameter("leading_enabled", True),
            social_sentiment_enabled=False  # Not implemented
        )
