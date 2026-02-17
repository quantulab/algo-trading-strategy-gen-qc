---
noteId: "027d3c500ab411f19e648d993c6d17ab"
tags: []

---

# Tasks: HVLF Lean Strategy with ML & News Intelligence

**Input**: Design documents from `/specs/001-hvlf-lean-strategy/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Not explicitly requested in specification. Implementation tasks only.

**Organization**: Tasks grouped by user story for independent implementation and testing.

---

## Summary

| Phase | User Story | Tasks | Description |
|-------|-----------|-------|-------------|
| 1 | - | T001-T005 (5) | Setup & Directory Structure |
| 2 | - | T006-T021 (16) | Foundational Models & Scanner Framework |
| 3 | US1 | T022-T044 (23) | Screen HVLF Candidates (11 Scanner Types) |
| 4 | US2 | T045-T056 (12) | News Gathering & Sentiment |
| 5 | US3 | T057-T069 (13) | ML-Enhanced Trading Signals |
| 6 | US4 | T070-T083 (14) | Position Entry & Multi-Factor Risk |
| 7 | US5 | T084-T096 (13) | Leading Indicator Exits |
| 8 | US6 | T097-T106 (10) | Dynamic Stop Management |
| 9 | US7 | T107-T115 (9) | Market Regime Detection |
| 10 | US8 | T116-T125 (10) | Backtest Validation |
| 11 | US9 | T126-T151 (26) | Multi-Variant Parallel Execution |
| 12 | - | T152-T158 (7) | Polish & Integration |

**Total: 158 tasks**

---

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and vertical slice directory structure

- [x] T001 Create HVLF project directory structure per plan.md in src/qc/hvlf/
- [x] T002 [P] Create package __init__.py files for all vertical slice directories
- [x] T003 [P] Create shared enums and types in src/qc/hvlf/models/__init__.py
- [x] T004 [P] Create FeatureFlags configuration class in src/qc/hvlf/config.py
- [x] T005 Create main QCAlgorithm entry point skeleton in src/qc/hvlf/main.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core data models, scanner framework, and base infrastructure that ALL user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

### Scanner Framework Models

- [x] T006 [P] Create ScannerCategory enum with 10 categories (Nano, Micro, SmallCap, etc.) in src/qc/hvlf/models/scanner.py
- [x] T007 [P] Create ScannerType enum with 11 types (TopGainers, MostActive, etc.) in src/qc/hvlf/models/scanner.py
- [x] T008 [P] Create CategoryInfo dataclass with price/volume thresholds in src/qc/hvlf/models/scanner.py
- [x] T009 [P] Create CATEGORY_CONFIG dictionary with all 10 category configurations in src/qc/hvlf/models/scanner.py
- [x] T010 [P] Create ScannerDefinition dataclass with from_category() and get_hvlf_scanners() in src/qc/hvlf/models/scanner.py
- [x] T011 [P] Create ScannerResult dataclass with rank and scanner tracking in src/qc/hvlf/models/scanner.py

### Core Trading Models

- [x] T012 [P] Create Candidate dataclass with scanner_sources tracking in src/qc/hvlf/models/candidate.py
- [x] T013 [P] Create Signal dataclass and SignalDirection enum (BUY/SELL/HOLD) in src/qc/hvlf/models/signal.py
- [x] T014 [P] Create Position dataclass with long/short support (positive/negative quantity) in src/qc/hvlf/models/position.py
- [x] T015 [P] Create Order dataclass and Order enums in src/qc/hvlf/models/order.py
- [x] T016 [P] Create Indicator dataclass in src/qc/hvlf/models/indicator.py

### Screening Infrastructure

- [x] T017 [P] Create HVLF screening criteria constants in src/qc/hvlf/screening/criteria.py
- [x] T018 Implement TechnicalIndicators class with RSI, MACD, BB, EMA, VWAP, ATR in src/qc/hvlf/indicators/technical.py
- [x] T019 Wire up main.py Initialize() with warmup, scheduling, and universe selection in src/qc/hvlf/main.py

### Short Selling Infrastructure

- [x] T020 [P] Implement can_short() method checking IB shortable status in src/qc/hvlf/risk/manager.py
- [x] T021 [P] Implement get_borrow_rate() method for short positions in src/qc/hvlf/risk/manager.py

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Screen HVLF Candidates (Priority: P1)

**Goal**: Automatically screen and identify HVLF stock candidates using 11 scanner types across 10 market cap categories

**Independent Test**: Run screener at market open and verify it returns ranked list of candidates from multiple scanner types (TopGainers, HotByVolume, GainSinceOpen, etc.)

### Scanner Implementation for User Story 1

- [x] T022 [US1] Implement ScannerManager class to orchestrate multiple scanners in src/qc/hvlf/screening/scanner_manager.py
- [x] T023 [US1] Implement base scanner interface/protocol in src/qc/hvlf/screening/scanners/__init__.py
- [x] T024 [P] [US1] Implement TopGainers scanner (TopPercentGain) in src/qc/hvlf/screening/scanners/gainers.py
- [x] T025 [P] [US1] Implement TopLosers scanner (for short candidates) in src/qc/hvlf/screening/scanners/losers.py
- [x] T026 [P] [US1] Implement MostActive scanner in src/qc/hvlf/screening/scanners/active.py
- [x] T027 [P] [US1] Implement HotByVolume scanner in src/qc/hvlf/screening/scanners/hot_volume.py
- [x] T028 [P] [US1] Implement HotByPrice scanner in src/qc/hvlf/screening/scanners/hot_price.py
- [x] T029 [P] [US1] Implement HotByPriceRange scanner in src/qc/hvlf/screening/scanners/price_range.py
- [x] T030 [P] [US1] Implement TopVolumeRate scanner in src/qc/hvlf/screening/scanners/volume_rate.py
- [x] T031 [P] [US1] Implement GainSinceOpen scanner in src/qc/hvlf/screening/scanners/open_gain.py
- [x] T032 [P] [US1] Implement LossSinceOpen scanner (for short candidates) in src/qc/hvlf/screening/scanners/open_loss.py
- [x] T033 [P] [US1] Implement HighOpenGap scanner in src/qc/hvlf/screening/scanners/gap_up.py
- [x] T034 [P] [US1] Implement LowOpenGap scanner (for short candidates) in src/qc/hvlf/screening/scanners/gap_down.py

### HVLF Screener Implementation

- [x] T035 [US1] Implement HVLFScreener class combining multiple scanners in src/qc/hvlf/screening/screener.py
- [x] T036 [US1] Implement CoarseUniverseSelection filter for price/volume by category in src/qc/hvlf/screening/screener.py
- [x] T037 [US1] Implement FineUniverseSelection filter for float estimation in src/qc/hvlf/screening/screener.py
- [x] T038 [US1] Implement merge_scanner_results() to dedupe and rank candidates in src/qc/hvlf/screening/screener.py
- [x] T039 [US1] Implement multi-scanner confidence boost (candidates in 2+ scanners) in src/qc/hvlf/screening/screener.py
- [x] T040 [US1] Implement ATR calculation and filtering in src/qc/hvlf/screening/screener.py
- [x] T041 [US1] Implement get_hvlf_scanners() for default HVLF scanner configuration in src/qc/hvlf/screening/screener.py
- [x] T042 [US1] Implement separate long/short candidate lists based on scanner type in src/qc/hvlf/screening/screener.py
- [x] T043 [US1] Wire screener to main.py with 15-minute scheduled screening in src/qc/hvlf/main.py
- [x] T044 [US1] Add logging for scanner results with category/type breakdown in src/qc/hvlf/screening/screener.py

**Checkpoint**: User Story 1 complete - multi-scanner HVLF screening operational (long & short candidates)

---

## Phase 4: User Story 2 - Gather and Process News for Candidates (Priority: P1)

**Goal**: Gather news articles, SEC filings, and analyze sentiment for HVLF candidates

**Independent Test**: Provide a symbol and verify system returns news items with sentiment scores and catalyst classification

### Implementation for User Story 2

- [x] T045 [P] [US2] Create NewsItem dataclass in src/qc/hvlf/models/news.py
- [x] T046 [P] [US2] Create NewsSummary dataclass with aggregation fields in src/qc/hvlf/models/news.py
- [x] T047 [P] [US2] Create CatalystType enum (EARNINGS, FDA_APPROVAL, OFFERING, etc.) in src/qc/hvlf/models/news.py
- [x] T048 [US2] Implement NewsAggregator class with Tiingo data integration in src/qc/hvlf/news/aggregator.py
- [x] T049 [US2] Implement get_news() method for retrieving articles by symbol in src/qc/hvlf/news/aggregator.py
- [x] T050 [US2] Implement SentimentAnalyzer with rule-based keyword scoring in src/qc/hvlf/news/sentiment.py
- [x] T051 [US2] Implement CatalystClassifier for SEC filing detection in src/qc/hvlf/news/catalyst.py
- [x] T052 [US2] Implement get_summary() aggregation method in src/qc/hvlf/news/aggregator.py
- [x] T053 [US2] Implement is_available property with fallback handling in src/qc/hvlf/news/aggregator.py
- [x] T054 [US2] Implement mention_velocity calculation (articles/hour) in src/qc/hvlf/news/aggregator.py
- [x] T055 [US2] Implement has_negative_catalyst and has_positive_catalyst flags in src/qc/hvlf/news/aggregator.py
- [x] T056 [US2] Wire NewsAggregator to main.py for candidate enrichment in src/qc/hvlf/main.py

**Checkpoint**: User Story 2 complete - news sentiment available for candidates

---

## Phase 5: User Story 3 - Generate ML-Enhanced Trading Signals (Priority: P1)

**Goal**: Use ML models to predict price direction and combine with technical signals for higher probability entries

**Independent Test**: Provide historical feature data and verify model outputs probability scores with confidence metrics

### Implementation for User Story 3

- [x] T057 [P] [US3] Create MLPrediction dataclass in src/qc/hvlf/models/prediction.py
- [x] T058 [US3] Implement FeatureEngineering class for feature extraction in src/qc/hvlf/ml/features.py
- [x] T059 [US3] Implement extract_features() with technical + news features in src/qc/hvlf/ml/features.py
- [x] T060 [US3] Implement MLPredictor class with ObjectStore model loading in src/qc/hvlf/ml/predictor.py
- [x] T061 [US3] Implement predict() method for 1h and 4h horizons with logging in src/qc/hvlf/ml/predictor.py
- [x] T062 [US3] Implement fallback when model unavailable (technical-only) in src/qc/hvlf/ml/predictor.py
- [x] T063 [US3] Implement ConfluenceScorer for combining signals in src/qc/hvlf/signals/confluence.py
- [x] T064 [US3] Implement SignalGenerator class with multi-factor scoring in src/qc/hvlf/signals/generator.py
- [x] T065 [US3] Implement generate() method combining technical, news, ML in src/qc/hvlf/signals/generator.py
- [x] T066 [US3] Implement long signal generation for TopGainers/HighOpenGap candidates in src/qc/hvlf/signals/generator.py
- [x] T067 [US3] Implement short signal generation for TopLosers/LowOpenGap candidates in src/qc/hvlf/signals/generator.py
- [x] T068 [US3] Add confidence multiplier based on source agreement in src/qc/hvlf/signals/generator.py
- [x] T069 [US3] Wire SignalGenerator to main.py screening cycle in src/qc/hvlf/main.py

**Checkpoint**: User Story 3 complete - ML-enhanced signals generated for candidates (long & short)

---

## Phase 6: User Story 4 - Execute Position Entry with Multi-Factor Risk Management (Priority: P2)

**Goal**: Execute trades with position sizing that accounts for technical risk, news risk, and ML confidence

**Independent Test**: Simulate signals with varying confidence levels and verify position sizes adjust accordingly (0.5x to 1.5x)

### Implementation for User Story 4

- [x] T070 [US4] Implement PositionSizer class with risk-based sizing in src/qc/hvlf/execution/sizing.py
- [x] T071 [US4] Implement calculate() with 2% max risk per trade in src/qc/hvlf/execution/sizing.py
- [x] T072 [US4] Implement confidence multiplier scaling (0.5x to 1.5x) in src/qc/hvlf/execution/sizing.py
- [x] T073 [US4] Implement 10% max position size constraint per position in src/qc/hvlf/execution/sizing.py
- [x] T074 [US4] Implement 50% max aggregate exposure constraint across all variants in src/qc/hvlf/execution/sizing.py
- [x] T075 [US4] Implement RiskManager class in src/qc/hvlf/risk/manager.py
- [x] T076 [US4] Implement assess() for pre-trade risk check in src/qc/hvlf/risk/manager.py
- [x] T077 [US4] Implement negative news catalyst blocking for longs in src/qc/hvlf/risk/manager.py
- [x] T078 [US4] Implement positive news catalyst blocking for shorts in src/qc/hvlf/risk/manager.py
- [x] T079 [US4] Implement shortable status verification for short signals in src/qc/hvlf/risk/manager.py
- [x] T080 [US4] Implement daily loss limit check (5%) in src/qc/hvlf/risk/manager.py
- [x] T081 [US4] Implement OrderExecutor class with QC order submission in src/qc/hvlf/execution/executor.py
- [x] T082 [US4] Implement execute_entry() with position tracking for long/short in src/qc/hvlf/execution/executor.py
- [x] T083 [US4] Wire execution components to main.py OnData handler in src/qc/hvlf/main.py

**Checkpoint**: User Story 4 complete - positions entered with multi-factor risk management (long & short)

---

## Phase 7: User Story 5 - Exit Using Leading Indicators and ML Predictions (Priority: P2)

**Goal**: Exit positions proactively using leading indicators and ML reversal predictions to capture profits before momentum exhausts

**Independent Test**: Simulate open positions and verify exit signals trigger when leading indicators deteriorate

### Implementation for User Story 5

- [x] T084 [P] [US5] Create LeadingIndicator dataclass and DivergenceSignal enum in src/qc/hvlf/models/indicator.py
- [x] T085 [US5] Implement LeadingIndicators class in src/qc/hvlf/indicators/leading.py
- [x] T086 [US5] Implement volume divergence detection with RollingWindow in src/qc/hvlf/indicators/leading.py
- [x] T087 [US5] Implement RSI divergence detection in src/qc/hvlf/indicators/leading.py
- [x] T088 [US5] Implement bid-ask spread monitoring in src/qc/hvlf/indicators/leading.py
- [x] T089 [US5] Implement composite_leading_score calculation in src/qc/hvlf/indicators/leading.py
- [x] T090 [US5] Implement has_exit_warning property for longs (bearish divergence) in src/qc/hvlf/indicators/leading.py
- [x] T091 [US5] Implement has_exit_warning property for shorts (bullish divergence) in src/qc/hvlf/indicators/leading.py
- [x] T092 [US5] Add ML reversal prediction trigger (70%+ probability) in src/qc/hvlf/signals/generator.py
- [x] T093 [US5] Implement partial exit (50%) on reversal signal in src/qc/hvlf/execution/executor.py
- [x] T094 [US5] Implement news sentiment shift exit (within 1 minute) in src/qc/hvlf/execution/executor.py
- [x] T095 [US5] Implement cover short on positive news catalyst in src/qc/hvlf/execution/executor.py
- [x] T096 [US5] Wire leading indicators to position monitoring in src/qc/hvlf/main.py

**Checkpoint**: User Story 5 complete - proactive exits using leading indicators (long & short)

---

## Phase 8: User Story 6 - Manage Open Positions with Dynamic Risk (Priority: P2)

**Goal**: Dynamically adjust stops and targets based on real-time conditions (volatility, news, ML predictions)

**Independent Test**: Simulate positions through various market conditions and verify stop/target adjustments follow rules

### Implementation for User Story 6

- [x] T097 [US6] Implement StopManager class in src/qc/hvlf/risk/stops.py
- [x] T098 [US6] Implement get_initial_stop() with ATR-based calculation for long/short in src/qc/hvlf/risk/stops.py
- [x] T099 [US6] Implement get_trailing_stop() with 5% trail rule (above for shorts, below for longs) in src/qc/hvlf/risk/stops.py
- [x] T100 [US6] Implement should_tighten_stop() based on leading indicators in src/qc/hvlf/risk/stops.py
- [x] T101 [US6] Implement volatility-adjusted stops (VIX > 25 widening) in src/qc/hvlf/risk/stops.py
- [x] T102 [US6] Implement profit target extension on positive catalyst (long) / negative catalyst (short) in src/qc/hvlf/risk/stops.py
- [x] T103 [US6] Implement tighter stops for shorts (1.5x ATR vs 2x for longs) in src/qc/hvlf/risk/stops.py
- [x] T104 [US6] Implement update_stop() in OrderExecutor for stop updates in src/qc/hvlf/execution/executor.py
- [x] T105 [US6] Implement 50% partial exit on declining momentum score in src/qc/hvlf/execution/executor.py
- [x] T106 [US6] Wire stop management to OnData position monitoring in src/qc/hvlf/main.py

**Checkpoint**: User Story 6 complete - dynamic stop/target management active (long & short)

---

## Phase 9: User Story 7 - Analyze Market Regime (Priority: P3)

**Goal**: Detect market regime (trending/ranging/volatile) and adjust strategy behavior accordingly

**Independent Test**: Provide historical market data and verify regime detector correctly classifies trending/ranging periods

### Implementation for User Story 7

- [x] T107 [US7] Implement RegimeDetector class in src/qc/hvlf/risk/regime.py
- [x] T108 [US7] Add SPY trend analysis with SMA50/SMA200 in src/qc/hvlf/risk/regime.py
- [x] T109 [US7] Add ADX-based trend strength detection in src/qc/hvlf/risk/regime.py
- [x] T110 [US7] Add VIX level monitoring in src/qc/hvlf/risk/regime.py
- [x] T111 [US7] Implement detect() returning regime classification (TRENDING_UP/DOWN, RANGING, HIGH_VOLATILITY) in src/qc/hvlf/risk/regime.py
- [x] T112 [US7] Implement should_reduce_exposure() for high volatility in src/qc/hvlf/risk/regime.py
- [x] T113 [US7] Implement should_favor_shorts() in downtrending regime in src/qc/hvlf/risk/regime.py
- [x] T114 [US7] Implement should_favor_longs() in uptrending regime in src/qc/hvlf/risk/regime.py
- [x] T115 [US7] Wire regime detection to position sizing multiplier in src/qc/hvlf/main.py

**Checkpoint**: User Story 7 complete - strategy adapts to market regime

---

## Phase 10: User Story 8 - Backtest Strategy with ML and News Features (Priority: P3)

**Goal**: Backtest complete system with ML predictions and historical news sentiment for validation

**Independent Test**: Run backtest over 2020-2023 period and verify performance metrics comparing ML-enhanced vs technical-only

### Implementation for User Story 8

- [x] T116 [P] [US8] Create PerformanceMetrics dataclass in src/qc/hvlf/models/metrics.py
- [x] T117 [US8] Implement performance tracking in main.py OnEndOfAlgorithm in src/qc/hvlf/main.py
- [x] T118 [US8] Add trade logging with entry/exit/reason/P&L for long and short trades in src/qc/hvlf/main.py
- [x] T119 [US8] Implement Sharpe, Sortino, max drawdown calculations in src/qc/hvlf/models/metrics.py
- [x] T120 [US8] Implement feature attribution tracking (ML/News/Technical) in src/qc/hvlf/models/metrics.py
- [x] T121 [US8] Implement long vs short performance breakdown in src/qc/hvlf/models/metrics.py
- [x] T122 [US8] Add backtest parameter for ML/News toggle comparison in src/qc/hvlf/main.py
- [x] T123 [US8] Add backtest parameter for shorts_enabled toggle in src/qc/hvlf/main.py
- [x] T124 [US8] Create backtest configuration for 2020-2023 period in src/qc/hvlf/main.py
- [x] T125 [US8] Implement feature importance ranking output in src/qc/hvlf/models/metrics.py

**Checkpoint**: User Story 8 complete - full backtest validation available

---

## Phase 11: User Story 9 - Run Multiple Strategy Variants in Parallel (Priority: P2)

**Goal**: Run multiple HVLF strategy variants in parallel with different configurations and compare results

**Independent Test**: Configure 3 variants with different scanner/factor settings and verify each produces independent performance metrics

### Variant Framework Models

- [x] T126 [P] [US9] Create StrategyVariant dataclass in src/qc/hvlf/models/variant.py
- [x] T127 [P] [US9] Create VariantState dataclass in src/qc/hvlf/models/variant.py
- [x] T128 [P] [US9] Create VariantComparison dataclass in src/qc/hvlf/models/variant.py
- [x] T129 [P] [US9] Create EnsembleConfig dataclass and enums (AggregationMode, CapitalSplitMode) in src/qc/hvlf/models/variant.py
- [x] T130 [P] [US9] Create VARIANT_PRESETS dictionary (technical-only, ml-enhanced, news-driven) in src/qc/hvlf/models/variant.py

### Variant Execution Engine

- [x] T131 [US9] Implement VariantManager class in src/qc/hvlf/variants/manager.py
- [x] T132 [US9] Implement load_variants() from YAML config in src/qc/hvlf/variants/manager.py
- [x] T133 [US9] Implement execute_all_variants() parallel runner in src/qc/hvlf/variants/manager.py
- [x] T134 [US9] Implement isolated VariantState per variant in src/qc/hvlf/variants/manager.py
- [x] T135 [US9] Implement variant-specific screener configuration in src/qc/hvlf/variants/manager.py
- [x] T136 [US9] Implement variant-specific long/short bias configuration in src/qc/hvlf/variants/manager.py
- [x] T137 [US9] Implement variant-specific factor weights in src/qc/hvlf/variants/manager.py

### Ensemble Aggregation

- [x] T138 [US9] Implement EnsembleAggregator class in src/qc/hvlf/variants/ensemble.py
- [x] T139 [US9] Implement majority_vote() signal aggregation in src/qc/hvlf/variants/ensemble.py
- [x] T140 [US9] Implement weighted_vote() with Sharpe weighting in src/qc/hvlf/variants/ensemble.py
- [x] T141 [US9] Implement best_performer_vote() selection in src/qc/hvlf/variants/ensemble.py
- [x] T142 [US9] Implement capital allocation by split mode (single/equal/proportional) in src/qc/hvlf/variants/ensemble.py
- [x] T143 [US9] Implement aggregate exposure check across all variants (50% max) in src/qc/hvlf/variants/ensemble.py

### Variant Comparison & Reporting

- [x] T144 [US9] Implement VariantComparator class in src/qc/hvlf/variants/comparator.py
- [x] T145 [US9] Implement compare_variants() generating VariantComparison in src/qc/hvlf/variants/comparator.py
- [x] T146 [US9] Implement ranking by Sharpe, return, drawdown in src/qc/hvlf/variants/comparator.py
- [x] T147 [US9] Implement generate_comparison_report() text output in src/qc/hvlf/variants/comparator.py

### Integration

- [x] T148 [US9] Create variants/ directory structure in src/qc/hvlf/variants/
- [x] T149 [US9] Create default variants.yaml configuration file in src/qc/hvlf/config/
- [x] T150 [US9] Wire VariantManager to main.py Initialize() in src/qc/hvlf/main.py
- [x] T151 [US9] Add variant comparison to OnEndOfAlgorithm in src/qc/hvlf/main.py

**Checkpoint**: User Story 9 complete - multi-variant parallel execution operational

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Final integration, cleanup, and documentation

- [x] T152 [P] Add comprehensive logging throughout all vertical slices
- [x] T153 [P] Implement graceful degradation for all feature flags in src/qc/hvlf/main.py
- [x] T154 Verify all interface contracts are implemented correctly
- [x] T155 Add edge case handling (no candidates, halts, data gaps) in src/qc/hvlf/main.py
- [x] T156 Verify short selling works correctly in backtest mode in src/qc/hvlf/main.py
- [x] T157 Run Lean CLI backtest to verify compilation in src/qc/hvlf/
- [ ] T158 Run quickstart.md validation steps (requires market data subscription)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **User Stories (Phase 3-11)**: All depend on Foundational phase completion
  - US1-US3 (P1): Can proceed in sequence or parallel
  - US4-US6, US9 (P2): Depend on US1-US3 for signals
  - US7-US8 (P3): Can proceed after US4-US6
- **Polish (Phase 12)**: Depends on all user stories complete

### User Story Dependencies

```
           ┌──────────────────────────────────────┐
           │         Foundational (Phase 2)       │
           └──────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
   ┌─────────┐          ┌─────────┐          ┌─────────┐
   │   US1   │          │   US2   │          │   US3   │
   │Screening│◀────────▶│  News   │◀────────▶│ ML/Sig  │
   └─────────┘          └─────────┘          └─────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              ▼
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
   ┌─────────┐          ┌─────────┐          ┌─────────┐
   │   US4   │          │   US5   │          │   US6   │
   │Execution│◀────────▶│Lead Exit│◀────────▶│ Stops   │
   └─────────┘          └─────────┘          └─────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              ▼
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
   ┌─────────┐          ┌─────────┐          ┌─────────┐
   │   US7   │          │   US8   │          │   US9   │
   │ Regime  │          │Backtest │          │Variants │
   └─────────┘          └─────────┘          └─────────┘
```

### Parallel Opportunities

**Within Phase 2 (Foundational)**:
- T006-T011 (scanner models) can all run in parallel
- T012-T016 (trading models) can all run in parallel
- T020-T021 (short selling infra) can run in parallel

**Within Phase 3 (US1 - Screening)**:
- T024-T034 (individual scanner implementations) can all run in parallel

**Within User Stories**:
- T045, T046, T047 (US2 news models) can run in parallel
- T084 (US5 indicator models) can run in parallel with US5 implementation
- T116 (US8 metrics model) can run in parallel with US8 implementation
- T126-T130 (US9 variant models) can all run in parallel

**Across User Stories** (with team capacity):
- US1, US2, US3 can be developed in parallel after foundational
- US4, US5, US6, US9 can be developed in parallel after P1 stories

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL)
3. Complete Phase 3: User Story 1 (Screening)
4. **STOP and VALIDATE**: Run Lean backtest - verify candidates are screened
5. Deploy/demo if ready - technical-only screening MVP

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 (Screening) → Test → Basic screening MVP (long + short candidates)
3. Add US2 (News) → Test → News-enhanced candidates
4. Add US3 (ML/Signals) → Test → Full signal generation MVP (long + short)
5. Add US4 (Execution) → Test → Live trading capable (long + short)
6. Add US5-US6 (Exits/Stops) → Test → Complete trading system
7. Add US9 (Variants) → Test → Multi-variant comparison
8. Add US7-US8 (Regime/Backtest) → Test → Production-ready

### Suggested MVP Scope

**Minimal MVP**: Phase 1 + Phase 2 + US1 (Screening only)
- Validates HVLF universe selection works
- No trading, just candidate identification (long + short lists)

**Trading MVP**: + US3 + US4 (Technical signals + Execution)
- Basic signal generation (technical only)
- Position entry with risk management (long + short)

**Full MVP**: + US2 + US5 + US6 (News + Exits + Stops)
- Complete trading system with all features

**Ensemble MVP**: + US9 (Multi-variant)
- Multiple variant comparison and ensemble voting

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- Commit after each task or logical group
- Feature flags allow testing components in isolation
- Verify Lean CLI compiles after each phase checkpoint
- Short selling is integrated throughout - all relevant tasks handle both long and short
- 50% aggregate exposure limit enforced in US4 (T074) and US9 (T143)
