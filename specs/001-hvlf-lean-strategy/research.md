---
noteId: "027a0f200ab411f19e648d993c6d17ab"
tags: []

---

# Research: HVLF Lean Strategy

**Feature**: 001-hvlf-lean-strategy
**Date**: 2026-02-16
**Status**: Complete

## Research Questions & Findings

### 1. QC News Data Availability

**Question**: What alternative data sources does QuantConnect provide for real-time news sentiment?

**Decision**: Use Tiingo News as primary source with rule-based sentiment fallback.

**Rationale**:
- Tiingo News API is available in QuantConnect's alternative data marketplace
- Provides real-time news with timestamps, headlines, and article text
- Covers major financial news sources relevant to HVLF stocks
- Built-in sentiment scoring available through QuantConnect's NLP integration

**Alternatives Considered**:
- **Benzinga News**: Good coverage but higher cost, not essential for HVLF
- **Custom web scraping**: Not permitted in QC environment
- **SEC EDGAR integration**: Available via QC's SEC filings data for 8-K, S-3 detection

**Implementation**:
```python
# In QC Algorithm
self.tiingo = self.AddData(TiingoNews, symbol)
# Access via self.Securities[symbol].Data.GetAll(TiingoNews)
```

---

### 2. ML Model Deployment in QC

**Question**: How to load pre-trained scikit-learn/XGBoost models in QuantConnect?

**Decision**: Use QC ObjectStore with pickle serialization for model loading.

**Rationale**:
- ObjectStore provides persistent storage accessible during backtest and live trading
- Models can be uploaded via QC web interface or API
- Pickle/joblib serialization compatible with scikit-learn ecosystem
- LightGBM preferred over XGBoost for faster inference in QC environment

**Alternatives Considered**:
- **Bundled files**: Limited by QC's file size restrictions
- **ONNX models**: Better portability but requires conversion, added complexity
- **Online training**: Not suitable for QC environment constraints

**Implementation**:
```python
def Initialize(self):
    # Load model from ObjectStore
    if self.ObjectStore.ContainsKey("hvlf_model_1h.pkl"):
        model_bytes = self.ObjectStore.ReadBytes("hvlf_model_1h.pkl")
        self.model_1h = pickle.loads(model_bytes)
    else:
        self.model_1h = None  # Fallback to technical-only
```

**Model Training Strategy**:
- Train models offline using historical data
- Features: technical indicators, volume metrics, time features
- Target: 1-hour and 4-hour price direction (up/down/neutral)
- Validation: Walk-forward optimization, 6-month training / 1-month test
- Upload to ObjectStore before deployment

---

### 3. Float Data Source

**Question**: How to access float/shares outstanding data in QuantConnect?

**Decision**: Use QC Fundamental Data with CoarseFundamental and FineFundamental selection.

**Rationale**:
- `SharesOutstanding` available in FineFundamental
- Float can be approximated as `SharesOutstanding - InstitutionalHoldings`
- Updated daily, sufficient for HVLF screening
- No additional data subscription required

**Alternatives Considered**:
- **Third-party float data**: More accurate but adds cost and complexity
- **Manual float list**: Static, requires maintenance
- **Market cap proxy**: Less accurate but simpler

**Implementation**:
```python
def FineSelection(self, fine):
    # Approximate float calculation
    for stock in fine:
        shares_out = stock.CompanyProfile.SharesOutstanding
        inst_holdings = stock.SecurityReference.InstitutionalOwnedSharesPercent * shares_out
        float_shares = shares_out - inst_holdings

        if float_shares < 20_000_000:  # < 20M float
            candidates.append(stock)
```

**Limitation**: Float approximation may not capture locked-up shares, insider holdings accurately. For production, consider supplementing with third-party float data during market hours.

---

### 4. Leading Indicator Implementation

**Question**: Best approach for volume divergence and RSI divergence detection in QC's indicator framework?

**Decision**: Custom indicator classes extending QC's IndicatorBase with rolling window analysis.

**Rationale**:
- QC provides `RollingWindow` for efficient historical data tracking
- Custom indicators can be registered with `RegisterIndicator` for automatic updates
- Divergence detection requires comparing indicator peaks/troughs with price peaks/troughs

**Alternatives Considered**:
- **Manual history requests**: Works but less efficient, more code
- **Third-party TA library**: Not compatible with QC's streaming architecture

**Implementation - Volume Divergence**:
```python
class VolumeDivergence:
    def __init__(self, algorithm, symbol, lookback=20):
        self.price_highs = RollingWindow[float](lookback)
        self.volume_at_highs = RollingWindow[float](lookback)

    def Update(self, price, volume):
        # Detect: price making higher highs but volume declining
        if len(self.price_highs) >= 2:
            if price > self.price_highs[0] and volume < self.volume_at_highs[0]:
                return DivergenceSignal.BEARISH
        return DivergenceSignal.NONE
```

**Implementation - RSI Divergence**:
```python
class RSIDivergence:
    def __init__(self, algorithm, symbol, period=14, lookback=10):
        self.rsi = algorithm.RSI(symbol, period, Resolution.Minute)
        self.price_window = RollingWindow[float](lookback)
        self.rsi_window = RollingWindow[float](lookback)

    def DetectDivergence(self):
        # Bearish: price higher high, RSI lower high
        # Bullish: price lower low, RSI higher low
        pass
```

---

### 5. News Sentiment Fallback

**Question**: What happens when news API is unavailable? Design graceful degradation path.

**Decision**: Three-tier fallback system with feature flags.

**Rationale**:
- News unavailability should not halt trading
- Technical-only signals still provide value
- Confidence scoring adjusts based on available data sources

**Fallback Tiers**:

| Tier | Condition | Behavior | Confidence Multiplier |
|------|-----------|----------|----------------------|
| 1 | News API available | Full ML + News + Technical | 1.0x |
| 2 | News API unavailable | ML + Technical only | 0.8x |
| 3 | ML model unavailable | Technical only | 0.6x |

**Implementation**:
```python
class SignalGenerator:
    def __init__(self, algorithm):
        self.news_enabled = True
        self.ml_enabled = True

    def generate_signal(self, candidate):
        confidence_multiplier = 1.0

        # Try news sentiment
        news_score = None
        if self.news_enabled:
            try:
                news_score = self.news_analyzer.get_sentiment(candidate.symbol)
            except Exception:
                self.news_enabled = False
                confidence_multiplier *= 0.8

        # Try ML prediction
        ml_prediction = None
        if self.ml_enabled:
            try:
                ml_prediction = self.ml_predictor.predict(candidate)
            except Exception:
                self.ml_enabled = False
                confidence_multiplier *= 0.75

        # Always available: technical signals
        technical_signal = self.technical_analyzer.analyze(candidate)

        return self.combine_signals(
            technical_signal,
            news_score,
            ml_prediction,
            confidence_multiplier
        )
```

---

### 6. Short Selling Implementation

**Question**: How to verify short availability and handle borrow constraints in QuantConnect?

**Decision**: Use QC's built-in shortable provider with IB borrow rate data when available.

**Rationale**:
- QuantConnect provides `Shortable` property on securities for live trading
- Interactive Brokers integration includes real-time shortable status and borrow rates
- For backtesting, assume all stocks are shortable (historical borrow data limited)
- Apply position sizing discount for hard-to-borrow stocks

**Alternatives Considered**:
- **Third-party shortable lists**: More accurate but requires additional integration
- **Assume always shortable**: Simple but unrealistic for illiquid HVLF stocks
- **Disable shorts for illiquid**: Conservative but misses opportunities

**Implementation**:
```python
def can_short(self, symbol) -> bool:
    """Check if symbol is shortable in live trading."""
    if self.LiveMode:
        security = self.Securities[symbol]
        # Check IB shortable status
        if hasattr(security, 'Shortable'):
            return security.Shortable
        return False  # Conservative default
    else:
        # Backtesting: assume shortable for liquid stocks
        return True

def get_borrow_rate(self, symbol) -> float:
    """Get annualized borrow rate for shorting."""
    if self.LiveMode and hasattr(self.Securities[symbol], 'ShortableRate'):
        return self.Securities[symbol].ShortableRate
    return 0.0  # Assume no borrow cost in backtest
```

**Short Signal Generation**:
- Use loser scanners (TopLosers, LossSinceOpen, LowOpenGap) to identify short candidates
- Apply same ML and news filters but with inverted sentiment logic
- Block shorts when positive news catalyst detected (FR-020a)
- Verify shortable status before generating live short signals (FR-020b)

**Risk Considerations**:
- Unlimited loss potential on shorts - use tighter stops (1.5x ATR vs 2x for longs)
- Short squeeze risk on HVLF stocks - monitor relative short interest if available
- Borrow recall risk in live trading - size positions conservatively

---

## Additional Research Findings

### QC Best Practices for HVLF Strategy

1. **Universe Selection Frequency**: Use `self.UniverseSettings.Resolution = Resolution.Minute` for intraday HVLF trading, but screen candidates less frequently (every 15 minutes) to avoid overhead.

2. **Data Warmup**: Require 30-day warmup for technical indicators: `self.SetWarmUp(30, Resolution.Daily)`

3. **Slippage Model**: Use `self.SetSlippageModel(VolumeSlippageModel())` for realistic HVLF fills where spread and slippage matter.

4. **Risk Model**: Implement custom risk model for position sizing: account for ATR-based stops, not fixed percentage.

5. **Logging Strategy**: Use `self.Debug()` sparingly in production; prefer structured logging to ObjectStore for post-analysis.

### Feature Flags Design

```python
class FeatureFlags:
    NEWS_ENABLED = True
    ML_ENABLED = True
    LEADING_INDICATORS_ENABLED = True
    SOCIAL_SENTIMENT_ENABLED = False  # Deferred

    @classmethod
    def from_parameters(cls, algorithm):
        cls.NEWS_ENABLED = algorithm.GetParameter("news_enabled", True)
        cls.ML_ENABLED = algorithm.GetParameter("ml_enabled", True)
```

---

## Summary

All research questions resolved. Key decisions:

| Question | Decision |
|----------|----------|
| News Data | Tiingo News via QC Alternative Data |
| ML Models | ObjectStore + pickle serialization |
| Float Data | FineFundamental approximation |
| Leading Indicators | Custom classes with RollingWindow |
| Fallback Strategy | Three-tier graceful degradation |
| Short Selling | QC Shortable provider + IB integration for live trading |

Ready for Phase 1: Design & Contracts.
