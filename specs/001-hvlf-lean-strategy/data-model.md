---
noteId: "027b1a300ab411f19e648d993c6d17ab"
tags: []

---

# Data Model: HVLF Lean Strategy

**Feature**: 001-hvlf-lean-strategy
**Date**: 2026-02-16
**Status**: Complete

## Entity Overview

```
┌──────────────────┐     ┌─────────────┐     ┌─────────────┐
│ScannerDefinition │────▶│ScannerResult│────▶│  Candidate  │
└──────────────────┘     └─────────────┘     └─────────────┘
         │                                          │
         ▼                                          ▼
┌──────────────────┐                         ┌─────────────┐
│ ScannerCategory  │                         │   Signal    │────▶ Position
└──────────────────┘                         └─────────────┘
         │                                          │
         ▼                                          ▼
┌──────────────────┐                         ┌─────────────┐
│   ScannerType    │                         │MLPrediction │
└──────────────────┘                         └─────────────┘

Candidate ───▶ NewsSummary ───▶ NewsItem
Position  ───▶ Order
```

---

## Scanner Entities

### ScannerCategory

Defines a market capitalization category with price and volume thresholds.

```python
class ScannerCategory(Enum):
    """Market cap categories for scanner targeting."""

    NANO = "Nano"           # $0.001-$0.50, 50K vol - sub-penny/ultra low
    MICRO = "Micro"         # $0.50-$2.00, 75K vol - classic penny
    SMALL_CAP = "SmallCap"  # $2.00-$10.00, 100K vol - low-priced small caps
    MID_CAP = "MidCap"      # $10.00-$50.00, 200K vol - medium-priced
    LARGE_CAP = "LargeCap"  # $50.00-$200.00, 300K vol - established
    MEGA_CAP = "MegaCap"    # $200.00-$5000.00, 500K vol - blue chip
    ALL_PENNY = "AllPenny"  # $0.001-$5.00, 50K vol - combined penny
    GROWTH = "Growth"       # $5.00-$100.00, 150K vol - growth sweet spot
    BLUE_CHIP = "BlueChip"  # $50.00-$5000.00, 400K vol - institutional
    ALL = "All"             # $1.00-$5000.00, 100K vol - full market


@dataclass
class CategoryInfo:
    """Configuration for a scanner category."""

    category: ScannerCategory
    min_price: float
    max_price: float
    min_volume: int
    description: str


# Category configurations
CATEGORY_CONFIG: Dict[ScannerCategory, CategoryInfo] = {
    ScannerCategory.NANO: CategoryInfo(ScannerCategory.NANO, 0.001, 0.50, 50000, "Sub-penny & ultra low price stocks"),
    ScannerCategory.MICRO: CategoryInfo(ScannerCategory.MICRO, 0.50, 2.00, 75000, "Classic penny stocks"),
    ScannerCategory.SMALL_CAP: CategoryInfo(ScannerCategory.SMALL_CAP, 2.00, 10.00, 100000, "Low-priced small caps"),
    ScannerCategory.MID_CAP: CategoryInfo(ScannerCategory.MID_CAP, 10.00, 50.00, 200000, "Medium-priced stocks"),
    ScannerCategory.LARGE_CAP: CategoryInfo(ScannerCategory.LARGE_CAP, 50.00, 200.00, 300000, "Higher-priced established stocks"),
    ScannerCategory.MEGA_CAP: CategoryInfo(ScannerCategory.MEGA_CAP, 200.00, 5000.00, 500000, "Premium blue chip stocks"),
    ScannerCategory.ALL_PENNY: CategoryInfo(ScannerCategory.ALL_PENNY, 0.001, 5.00, 50000, "Combined Nano + Micro + low SmallCap"),
    ScannerCategory.GROWTH: CategoryInfo(ScannerCategory.GROWTH, 5.00, 100.00, 150000, "Small + Mid Cap growth sweet spot"),
    ScannerCategory.BLUE_CHIP: CategoryInfo(ScannerCategory.BLUE_CHIP, 50.00, 5000.00, 400000, "Combined Large + Mega Cap"),
    ScannerCategory.ALL: CategoryInfo(ScannerCategory.ALL, 1.00, 5000.00, 100000, "Full market coverage"),
}
```

---

### ScannerType

Defines the type of scan to perform.

```python
class ScannerType(Enum):
    """Types of market scanners."""

    TOP_GAINERS = "TopGainers"           # Top percent gainers
    TOP_LOSERS = "TopLosers"             # Top percent losers
    MOST_ACTIVE = "MostActive"           # Most active by volume
    HOT_BY_VOLUME = "HotByVolume"        # Unusual volume activity
    HOT_BY_PRICE = "HotByPrice"          # Unusual price movement
    HOT_BY_PRICE_RANGE = "HotByPriceRange"  # Price range expansion
    TOP_VOLUME_RATE = "TopVolumeRate"    # Highest volume rate of change
    GAIN_SINCE_OPEN = "GainSinceOpen"    # Top gainers from open
    LOSS_SINCE_OPEN = "LossSinceOpen"    # Top losers from open
    HIGH_OPEN_GAP = "HighOpenGap"        # Gap up from previous close
    LOW_OPEN_GAP = "LowOpenGap"          # Gap down from previous close
```

---

### ScannerDefinition

Combines category and type into a named scanner.

```python
@dataclass
class ScannerDefinition:
    """Definition of a specific scanner configuration."""

    name: str                             # e.g., "SmallCap-TopGainers"
    scanner_type: ScannerType
    category: ScannerCategory
    min_price: float
    max_price: float
    min_volume: int
    max_results: int = 50                 # Maximum candidates to return
    enabled: bool = True

    @classmethod
    def from_category(cls, category: ScannerCategory, scanner_type: ScannerType) -> "ScannerDefinition":
        """Create scanner definition from category and type."""
        config = CATEGORY_CONFIG[category]
        return cls(
            name=f"{category.value}-{scanner_type.value}",
            scanner_type=scanner_type,
            category=category,
            min_price=config.min_price,
            max_price=config.max_price,
            min_volume=config.min_volume,
        )

    @classmethod
    def get_hvlf_scanners(cls) -> List["ScannerDefinition"]:
        """Get scanners optimized for HVLF strategy (SmallCap + Micro)."""
        hvlf_categories = [ScannerCategory.MICRO, ScannerCategory.SMALL_CAP]
        hvlf_types = [
            ScannerType.TOP_GAINERS,
            ScannerType.HOT_BY_VOLUME,
            ScannerType.TOP_VOLUME_RATE,
            ScannerType.GAIN_SINCE_OPEN,
            ScannerType.HIGH_OPEN_GAP,
        ]
        return [
            cls.from_category(cat, typ)
            for cat in hvlf_categories
            for typ in hvlf_types
        ]
```

---

### ScannerResult

Contains the output from a scanner run.

```python
@dataclass
class ScannerResult:
    """Result from a scanner execution."""

    symbol: Symbol
    scanner_name: str                     # Which scanner found this
    category: ScannerCategory
    scanner_type: ScannerType
    rank: int                             # Position in scanner results (1-based)
    percent_change: float                 # Price change %
    volume: int                           # Current volume
    relative_volume: float                # Volume vs average
    price: float                          # Current price
    scanned_at: datetime

    @property
    def is_top_result(self) -> bool:
        """Check if this is a top-10 result."""
        return self.rank <= 10
```

---

## Core Entities

### Candidate

Represents an HVLF stock candidate identified by the screener.

```python
@dataclass
class Candidate:
    """HVLF stock candidate from screening."""

    symbol: Symbol                    # QC Symbol object
    price: float                      # Current price
    float_shares: int                 # Estimated float (shares)
    volume: int                       # Today's volume
    avg_volume: int                   # 20-day average volume
    relative_volume: float            # volume / avg_volume
    atr: float                        # 14-period ATR
    atr_percent: float                # ATR as % of price
    market_cap: float                 # Market capitalization
    screened_at: datetime             # Screening timestamp

    # Scanner tracking
    scanner_sources: List[ScannerResult]  # Which scanners identified this candidate
    percent_change: float             # Price change % (from scanner)
    gap_percent: Optional[float]      # Gap % from previous close (if applicable)

    # Computed properties
    @property
    def float_rotation(self) -> float:
        """Volume as multiple of float."""
        return self.volume / self.float_shares if self.float_shares > 0 else 0

    @property
    def scanner_count(self) -> int:
        """Number of scanners that identified this candidate."""
        return len(self.scanner_sources)

    @property
    def best_scanner_rank(self) -> int:
        """Best rank across all scanners (lower is better)."""
        if not self.scanner_sources:
            return 999
        return min(s.rank for s in self.scanner_sources)

    @property
    def scanner_types(self) -> List[ScannerType]:
        """List of scanner types that found this candidate."""
        return list(set(s.scanner_type for s in self.scanner_sources))

    @property
    def is_multi_scanner(self) -> bool:
        """Candidate was found by multiple scanners (higher confidence)."""
        return self.scanner_count >= 2

    @property
    def is_valid(self) -> bool:
        """Meets HVLF criteria."""
        return (
            self.float_shares < 20_000_000 and
            self.avg_volume > 500_000 and
            self.atr_percent > 0.05 and
            1.0 <= self.price <= 20.0
        )
```

**Validation Rules**:
- `float_shares` < 20,000,000
- `avg_volume` > 500,000
- `atr_percent` > 5% (0.05)
- `price` between $1.00 and $20.00

---

### Signal

Represents a trading signal generated from technical, news, and ML analysis.

```python
@dataclass
class Signal:
    """Trading signal with multi-factor scoring."""

    symbol: Symbol
    direction: SignalDirection        # BUY, SELL, HOLD
    confidence: float                 # 0.0 to 1.0
    entry_price: float
    stop_loss: float
    take_profit: float

    # Signal components
    technical_score: float            # -1.0 to 1.0
    news_score: Optional[float]       # -1.0 to 1.0, None if unavailable
    ml_probability: Optional[float]   # 0.0 to 1.0, None if unavailable
    ml_direction: Optional[str]       # "up", "down", "neutral"

    # Metadata
    generated_at: datetime
    expiry_at: datetime               # Signal valid until
    trigger_reasons: List[str]        # ["RSI oversold", "ML bullish", ...]

    @property
    def is_actionable(self) -> bool:
        """Signal meets minimum confidence threshold."""
        return self.confidence >= 0.6 and self.direction != SignalDirection.HOLD


class SignalDirection(Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
```

**Validation Rules**:
- `confidence` must be between 0.0 and 1.0
- `stop_loss` must be set (no signals without risk defined)
- `entry_price` > 0
- `expiry_at` > `generated_at`

---

### Position

Represents an open or closed trading position.

```python
@dataclass
class Position:
    """Active or historical trading position."""

    symbol: Symbol
    quantity: int                     # Positive = long, negative = short
    entry_price: float
    entry_time: datetime
    current_price: float
    stop_price: float
    take_profit_price: Optional[float]

    # State
    status: PositionStatus            # OPEN, CLOSED
    exit_price: Optional[float]
    exit_time: Optional[datetime]
    exit_reason: Optional[str]

    # Risk tracking
    initial_risk_amount: float        # $ risked at entry
    max_adverse_excursion: float      # Worst unrealized loss
    max_favorable_excursion: float    # Best unrealized profit

    # Signal reference
    signal_id: str                    # UUID linking to originating signal

    @property
    def unrealized_pnl(self) -> float:
        """Current P&L if still open."""
        if self.status == PositionStatus.CLOSED:
            return self.realized_pnl
        return (self.current_price - self.entry_price) * self.quantity

    @property
    def unrealized_pnl_percent(self) -> float:
        """P&L as percentage of entry."""
        return self.unrealized_pnl / (self.entry_price * abs(self.quantity))

    @property
    def realized_pnl(self) -> float:
        """Final P&L if closed."""
        if self.exit_price is None:
            return 0.0
        return (self.exit_price - self.entry_price) * self.quantity


class PositionStatus(Enum):
    OPEN = "open"
    CLOSED = "closed"
```

**State Transitions**:
```
[Signal Generated] → [Entry Executed] → OPEN
                                         │
                   ┌─────────────────────┼─────────────────────┐
                   ▼                     ▼                     ▼
            [Stop Hit]          [Take Profit]         [Manual Exit]
                   │                     │                     │
                   └─────────────────────┼─────────────────────┘
                                         ▼
                                       CLOSED
```

---

### NewsItem

Represents a single news article or filing.

```python
@dataclass
class NewsItem:
    """Individual news article or SEC filing."""

    item_id: str                      # Unique identifier
    symbol: Symbol
    headline: str
    source: str                       # "Tiingo", "SEC", "Benzinga"
    published_at: datetime
    url: Optional[str]

    # Analysis
    sentiment_score: float            # -1.0 (bearish) to 1.0 (bullish)
    sentiment_confidence: float       # 0.0 to 1.0
    relevance_score: float            # 0.0 to 1.0
    catalyst_type: Optional[CatalystType]

    # Flags
    is_breaking: bool                 # First mention / high novelty
    is_sec_filing: bool


class CatalystType(Enum):
    EARNINGS = "earnings"
    FDA_APPROVAL = "fda_approval"
    CONTRACT_WIN = "contract_win"
    OFFERING = "offering"            # Dilutive
    SEC_INVESTIGATION = "sec_investigation"
    INSIDER_TRADING = "insider_trading"
    MERGER_ACQUISITION = "merger_acquisition"
    PARTNERSHIP = "partnership"
    PRODUCT_LAUNCH = "product_launch"
    LEGAL = "legal"
    UNKNOWN = "unknown"
```

---

### NewsSummary

Aggregates news sentiment for a symbol.

```python
@dataclass
class NewsSummary:
    """Aggregated news intelligence for a symbol."""

    symbol: Symbol
    period_start: datetime
    period_end: datetime

    # Aggregated metrics
    article_count: int
    aggregate_sentiment: float        # Weighted average sentiment
    sentiment_std: float              # Sentiment volatility
    catalyst_types: List[CatalystType]
    mention_velocity: float           # Articles per hour

    # Flags
    has_negative_catalyst: bool       # Dilution, SEC investigation
    has_positive_catalyst: bool       # Earnings beat, FDA approval
    news_risk_score: float            # 0.0 (safe) to 1.0 (high risk)

    @property
    def is_news_driven(self) -> bool:
        """High news activity detected."""
        return self.article_count >= 3 or self.mention_velocity > 1.0
```

---

### MLPrediction

Represents ML model output for a candidate.

```python
@dataclass
class MLPrediction:
    """Machine learning model prediction."""

    symbol: Symbol
    model_id: str                     # "xgboost_1h", "xgboost_4h"
    model_version: str                # "v1.2.0"

    # Predictions
    direction: str                    # "up", "down", "neutral"
    probability: float                # 0.0 to 1.0 (confidence)
    magnitude_estimate: float         # Expected % move
    horizon_minutes: int              # 60 or 240

    # Metadata
    predicted_at: datetime
    features_used: int                # Number of features in model
    feature_importance: Dict[str, float]  # Top contributing features

    @property
    def is_high_confidence(self) -> bool:
        """Prediction exceeds confidence threshold."""
        return self.probability >= 0.70
```

---

### Indicator

Contains technical indicator values for a symbol.

```python
@dataclass
class Indicator:
    """Technical indicator snapshot."""

    symbol: Symbol
    timestamp: datetime

    # Momentum
    rsi_14: float
    macd_value: float
    macd_signal: float
    macd_histogram: float
    stochastic_k: float
    stochastic_d: float

    # Trend
    ema_9: float
    ema_21: float
    sma_50: float
    sma_200: float
    vwap: float
    atr_14: float

    # Volatility
    bb_upper: float
    bb_middle: float
    bb_lower: float
    bb_percent_b: float

    # Volume
    relative_volume: float
    obv: float
    mfi_14: float
```

---

### LeadingIndicator

Contains leading indicator signals for early exit detection.

```python
@dataclass
class LeadingIndicator:
    """Leading indicator values for proactive exit."""

    symbol: Symbol
    timestamp: datetime

    # Divergences
    volume_divergence: DivergenceSignal    # BULLISH, BEARISH, NONE
    rsi_divergence: DivergenceSignal
    macd_divergence: DivergenceSignal

    # Liquidity
    bid_ask_spread: float
    spread_ratio: float               # Current spread / avg spread
    liquidity_score: float            # 0.0 (illiquid) to 1.0 (liquid)

    # Order flow (if available)
    order_flow_imbalance: float       # -1.0 to 1.0

    # Composite
    composite_leading_score: float    # -1.0 (bearish) to 1.0 (bullish)

    @property
    def has_exit_warning(self) -> bool:
        """Leading indicators suggest imminent reversal."""
        return (
            self.volume_divergence == DivergenceSignal.BEARISH or
            self.rsi_divergence == DivergenceSignal.BEARISH or
            self.spread_ratio > 2.0 or
            self.composite_leading_score < -0.5
        )


class DivergenceSignal(Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    NONE = "none"
```

---

### Order

Represents a submitted order.

```python
@dataclass
class Order:
    """Order submitted to broker."""

    order_id: str
    symbol: Symbol
    order_type: OrderType             # MARKET, LIMIT, STOP
    direction: OrderDirection         # BUY, SELL
    quantity: int
    limit_price: Optional[float]
    stop_price: Optional[float]

    # State
    status: OrderStatus               # PENDING, FILLED, PARTIAL, CANCELLED
    filled_quantity: int
    filled_avg_price: Optional[float]
    submitted_at: datetime
    filled_at: Optional[datetime]

    # Metadata
    tag: str                          # "ENTRY", "STOP_LOSS", "TAKE_PROFIT"
    position_id: Optional[str]        # Links to Position


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class OrderDirection(Enum):
    BUY = "buy"
    SELL = "sell"


class OrderStatus(Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
```

---

### PerformanceMetrics

Aggregates strategy performance.

```python
@dataclass
class PerformanceMetrics:
    """Strategy performance tracking."""

    period_start: datetime
    period_end: datetime

    # Returns
    total_return: float
    total_return_percent: float
    daily_returns: List[float]

    # Risk-adjusted
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float

    # Drawdown
    max_drawdown: float
    max_drawdown_percent: float
    max_drawdown_duration_days: int
    current_drawdown: float

    # Trade statistics
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    profit_factor: float
    avg_winner: float
    avg_loser: float
    largest_winner: float
    largest_loser: float
    avg_hold_time_minutes: float

    # Feature attribution (ML/News/Technical contribution)
    ml_attribution: float             # % of alpha from ML
    news_attribution: float           # % of alpha from news
    technical_attribution: float      # % of alpha from technical

    @property
    def expectancy(self) -> float:
        """Expected $ per trade."""
        return (self.win_rate * self.avg_winner) - ((1 - self.win_rate) * abs(self.avg_loser))
```

---

### StrategyVariant

Defines a strategy variant configuration for parallel execution.

```python
@dataclass
class StrategyVariant:
    """Configuration for a strategy variant."""

    variant_id: str                       # Unique identifier (e.g., "hvlf-aggressive")
    name: str                             # Display name
    description: str                      # What makes this variant different

    # Scanner configuration
    scanner_types: List[ScannerType]      # Which scanners to use
    scanner_categories: List[ScannerCategory]  # Which categories to scan

    # Factor weights (must sum to 1.0)
    technical_weight: float               # Weight for technical signals
    news_weight: float                    # Weight for news sentiment
    ml_weight: float                      # Weight for ML predictions

    # ML configuration
    ml_model_id: Optional[str]            # Which model to use (None = no ML)
    ml_confidence_threshold: float        # Min confidence to act (default 0.7)

    # Risk parameters
    position_size_multiplier: float       # 0.5x to 1.5x base size
    max_positions: int                    # Max concurrent positions for this variant

    # State
    enabled: bool = True
    capital_allocation_pct: float = 1.0   # % of capital allocated (for split mode)

    @property
    def factor_weights_valid(self) -> bool:
        """Weights must sum to 1.0."""
        return abs(self.technical_weight + self.news_weight + self.ml_weight - 1.0) < 0.01


# Preset variants
VARIANT_PRESETS = {
    "technical-only": StrategyVariant(
        variant_id="technical-only",
        name="Technical Only",
        description="Pure technical analysis, no ML or news",
        scanner_types=[ScannerType.TOP_GAINERS, ScannerType.HOT_BY_VOLUME],
        scanner_categories=[ScannerCategory.SMALL_CAP, ScannerCategory.MICRO],
        technical_weight=1.0, news_weight=0.0, ml_weight=0.0,
        ml_model_id=None, ml_confidence_threshold=0.7,
        position_size_multiplier=1.0, max_positions=5,
    ),
    "ml-enhanced": StrategyVariant(
        variant_id="ml-enhanced",
        name="ML Enhanced",
        description="ML predictions with technical confirmation",
        scanner_types=[ScannerType.TOP_GAINERS, ScannerType.HOT_BY_VOLUME, ScannerType.GAIN_SINCE_OPEN],
        scanner_categories=[ScannerCategory.SMALL_CAP, ScannerCategory.MICRO],
        technical_weight=0.3, news_weight=0.2, ml_weight=0.5,
        ml_model_id="xgboost_1h", ml_confidence_threshold=0.7,
        position_size_multiplier=1.0, max_positions=5,
    ),
    "news-driven": StrategyVariant(
        variant_id="news-driven",
        name="News Driven",
        description="Emphasis on news catalysts and sentiment",
        scanner_types=[ScannerType.TOP_GAINERS, ScannerType.HIGH_OPEN_GAP],
        scanner_categories=[ScannerCategory.SMALL_CAP],
        technical_weight=0.3, news_weight=0.5, ml_weight=0.2,
        ml_model_id="xgboost_1h", ml_confidence_threshold=0.6,
        position_size_multiplier=0.8, max_positions=3,
    ),
}
```

---

### VariantState

Contains isolated runtime state for a variant.

```python
@dataclass
class VariantState:
    """Runtime state for a strategy variant."""

    variant_id: str

    # Current state
    candidates: List[Candidate]
    signals: List[Signal]
    positions: List[Position]

    # Cumulative metrics
    realized_pnl: float
    unrealized_pnl: float
    trade_count: int
    win_count: int

    # Timestamps
    last_screening_at: Optional[datetime]
    last_signal_at: Optional[datetime]

    @property
    def total_pnl(self) -> float:
        return self.realized_pnl + self.unrealized_pnl

    @property
    def win_rate(self) -> float:
        return self.win_count / self.trade_count if self.trade_count > 0 else 0.0
```

---

### VariantComparison

Side-by-side comparison of variant performance.

```python
@dataclass
class VariantComparison:
    """Comparison report across multiple variants."""

    comparison_id: str
    period_start: datetime
    period_end: datetime

    # Per-variant metrics
    variant_metrics: Dict[str, PerformanceMetrics]

    # Rankings
    sharpe_ranking: List[str]             # variant_ids sorted by Sharpe
    return_ranking: List[str]             # variant_ids sorted by return
    drawdown_ranking: List[str]           # variant_ids sorted by drawdown (lower better)

    # Delta analysis
    best_variant_id: str
    best_sharpe: float
    worst_variant_id: str
    worst_sharpe: float
    sharpe_spread: float                  # best - worst

    def get_winner(self, metric: str = "sharpe") -> str:
        """Get best performing variant by metric."""
        if metric == "sharpe":
            return self.sharpe_ranking[0]
        elif metric == "return":
            return self.return_ranking[0]
        elif metric == "drawdown":
            return self.drawdown_ranking[0]
        return self.best_variant_id
```

---

### EnsembleConfig

Configuration for ensemble signal aggregation.

```python
@dataclass
class EnsembleConfig:
    """Configuration for ensemble mode."""

    enabled: bool = False

    # Aggregation mode
    aggregation_mode: str = "majority"    # "majority", "weighted", "best_performer"

    # Voting parameters
    voting_threshold: float = 0.5         # % of variants needed for consensus
    weight_by_sharpe: bool = True         # Weight votes by historical Sharpe
    lookback_days: int = 30               # Days of history for Sharpe weighting

    # Capital allocation
    capital_split_mode: str = "single"    # "single", "equal", "proportional"
    # single: trade only best variant
    # equal: split capital equally among variants
    # proportional: allocate by confidence or Sharpe

    # Conflict resolution
    on_conflict: str = "abstain"          # "abstain", "best_performer", "reduce_size"


class AggregationMode(Enum):
    MAJORITY = "majority"                 # >50% agreement required
    WEIGHTED = "weighted"                 # Sharpe-weighted voting
    BEST_PERFORMER = "best_performer"     # Always follow best historical variant


class CapitalSplitMode(Enum):
    SINGLE = "single"                     # All capital to best variant
    EQUAL = "equal"                       # Equal split across variants
    PROPORTIONAL = "proportional"         # Proportional to confidence/Sharpe
```

---

## Entity Relationships

```
                    ┌───────────────────┐
                    │  StrategyVariant  │
                    └───────────────────┘
                             │
                             ▼
                    ┌───────────────────┐
                    │   VariantState    │──────────────────────────────┐
                    └───────────────────┘                              │
                             │                                         │
              ┌──────────────┼──────────────┐                          │
              ▼              ▼              ▼                          │
         Candidate       Signal        Position                        │
              │              │              │                          │
              │              ▼              ▼                          │
              │         Position (0..1)  Order (0..n)                  │
              ▼                                                        ▼
         NewsSummary (0..1)                              ┌─────────────────────┐
              │                                          │ VariantComparison   │
              ▼                                          └─────────────────────┘
         NewsItem (0..n)                                          │
                                                                  ▼
                                                         PerformanceMetrics (n)

Candidate (1) ─────▶ (0..1) MLPrediction
Candidate (1) ─────▶ (1) Indicator
Position (1) ─────▶ (1) LeadingIndicator (for exit monitoring)
```

---

## Enums Summary

```python
# Signal direction
class SignalDirection(Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"

# Position status
class PositionStatus(Enum):
    OPEN = "open"
    CLOSED = "closed"

# News catalyst types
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

# Divergence signals
class DivergenceSignal(Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    NONE = "none"

# Order types
class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"

class OrderDirection(Enum):
    BUY = "buy"
    SELL = "sell"

class OrderStatus(Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"

# Ensemble aggregation modes
class AggregationMode(Enum):
    MAJORITY = "majority"
    WEIGHTED = "weighted"
    BEST_PERFORMER = "best_performer"

# Capital allocation modes
class CapitalSplitMode(Enum):
    SINGLE = "single"
    EQUAL = "equal"
    PROPORTIONAL = "proportional"
```
