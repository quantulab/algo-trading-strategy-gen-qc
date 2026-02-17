---
noteId: "026fc8600ab311f19e648d993c6d17ab"
tags: []

---

# Implementation Plan: HVLF Lean Strategy with ML & News Intelligence

**Branch**: `001-hvlf-lean-strategy` | **Date**: 2026-02-16 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-hvlf-lean-strategy/spec.md`

## Summary

Implement a QuantConnect Lean trading strategy for High Volatility Low Float (HVLF) stocks with ML-enhanced signal generation, real-time news intelligence, leading indicator exits, and multi-variant parallel execution. The system uses vertical slice architecture to organize screening, news processing, ML prediction, signal generation, execution, and risk management into independent modules. Supports both long and short positions with 50% maximum aggregate exposure across variants.

## Technical Context

**Language/Version**: Python 3.13 (QuantConnect Lean compatible)
**Primary Dependencies**:
- QuantConnect Lean SDK (`AlgorithmImports`)
- NumPy/Pandas (included in QC environment)
- Pre-trained ML models (serialized XGBoost/LightGBM)
**Storage**: In-memory during backtest; QC ObjectStore for model persistence
**Testing**: QC Lean CLI backtest, pytest for unit tests
**Target Platform**: QuantConnect Cloud / Lean CLI local execution
**Project Type**: Single project (vertical slice architecture within `src/qc/hvlf/`)
**Performance Goals**:
- Screening: < 5 seconds per cycle
- Signal generation: < 30 seconds for 20 candidates
- ML inference: < 2 seconds per candidate
- Multi-variant: < 10 seconds for 5 variants
**Constraints**:
- QC data resolution limits (1-minute minimum)
- QC alternative data availability for news
- Pre-trained models only (no online training)
- 50% maximum aggregate position exposure
**Scale/Scope**:
- Up to 20 HVLF candidates per screening cycle
- Up to 5 strategy variants running in parallel
- Trading hours: 9:30 AM - 4:00 PM EST
- Backtest period: 2020-2023

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

No constitution file exists for this project. Proceeding with standard best practices:

| Gate | Status | Notes |
|------|--------|-------|
| Single project structure | ✅ Pass | Vertical slice within `src/qc/hvlf/` |
| No unnecessary abstractions | ✅ Pass | Direct QC SDK usage, minimal layers |
| Existing patterns followed | ✅ Pass | Follows existing `src/qc/` strategy patterns |
| Dependencies justified | ✅ Pass | QC SDK required, ML models pre-trained offline |

## Project Structure

### Documentation (this feature)

```text
specs/001-hvlf-lean-strategy/
├── spec.md              # Feature specification
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (internal interfaces)
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
src/qc/hvlf/
├── __init__.py
├── main.py                      # Main QCAlgorithm entry point
├── config.py                    # FeatureFlags and configuration
│
├── screening/                   # Vertical Slice: HVLF Candidate Screening
│   ├── __init__.py
│   ├── screener.py              # HVLFScreener class
│   ├── scanner_manager.py       # ScannerManager for multi-scanner orchestration
│   ├── criteria.py              # Screening criteria constants
│   └── scanners/                # Individual scanner implementations
│       ├── __init__.py
│       ├── gainers.py           # TopGainers scanner
│       ├── losers.py            # TopLosers scanner
│       ├── active.py            # MostActive scanner
│       ├── hot_volume.py        # HotByVolume scanner
│       ├── hot_price.py         # HotByPrice scanner
│       ├── price_range.py       # HotByPriceRange scanner
│       ├── volume_rate.py       # TopVolumeRate scanner
│       ├── open_gain.py         # GainSinceOpen scanner
│       ├── open_loss.py         # LossSinceOpen scanner
│       ├── gap_up.py            # HighOpenGap scanner
│       └── gap_down.py          # LowOpenGap scanner
│
├── news/                        # Vertical Slice: News Intelligence
│   ├── __init__.py
│   ├── aggregator.py            # NewsAggregator class
│   ├── sentiment.py             # SentimentAnalyzer class
│   └── catalyst.py              # CatalystClassifier class
│
├── ml/                          # Vertical Slice: ML Prediction
│   ├── __init__.py
│   ├── predictor.py             # MLPredictor class
│   └── features.py              # FeatureEngineering class
│
├── signals/                     # Vertical Slice: Signal Generation
│   ├── __init__.py
│   ├── generator.py             # SignalGenerator class
│   └── confluence.py            # ConfluenceScorer class
│
├── indicators/                  # Vertical Slice: Technical Indicators
│   ├── __init__.py
│   ├── technical.py             # TechnicalIndicators class
│   └── leading.py               # LeadingIndicators class
│
├── execution/                   # Vertical Slice: Order Execution
│   ├── __init__.py
│   ├── executor.py              # OrderExecutor class
│   └── sizing.py                # PositionSizer class
│
├── risk/                        # Vertical Slice: Risk Management
│   ├── __init__.py
│   ├── manager.py               # RiskManager class
│   ├── stops.py                 # StopManager class
│   └── regime.py                # RegimeDetector class
│
├── variants/                    # Vertical Slice: Multi-Variant Execution
│   ├── __init__.py
│   ├── manager.py               # VariantManager class
│   ├── ensemble.py              # EnsembleAggregator class
│   └── comparator.py            # VariantComparator class
│
├── config/                      # Configuration files
│   └── variants.yaml            # Variant configurations
│
└── models/                      # Data Models (dataclasses)
    ├── __init__.py
    ├── scanner.py               # ScannerCategory, ScannerType, ScannerDefinition, ScannerResult
    ├── candidate.py             # Candidate dataclass
    ├── signal.py                # Signal dataclass, SignalDirection enum
    ├── position.py              # Position dataclass, PositionStatus enum
    ├── order.py                 # Order dataclass and enums
    ├── indicator.py             # Indicator, LeadingIndicator dataclasses
    ├── news.py                  # NewsItem, NewsSummary, CatalystType
    ├── prediction.py            # MLPrediction dataclass
    ├── metrics.py               # PerformanceMetrics dataclass
    └── variant.py               # StrategyVariant, VariantState, EnsembleConfig

tests/
├── qc/
│   └── hvlf/
│       ├── test_screener.py
│       ├── test_signals.py
│       ├── test_ml_predictor.py
│       ├── test_risk_manager.py
│       └── test_variants.py
```

**Structure Decision**: Vertical slice architecture organizes code by feature domain (screening, news, ml, signals, execution, risk, variants) rather than technical layer. Each slice is independently testable and can be enabled/disabled via feature flags. Scanner implementations are further organized into a scanners/ subdirectory for the 11 scanner types.

## Complexity Tracking

No violations to justify - design follows existing patterns with minimal new abstractions.

## Research Questions (Phase 0)

The following require investigation before detailed design:

1. **QC News Data Availability**: What alternative data sources does QuantConnect provide for real-time news sentiment? Options: Tiingo News, Benzinga, custom data.

2. **ML Model Deployment in QC**: How to load pre-trained scikit-learn/XGBoost models in QuantConnect? ObjectStore vs bundled files.

3. **Float Data Source**: How to access float/shares outstanding data in QC? Fundamental data vs alternative data.

4. **Leading Indicator Implementation**: Best approach for volume divergence and RSI divergence detection in QC's indicator framework.

5. **News Sentiment Fallback**: What happens when news API is unavailable? Design graceful degradation path.

6. **Short Selling Implementation**: How to verify short availability and handle borrow constraints in QC?
