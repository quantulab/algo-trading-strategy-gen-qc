---
noteId: "026fef710ab311f19e648d993c6d17ab"
tags: []

---

# Feature Specification: HVLF Lean Strategy with ML & News Intelligence

**Feature Branch**: `001-hvlf-lean-strategy`
**Created**: 2026-02-16
**Status**: Draft
**Input**: User description: "implement the hvlf-pipeline-orchestration.md into a quantconnect lean strategy using clean code, vertical slice architecture with news gathering, ML price prediction, and leading indicator exits"

## Clarifications

### Session 2026-02-16

- Q: Is short selling in scope for this strategy? → A: Yes, both long and short signals are supported.
- Q: What is the maximum aggregate position exposure across all variants combined? → A: 50% maximum aggregate exposure.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Screen HVLF Candidates (Priority: P1)

As a trader, I want the system to automatically screen and identify High Volatility Low Float (HVLF) stock candidates each trading day so that I can focus only on stocks with the highest momentum potential.

**Why this priority**: HVLF screening is the foundation of the entire strategy. Without accurate candidate identification, no trading signals can be generated. This is the entry point for all downstream processing.

**Independent Test**: Can be fully tested by running the screener at market open and verifying it returns a list of stocks meeting HVLF criteria (float < 20M shares, volume > 500K, ATR > 5%, price $1-$20).

**Acceptance Scenarios**:

1. **Given** market opens at 9:30 AM EST, **When** the screener runs 30 minutes after open, **Then** it returns a ranked list of up to 20 HVLF candidates sorted by relative volume.
2. **Given** a stock has float of 15M shares, average volume of 1M, ATR of 8%, and price of $5, **When** the screener evaluates it, **Then** it is included in the candidate list.
3. **Given** a stock has float of 50M shares (exceeds threshold), **When** the screener evaluates it, **Then** it is excluded from the candidate list.

---

### User Story 2 - Gather and Process News for Candidates (Priority: P1)

As a trader, I want the system to gather and analyze news articles, SEC filings, and social sentiment for HVLF candidates so that I can understand the catalyst driving price movement.

**Why this priority**: News catalysts are the primary driver of HVLF moves. Understanding the catalyst helps distinguish sustainable momentum from noise, directly improving signal quality.

**Independent Test**: Can be tested by providing a symbol and verifying the system returns relevant news items with sentiment scores and catalyst classification.

**Acceptance Scenarios**:

1. **Given** an HVLF candidate symbol, **When** news gathering runs, **Then** system retrieves news articles from the past 24 hours with headline, source, timestamp, and relevance score.
2. **Given** news articles for a candidate, **When** sentiment analysis runs, **Then** each article receives a sentiment score (bullish/bearish/neutral) and aggregate sentiment is calculated.
3. **Given** an SEC 8-K filing is detected for a candidate, **When** catalyst classification runs, **Then** the filing is categorized (earnings, FDA approval, contract win, dilution, etc.) with impact assessment.
4. **Given** news article volume spikes for a candidate, **When** news velocity analysis runs, **Then** system calculates mention velocity (articles/hour) and sentiment trend.

---

### User Story 3 - Generate ML-Enhanced Trading Signals (Priority: P1)

As a trader, I want the system to use machine learning models to predict short-term price direction and combine with technical signals so that I can identify higher probability entry points.

**Why this priority**: ML-enhanced signals improve accuracy over pure technical analysis by incorporating multiple data dimensions (price, volume, news, market context) into a unified prediction.

**Independent Test**: Can be tested by providing historical feature data and verifying the model outputs probability scores for price direction with documented accuracy metrics.

**Acceptance Scenarios**:

1. **Given** a candidate with technical indicators and news sentiment, **When** ML prediction runs, **Then** system outputs probability of price increase/decrease over next 1-hour and 4-hour horizons.
2. **Given** ML prediction confidence exceeds 70%, **When** combined with confirming technical signals, **Then** a high-confidence trading signal is generated.
3. **Given** ML prediction conflicts with technical signals, **When** signal generation runs, **Then** signal confidence is reduced and position size is scaled down.
4. **Given** feature inputs are incomplete (missing news data), **When** ML prediction runs, **Then** system uses technical-only fallback model and flags reduced confidence.

---

### User Story 4 - Execute Position Entry with Multi-Factor Risk Management (Priority: P2)

As a trader, I want the system to execute trades with position sizing that accounts for technical risk, news risk, and ML confidence so that I optimize risk-adjusted returns.

**Why this priority**: Multi-factor risk management adapts position size to current conditions, reducing exposure during uncertainty and increasing during high-confidence opportunities.

**Independent Test**: Can be tested by simulating signals with varying confidence levels and news sentiment, verifying position sizes adjust accordingly.

**Acceptance Scenarios**:

1. **Given** a BUY signal with 85% ML confidence and positive news sentiment, **When** position sizing runs, **Then** position size is scaled up to maximum allowed (up to 1.5x base size).
2. **Given** a BUY signal with 60% ML confidence and neutral news, **When** position sizing runs, **Then** position size is reduced to 0.5x base size.
3. **Given** negative news sentiment (dilution announcement, SEC investigation), **When** position sizing runs, **Then** no new long positions are opened regardless of technical signals.
4. **Given** news velocity is extremely high (viral stock), **When** risk assessment runs, **Then** system applies volatility-adjusted stops (wider stops for increased volatility).

---

### User Story 5 - Exit Using Leading Indicators and ML Predictions (Priority: P2)

As a trader, I want the system to exit positions proactively using leading indicators and ML reversal predictions so that I capture profits before momentum exhausts.

**Why this priority**: Leading indicator exits maximize profit capture by anticipating reversals rather than reacting to them. This is critical for HVLF stocks where reversals are swift and violent.

**Independent Test**: Can be tested by simulating open positions and verifying exit signals trigger when leading indicators deteriorate before price drops.

**Acceptance Scenarios**:

1. **Given** an open long position, **When** volume divergence is detected (price making highs but volume declining), **Then** system generates early exit warning and tightens stop to 2%.
2. **Given** an open position, **When** ML model predicts 70%+ probability of reversal in next 30 minutes, **Then** system exits 50% of position immediately.
3. **Given** bid-ask spread widens significantly (2x normal), **When** liquidity analysis runs, **Then** system flags liquidity risk and prepares exit orders.
4. **Given** news sentiment shifts from positive to negative during a position, **When** news monitoring detects the shift, **Then** system exits position within 1 minute.
5. **Given** an open position, **When** RSI divergence (bearish) forms on 5-minute chart, **Then** trailing stop is tightened to 1.5% below current price.

---

### User Story 6 - Manage Open Positions with Dynamic Risk (Priority: P2)

As a trader, I want the system to dynamically adjust stops and targets based on real-time conditions so that I adapt to changing market dynamics.

**Why this priority**: Static stops are suboptimal for HVLF stocks. Dynamic management based on volatility, news flow, and ML predictions improves overall strategy performance.

**Independent Test**: Can be tested by simulating positions through various market conditions and verifying stop/target adjustments follow the defined rules.

**Acceptance Scenarios**:

1. **Given** an open long position at $10 with initial stop at $9.50, **When** price rises to $12 with sustained volume, **Then** trailing stop adjusts to $11.40 (5% below current price).
2. **Given** an open position with 15% profit, **When** ML model shows declining momentum score, **Then** system exits 50% and trails remainder with tight stop.
3. **Given** VIX spikes 20% during a position, **When** market stress is detected, **Then** stops are widened by volatility factor to avoid premature exit.
4. **Given** positive news catalyst emerges during position (upgrade, contract announcement), **When** detected, **Then** profit target is extended by 50%.

---

### User Story 7 - Analyze Market Regime (Priority: P3)

As a trader, I want the system to detect the current market regime (trending/ranging/volatile) so that the strategy can adjust its behavior accordingly.

**Why this priority**: Market regime awareness improves signal quality and reduces whipsaws in unfavorable conditions. This is an enhancement that improves the base strategy.

**Independent Test**: Can be tested by providing historical market data and verifying the regime detector correctly classifies known trending and ranging periods.

**Acceptance Scenarios**:

1. **Given** SPY has risen 5% over 20 days with ADX above 25, **When** regime analysis runs, **Then** market is classified as TRENDING_UP.
2. **Given** SPY has been range-bound with ADX below 20, **When** regime analysis runs, **Then** market is classified as RANGING.
3. **Given** VIX spikes above 30, **When** regime analysis runs, **Then** market is classified as HIGH_VOLATILITY and position sizes are reduced by 50%.

---

### User Story 8 - Backtest Strategy with ML and News Features (Priority: P3)

As a trader, I want to backtest the strategy including ML predictions and historical news sentiment so that I can validate the complete system before deployment.

**Why this priority**: Comprehensive backtesting with all features validates the integrated system and provides realistic performance expectations.

**Independent Test**: Can be tested by running a backtest over a defined historical period with simulated ML predictions and historical news data.

**Acceptance Scenarios**:

1. **Given** historical data from 2020-2023 with news sentiment history, **When** backtest runs, **Then** system produces performance metrics comparing ML-enhanced vs technical-only signals.
2. **Given** backtest includes news-driven exits, **When** results are analyzed, **Then** system shows impact of news exits on overall performance.
3. **Given** backtest completes, **When** feature importance analysis runs, **Then** system ranks which features (technical, news, ML) contributed most to performance.

---

### User Story 9 - Run Multiple Strategy Variants in Parallel (Priority: P2)

As a trader, I want to run multiple HVLF strategy variants with different configurations simultaneously so that I can compare their performance and identify the optimal approach.

**Why this priority**: Running multiple variants allows systematic comparison of different scanner configurations, factor weightings, and ML models without sequential backtesting. This accelerates strategy optimization.

**Independent Test**: Can be tested by configuring 3 variants with different scanner/factor settings and verifying each produces independent signals and performance metrics.

**Acceptance Scenarios**:

1. **Given** a variant configuration with 3 different scanner setups (e.g., TopGainers-only, HotByVolume-only, Combined), **When** the pipeline runs, **Then** each variant executes independently and produces its own candidate list.
2. **Given** multiple variants running in parallel, **When** signals are generated, **Then** each variant produces independent signals based on its configuration without cross-contamination.
3. **Given** all variants complete a backtest period, **When** comparison runs, **Then** system produces a side-by-side performance report showing Sharpe, drawdown, win rate for each variant.
4. **Given** variant A uses ML+News+Technical and variant B uses Technical-only, **When** backtest completes, **Then** system quantifies the performance delta between variants.
5. **Given** an ensemble mode is enabled, **When** variants produce conflicting signals, **Then** system aggregates signals using configurable voting (majority, weighted, or best-performer).
6. **Given** live trading mode with ensemble, **When** a trade decision is needed, **Then** system can either trade the consensus signal or allocate capital proportionally to variant confidence.

---

### Edge Cases

- What happens when no HVLF candidates are found? System logs "No candidates found" and waits for next screening interval.
- How does system handle when a stock halts during an open position? Position is held until trading resumes; stop orders remain active; news monitoring continues.
- What happens if data feed is delayed or unavailable? System skips the current interval and retries; no new positions are opened with stale data.
- How does system handle gap opens against position? Pre-market news analysis evaluates overnight developments; stops may fill at gap price.
- What happens when daily loss limit is reached? System stops opening new positions for the remainder of the day.
- What happens when news API is unavailable? System falls back to technical-only signals with reduced confidence and position sizing.
- How does system handle conflicting news sources? Aggregate sentiment weighted by source credibility; flag high-conflict situations for reduced position size.
- What happens when ML model confidence is very low (<50%)? No signal is generated; system waits for higher confidence setup.
- How does system handle news in languages other than English? Non-English news is excluded from analysis; this is logged for transparency.

## Requirements *(mandatory)*

### Functional Requirements

**Screening & Candidates**
- **FR-001**: System MUST screen stocks for HVLF criteria: float < 20M shares, daily volume > 500K, ATR > 5%, price between $1-$20.
- **FR-002**: System MUST run screening 30 minutes after market open and every 15 minutes during market hours.
- **FR-002a**: System MUST support 10 market cap categories with configurable price/volume thresholds:
  - Nano: $0.001-$0.50, 50K min volume (sub-penny/ultra low price)
  - Micro: $0.50-$2.00, 75K min volume (classic penny stocks)
  - SmallCap: $2.00-$10.00, 100K min volume (low-priced small caps)
  - MidCap: $10.00-$50.00, 200K min volume (medium-priced)
  - LargeCap: $50.00-$200.00, 300K min volume (established stocks)
  - MegaCap: $200.00-$5000.00, 500K min volume (blue chip)
  - AllPenny: $0.001-$5.00, 50K min volume (combined penny)
  - Growth: $5.00-$100.00, 150K min volume (growth sweet spot)
  - BlueChip: $50.00-$5000.00, 400K min volume (institutional grade)
  - All: $1.00-$5000.00, 100K min volume (full market)
- **FR-002b**: System MUST support 11 scanner types per category:
  - TopGainers: Top percent gainers
  - TopLosers: Top percent losers
  - MostActive: Most active by volume
  - HotByVolume: Unusual volume activity
  - HotByPrice: Unusual price movement
  - HotByPriceRange: Price range expansion
  - TopVolumeRate: Highest volume rate of change
  - GainSinceOpen: Top gainers from open
  - LossSinceOpen: Top losers from open
  - HighOpenGap: Gap up from previous close
  - LowOpenGap: Gap down from previous close
- **FR-002c**: System MUST allow combining multiple scanner types for composite screening (e.g., TopGainers + HotByVolume).

**Technical Indicators**
- **FR-003**: System MUST calculate and maintain technical indicators: RSI(14), Bollinger Bands(20,2), VWAP, ATR(14), EMA(9), EMA(21), MACD(12,26,9).
- **FR-004**: System MUST calculate leading indicators: volume divergence, RSI divergence, and bid-ask spread ratio.

**News Intelligence**
- **FR-005**: System MUST gather news articles for candidates from financial news sources within the past 24 hours.
- **FR-006**: System MUST analyze news sentiment and classify each article as bullish, bearish, or neutral with confidence score.
- **FR-007**: System MUST detect and classify SEC filings (8-K, S-3, etc.) as catalysts with impact assessment (positive, negative, dilutive).
- **FR-008**: System MUST monitor news mention velocity (articles per hour) and sentiment trends for candidates.
- **FR-009**: System MUST calculate aggregate news score combining article sentiment, filing impact, and mention velocity.

**Machine Learning Prediction**
- **FR-010**: System MUST generate ML-based price direction predictions for 1-hour and 4-hour horizons.
- **FR-011**: System MUST output prediction confidence as probability (0-100%) for use in signal generation.
- **FR-012**: System MUST combine ML predictions with technical signals using configurable weighting.
- **FR-013**: System MUST support gradient boosting models (XGBoost/LightGBM) with model versioning for 1-hour and 4-hour prediction horizons.
- **FR-014**: System MUST log all ML predictions with actual outcomes for model performance tracking.

**Signal Generation**
- **FR-015**: System MUST generate trading signals based on confluence of technical indicators, news sentiment, and ML predictions.
- **FR-015a**: System MUST support both LONG (buy) and SHORT (sell) signal generation based on scanner type and market conditions.
- **FR-015b**: System MUST use loser scanners (TopLosers, LossSinceOpen, LowOpenGap) to identify short candidates.
- **FR-016**: System MUST assign confidence scores to signals based on agreement between signal sources.

**Risk Management**
- **FR-017**: System MUST enforce maximum risk per trade of 2% of account equity.
- **FR-018**: System MUST enforce maximum position size of 10% of portfolio value per position.
- **FR-018a**: System MUST enforce maximum aggregate position exposure of 50% of portfolio value across all variants combined.
- **FR-019**: System MUST scale position size based on ML confidence (0.5x to 1.5x base size).
- **FR-020**: System MUST block new long positions when negative news catalyst is detected (dilution, SEC investigation, fraud).
- **FR-020a**: System MUST block new short positions when positive news catalyst is detected (earnings beat, FDA approval, major contract).
- **FR-020b**: System MUST verify short availability (shortable status) before generating short signals in live trading.
- **FR-021**: System MUST apply volatility-adjusted stops during high-volatility conditions (VIX > 25).
- **FR-022**: System MUST halt new position entry when daily loss exceeds 5% of starting equity.

**Exit Management**
- **FR-023**: System MUST implement trailing stops that adjust as price moves favorably.
- **FR-024**: System MUST trigger early exit warnings when volume divergence is detected.
- **FR-025**: System MUST exit partial position (50%) when ML reversal probability exceeds 70%.
- **FR-026**: System MUST exit full position within 1 minute when news sentiment shifts to negative during open position.
- **FR-027**: System MUST tighten stops when RSI bearish divergence is detected on intraday timeframe.
- **FR-028**: System MUST monitor bid-ask spread and flag liquidity risk when spread exceeds 2x the 20-bar rolling average spread.

**Tracking & Performance**
- **FR-029**: System MUST track and log all trades with entry price, exit price, exit reason, position size, and P&L.
- **FR-030**: System MUST calculate performance metrics: Sharpe ratio, maximum drawdown, win rate, profit factor.
- **FR-031**: System MUST support backtesting against historical data with simulated news sentiment.
- **FR-032**: System MUST classify market regime using SPY trend, ADX, and VIX levels.

**Architecture**
- **FR-033**: System MUST maintain separate modules for screening, news, ML, signals, execution, and risk following vertical slice architecture.
- **FR-034**: System MUST support feature flag toggles to enable/disable news and ML components independently.

**Multi-Variant Execution**
- **FR-035**: System MUST support defining multiple strategy variants with independent configurations (scanner types, factor weights, ML models).
- **FR-036**: System MUST execute all enabled variants in parallel during each screening cycle.
- **FR-037**: System MUST maintain isolated state per variant (separate candidate lists, signals, positions).
- **FR-038**: System MUST produce independent performance metrics per variant for comparison.
- **FR-039**: System MUST support ensemble aggregation modes: majority voting, weighted voting (by historical Sharpe), and best-performer selection.
- **FR-040**: System MUST generate a variant comparison report showing side-by-side metrics (Sharpe, drawdown, win rate, trade count).
- **FR-041**: System MUST support capital allocation modes: single-variant (trade best), split (equal allocation), or proportional (by confidence/Sharpe).

### Key Entities *(include if feature involves data)*

- **ScannerCategory**: Defines a market cap category with name, min/max price, min volume, and description (Nano, Micro, SmallCap, MidCap, LargeCap, MegaCap, AllPenny, Growth, BlueChip, All).
- **ScannerType**: Defines a scanner type (TopGainers, TopLosers, MostActive, HotByVolume, HotByPrice, HotByPriceRange, TopVolumeRate, GainSinceOpen, LossSinceOpen, HighOpenGap, LowOpenGap).
- **ScannerDefinition**: Combines category and type with specific parameters (name, scanner_type, category, min_price, max_price, min_volume, max_results).
- **ScannerResult**: Contains scanner output with symbol, category, scanner_type, rank, percent_change, volume, and timestamp.
- **Position**: Represents an open or closed trading position with symbol, quantity, entry price, current price, stop price, P&L, exit reason, and status.
- **Signal**: Represents a trading signal with symbol, direction (BUY/SELL/HOLD), confidence score, ML probability, news score, entry price, stop loss, and take profit levels.
- **Candidate**: Represents an HVLF stock candidate with symbol, float, volume, ATR, price, relative volume score, scanner_sources (which scanners identified it), and news summary.
- **Indicator**: Contains calculated technical indicator values for a symbol including RSI, Bollinger Bands, VWAP, ATR, EMAs, MACD, and divergence flags.
- **LeadingIndicator**: Contains leading indicator values: volume divergence, RSI divergence, spread ratio, and composite leading score.
- **NewsItem**: Represents a news article with headline, source, timestamp, sentiment score, relevance score, and catalyst classification.
- **NewsSummary**: Aggregates news for a symbol with article count, aggregate sentiment, catalyst type, mention velocity, and news risk score.
- **MLPrediction**: Contains ML model output with symbol, prediction direction, confidence probability, prediction horizon, model version, and feature importance.
- **Order**: Represents a submitted order with symbol, quantity, order type, limit price, status, and fill information.
- **PerformanceMetrics**: Aggregates backtest/live performance including returns, Sharpe, drawdown, win rate, trade statistics, and feature attribution.
- **StrategyVariant**: Defines a variant configuration with variant_id, name, scanner_config (list of scanner types), factor_weights (technical/news/ml), ml_model_id, enabled flag, and capital_allocation_pct.
- **VariantState**: Contains runtime state per variant including candidates, signals, positions, and cumulative P&L isolated from other variants.
- **VariantComparison**: Contains side-by-side comparison of multiple variants with metrics per variant, ranking by Sharpe, and delta analysis between variants.
- **EnsembleConfig**: Defines ensemble behavior with aggregation_mode (majority/weighted/best), voting_threshold, and capital_split_mode.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: System screens and identifies HVLF candidates within 5 seconds of scheduled screening time.
- **SC-002**: News gathering and sentiment analysis completes within 15 seconds per candidate.
- **SC-003**: ML prediction generates within 2 seconds per candidate after feature preparation.
- **SC-004**: Signal generation processes all candidates and produces signals within 30 seconds per screening cycle.
- **SC-005**: Position sizing calculations respect risk limits 100% of the time (no trade exceeds 2% risk or 10% position size).
- **SC-006**: Backtest produces complete performance report within 10 minutes for 1 year of daily data including ML and news simulation.
- **SC-007**: Strategy achieves Sharpe ratio > 1.2 in backtesting over 2020-2023 period (improvement over technical-only baseline of 1.0).
- **SC-008**: Maximum drawdown does not exceed 18% in backtesting (improvement over technical-only baseline of 20%).
- **SC-009**: Win rate exceeds 55% with average winner larger than average loser.
- **SC-010**: ML-enhanced signals outperform technical-only signals by at least 15% in risk-adjusted returns.
- **SC-011**: News-triggered exits reduce average losing trade size by at least 20%.
- **SC-012**: Leading indicator exits capture at least 10% more profit on winning trades compared to trailing stop only.
- **SC-013**: System logs all trades with complete audit trail for regulatory compliance.
- **SC-014**: System supports running up to 5 strategy variants in parallel without performance degradation (screening cycle < 10 seconds total).
- **SC-015**: Variant comparison report generates within 30 seconds after backtest completion.
- **SC-016**: Ensemble signal aggregation completes within 1 second per screening cycle.

## Assumptions

- User has a QuantConnect account with Lean CLI access configured.
- Historical data for US equities is available through QuantConnect's data library.
- Strategy will trade US equities during regular market hours (9:30 AM - 4:00 PM EST).
- Account has margin capability for short positions (shorts are enabled by default).
- Data resolution of 1-minute bars is sufficient for HVLF trading signals.
- Float data is available through QuantConnect's fundamental data or alternative data source.
- News data is available through a news API or QuantConnect's alternative data.
- Pre-trained ML models are available and versioned; model training occurs offline.
- Historical news sentiment data is available for backtesting purposes.

## Out of Scope

- Options trading or derivatives strategies.
- Cryptocurrency or forex trading.
- After-hours or pre-market trading execution.
- ML model training within the live trading system (training is offline only).
- Multi-account or portfolio-level management across multiple strategies.
- Custom charting or visualization dashboards.
- Real-time options flow analysis (mentioned as leading indicator but implementation deferred).
- Non-English news processing.
