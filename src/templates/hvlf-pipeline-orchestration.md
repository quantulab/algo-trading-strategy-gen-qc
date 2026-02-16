---
noteId: "0a6d28700acf11f19e648d993c6d17ab"
tags: []

---

# High Volatility Low Float (HVLF) Stock Strategy Pipeline

This document defines the complete multi-agent pipeline for generating trading strategies focused on high volatility, low float stocks. Enhanced with real-time news aggregation, advanced technical analysis, and machine learning prediction models.

---

## Pipeline Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│              HVLF STOCK STRATEGY GENERATOR PIPELINE v2.0                    │
│                    News + Technical Analysis + ML Enhanced                  │
│                                                                             │
│  Input: Trading Thesis / Stock Criteria                                     │
│  Output: ML-Enhanced HVLF Trading Strategy with Predictive Signals          │
│  Stages: 12 | Agents: 20 | Parallelization: Stages 3, 4                    │
└─────────────────────────────────────────────────────────────────────────────┘

Target Securities Characteristics:
  - Float: < 20M shares (ideal < 10M)
  - Average Daily Volume: > 500K shares
  - Volatility: ATR > 5% of price
  - Price Range: $1 - $20 (momentum sweet spot)
  - Market Cap: < $500M (micro/small cap)

Enhancement Modules:
  - Real-time News Aggregation & NLP Sentiment
  - Advanced Technical Analysis (40+ indicators)
  - ML Prediction Models (XGBoost, LSTM, Ensemble)
  - Feature Engineering Pipeline
  - Backtesting & Walk-Forward Optimization
```

---

## Stage Execution Flow

```
┌─────────────────────┐
│  TRADING THESIS     │
│  (User Input)       │
│  "HVLF momentum     │
│   breakout strategy"│
└──────────┬──────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 1: Input Normalization & Trading Intent Detection                      │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Trading Idea Normalization Agent     │                              │
│ │ Input:  RawTradingIdea                      │                              │
│ │ Output: NormalizedTradingBrief              │                              │
│ │                                             │                              │
│ │ Extracts:                                   │                              │
│ │ - Strategy type (momentum, mean-reversion) │                              │
│ │ - Timeframe (intraday, swing, position)    │                              │
│ │ - Risk tolerance (aggressive, moderate)     │                              │
│ │ - Capital allocation intent                 │                              │
│ │ - HVLF-specific criteria                    │                              │
│ │ - ML model preferences                      │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 2: Trading Context & Constraints Enrichment                            │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Trading Context Enrichment Agent     │                              │
│ │ Input:  NormalizedTradingBrief              │                              │
│ │ Output: TradingRequirementsContext          │                              │
│ │                                             │                              │
│ │ Enriches:                                   │                              │
│ │ - Account size constraints                  │                              │
│ │ - PDT rule considerations                   │                              │
│ │ - Margin requirements for HVLF              │                              │
│ │ - Broker limitations (locate fees, HTB)     │                              │
│ │ - Trading hours preferences                 │                              │
│ │ - Max position size / concentration         │                              │
│ │ - Data feed requirements for ML             │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 3: NEWS AGGREGATION & SENTIMENT ANALYSIS (PARALLEL)                    │
│                                                                              │
│ ┌───────────────────────────────────────────────────────────────────────┐    │
│ │                     NEWS AGGREGATION LAYER                            │    │
│ │                                                                       │    │
│ │  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐         │    │
│ │  │ Financial News  │ │ SEC/EDGAR       │ │ Social Media    │         │    │
│ │  │ Aggregator      │ │ Filing Monitor  │ │ Sentiment       │         │    │
│ │  │                 │ │                 │ │                 │         │    │
│ │  │ Sources:        │ │ Monitors:       │ │ Sources:        │         │    │
│ │  │ - Reuters       │ │ - 8-K filings   │ │ - Twitter/X     │         │    │
│ │  │ - Bloomberg     │ │ - 10-Q/10-K     │ │ - StockTwits    │         │    │
│ │  │ - Benzinga      │ │ - S-3/S-1       │ │ - Reddit (WSB)  │         │    │
│ │  │ - PRNewswire    │ │ - Form 4        │ │ - Discord       │         │    │
│ │  │ - GlobeNewswire │ │ - 13F/13D/13G   │ │ - Telegram      │         │    │
│ │  │ - AccessWire    │ │ - EFFECT filings│ │ - YouTube       │         │    │
│ │  │ - BusinessWire  │ │ - Prospectus    │ │ - TikTok Fin    │         │    │
│ │  └────────┬────────┘ └────────┬────────┘ └────────┬────────┘         │    │
│ │           │                   │                   │                  │    │
│ │           └───────────────────┼───────────────────┘                  │    │
│ │                               ▼                                      │    │
│ │  ┌────────────────────────────────────────────────────────────┐      │    │
│ │  │                   NLP PROCESSING ENGINE                    │      │    │
│ │  │                                                            │      │    │
│ │  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐       │      │    │
│ │  │  │ Entity       │ │ Sentiment    │ │ Event        │       │      │    │
│ │  │  │ Extraction   │ │ Analysis     │ │ Classification│      │      │    │
│ │  │  │              │ │              │ │              │       │      │    │
│ │  │  │ - Tickers    │ │ - FinBERT    │ │ - Earnings   │       │      │    │
│ │  │  │ - People     │ │ - VADER      │ │ - FDA/Trial  │       │      │    │
│ │  │  │ - Companies  │ │ - RoBERTa    │ │ - Offering   │       │      │    │
│ │  │  │ - Products   │ │ - GPT-4      │ │ - Contract   │       │      │    │
│ │  │  │ - $ Amounts  │ │ - Ensemble   │ │ - M&A        │       │      │    │
│ │  │  └──────────────┘ └──────────────┘ └──────────────┘       │      │    │
│ │  │                                                            │      │    │
│ │  │  Output: NewsIntelligence                                  │      │    │
│ │  │  - Aggregated news items with timestamps                   │      │    │
│ │  │  - Sentiment scores (-1 to +1)                             │      │    │
│ │  │  - Event classifications                                   │      │    │
│ │  │  - Relevance scores                                        │      │    │
│ │  │  - Novelty detection (first mention)                       │      │    │
│ │  │  - Momentum indicators                                     │      │    │
│ │  └────────────────────────────────────────────────────────────┘      │    │
│ └───────────────────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 4: HVLF MARKET RESEARCH & ANALYSIS (PARALLEL - 6 AGENTS)               │
│                                                                              │
│ ┌─────────────────────────┐  ┌─────────────────────────┐                     │
│ │ HVLF Market Structure   │  │ Catalyst & News Flow    │                     │
│ │ Agent                   │  │ Agent                   │                     │
│ │                         │  │                         │                     │
│ │ In:  TradingRequirements│  │ In:  TradingRequirements│                     │
│ │      NormalizedBrief    │  │      NewsIntelligence   │                     │
│ │                         │  │                         │                     │
│ │ Out: MarketStructure    │  │ Out: CatalystIntel      │                     │
│ │      Intelligence       │  │                         │                     │
│ │                         │  │ Analyzes:               │                     │
│ │ Analyzes:               │  │ - SEC filings triggers  │                     │
│ │ - Float distribution    │  │ - Earnings catalysts    │                     │
│ │ - Institutional holders │  │ - FDA/clinical events   │                     │
│ │ - Short interest data   │  │ - Contract announcements│                     │
│ │ - Borrow availability   │  │ - Offering dilution risk│                     │
│ │ - Historical squeezes   │  │ - News momentum score   │                     │
│ └─────────────────────────┘  └─────────────────────────┘                     │
│                                                                              │
│ ┌─────────────────────────┐  ┌─────────────────────────┐                     │
│ │ Advanced Technical      │  │ Risk & Liquidity        │                     │
│ │ Analysis Agent          │  │ Assessment Agent        │                     │
│ │ (See Stage 4 Detail)    │  │                         │                     │
│ │                         │  │ In:  TradingRequirements│                     │
│ │ 40+ Indicators          │  │      NormalizedBrief    │                     │
│ │ Pattern Recognition     │  │                         │                     │
│ │ Multi-timeframe         │  │ Out: RiskLiquidity      │                     │
│ │                         │  │      Assessment         │                     │
│ │ Out: AdvancedTechnical  │  │                         │                     │
│ │      Intelligence       │  │ Analyzes:               │                     │
│ │                         │  │ - Bid/ask spread risk   │                     │
│ │                         │  │ - Slippage estimates    │                     │
│ │                         │  │ - Gap risk (overnight)  │                     │
│ │                         │  │ - Halt risk assessment  │                     │
│ │                         │  │ - Dilution probability  │                     │
│ └─────────────────────────┘  └─────────────────────────┘                     │
│                                                                              │
│ ┌─────────────────────────┐  ┌─────────────────────────┐                     │
│ │ Social Sentiment        │  │ Institutional Flow      │                     │
│ │ Agent                   │  │ Agent                   │                     │
│ │                         │  │                         │                     │
│ │ In:  NewsIntelligence   │  │ In:  TradingRequirements│                     │
│ │      TradingRequirements│  │      NormalizedBrief    │                     │
│ │                         │  │                         │                     │
│ │ Out: SocialSentiment    │  │ Out: InstitutionalFlow  │                     │
│ │      Intelligence       │  │      Intelligence       │                     │
│ │                         │  │                         │                     │
│ │ Analyzes:               │  │ Analyzes:               │                     │
│ │ - Reddit mention freq   │  │ - 13F filings           │                     │
│ │ - Twitter velocity      │  │ - Dark pool prints      │                     │
│ │ - StockTwits sentiment  │  │ - Block trades          │                     │
│ │ - Discord chatter       │  │ - Options flow          │                     │
│ │ - Influencer mentions   │  │ - Unusual volume        │                     │
│ │ - Meme stock signals    │  │ - Whale alerts          │                     │
│ └─────────────────────────┘  └─────────────────────────┘                     │
│                                                                              │
│                    ┌─────────────────────────┐                               │
│                    │ MERGE INTO              │                               │
│                    │ HVLFResearchSynthesis   │                               │
│                    └─────────────────────────┘                               │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 4A: ADVANCED TECHNICAL ANALYSIS ENGINE (DETAIL)                        │
│                                                                              │
│ ┌────────────────────────────────────────────────────────────────────────┐   │
│ │                    MULTI-TIMEFRAME ANALYSIS                            │   │
│ │                                                                        │   │
│ │  Timeframes: 1m | 5m | 15m | 30m | 1h | 4h | Daily | Weekly           │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ TREND INDICATORS                                                 │  │   │
│ │  │ ─────────────────                                                │  │   │
│ │  │ • SMA (10, 20, 50, 100, 200)    • TEMA                          │  │   │
│ │  │ • EMA (9, 12, 21, 50, 200)      • KAMA                          │  │   │
│ │  │ • VWAP (daily, anchored)        • HMA                           │  │   │
│ │  │ • SuperTrend                    • Ichimoku Cloud                │  │   │
│ │  │ • Parabolic SAR                 • ADX/DMI                       │  │   │
│ │  │ • Linear Regression Channel     • Moving Average Ribbon         │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ MOMENTUM INDICATORS                                              │  │   │
│ │  │ ───────────────────                                              │  │   │
│ │  │ • RSI (14, 7, 21)               • Williams %R                   │  │   │
│ │  │ • MACD (12, 26, 9)              • CCI                           │  │   │
│ │  │ • Stochastic (14, 3, 3)         • MFI (Money Flow Index)        │  │   │
│ │  │ • Stochastic RSI                • ROC (Rate of Change)          │  │   │
│ │  │ • Ultimate Oscillator           • TSI (True Strength Index)     │  │   │
│ │  │ • Awesome Oscillator            • TRIX                          │  │   │
│ │  │ • PPO (% Price Oscillator)      • KST Oscillator                │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ VOLATILITY INDICATORS                                           │  │   │
│ │  │ ─────────────────────                                            │  │   │
│ │  │ • ATR (14, 7, 21)               • Standard Deviation            │  │   │
│ │  │ • Bollinger Bands (20, 2)       • Keltner Channels              │  │   │
│ │  │ • Bollinger %B                  • Donchian Channels             │  │   │
│ │  │ • Bollinger Bandwidth           • Historical Volatility         │  │   │
│ │  │ • Chaikin Volatility            • VIX Correlation               │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ VOLUME INDICATORS                                                │  │   │
│ │  │ ─────────────────                                                │  │   │
│ │  │ • Volume Profile (POC, VAH, VAL) • OBV                          │  │   │
│ │  │ • VWAP Standard Deviation Bands  • Accumulation/Distribution    │  │   │
│ │  │ • Volume Weighted RSI            • Chaikin Money Flow           │  │   │
│ │  │ • Volume Zone Oscillator         • Force Index                  │  │   │
│ │  │ • Relative Volume (RVol)         • Ease of Movement             │  │   │
│ │  │ • Volume Spike Detection         • Negative Volume Index        │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ PATTERN RECOGNITION (ML-Enhanced)                               │  │   │
│ │  │ ─────────────────────────────────                               │  │   │
│ │  │ Candlestick Patterns:                                           │  │   │
│ │  │ • Doji (star, dragonfly, gravestone)  • Engulfing (bull/bear)   │  │   │
│ │  │ • Hammer / Inverted Hammer            • Shooting Star           │  │   │
│ │  │ • Morning Star / Evening Star         • Three White Soldiers    │  │   │
│ │  │ • Three Black Crows                   • Harami (bull/bear)      │  │   │
│ │  │ • Piercing Line / Dark Cloud          • Spinning Top            │  │   │
│ │  │                                                                  │  │   │
│ │  │ Chart Patterns:                                                  │  │   │
│ │  │ • Bull/Bear Flag                      • Head & Shoulders        │  │   │
│ │  │ • Double Top/Bottom                   • Triangle (sym/asc/desc) │  │   │
│ │  │ • Cup & Handle                        • Wedge (rising/falling)  │  │   │
│ │  │ • Channel (horizontal/sloped)         • Rectangle               │  │   │
│ │  │ • Rounding Bottom                     • Gap patterns            │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ SUPPORT/RESISTANCE ENGINE                                       │  │   │
│ │  │ ─────────────────────────                                       │  │   │
│ │  │ • Pivot Points (Standard, Fibonacci, Camarilla, Woodie)         │  │   │
│ │  │ • Fibonacci Retracements (23.6%, 38.2%, 50%, 61.8%, 78.6%)      │  │   │
│ │  │ • Fibonacci Extensions (127.2%, 161.8%, 261.8%)                 │  │   │
│ │  │ • Volume Profile based levels (HVN, LVN)                        │  │   │
│ │  │ • Historical swing highs/lows                                   │  │   │
│ │  │ • Round number levels ($5, $10, etc.)                           │  │   │
│ │  │ • Pre-market high/low                                           │  │   │
│ │  │ • Opening range high/low                                        │  │   │
│ │  │ • Previous day high/low/close                                   │  │   │
│ │  │ • 52-week high/low proximity                                    │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ │                                                                        │   │
│ │  Output: AdvancedTechnicalIntelligence                                │   │
│ └────────────────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 5: MACHINE LEARNING & PREDICTIVE ANALYTICS (PARALLEL)                  │
│                                                                              │
│ ┌────────────────────────────────────────────────────────────────────────┐   │
│ │                    FEATURE ENGINEERING PIPELINE                        │   │
│ │                                                                        │   │
│ │  Input Features:                                                       │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ PRICE FEATURES           │ VOLUME FEATURES        │ TIME        │  │   │
│ │  │ ─────────────────        │ ───────────────        │ ────        │  │   │
│ │  │ • Returns (1m-1d)        │ • RVol (1m-daily)      │ • ToD       │  │   │
│ │  │ • Log returns            │ • Volume momentum      │ • DoW       │  │   │
│ │  │ • Price momentum         │ • Buy/sell volume      │ • MoY       │  │   │
│ │  │ • Gap size               │ • Volume acceleration  │ • Pre/Post  │  │   │
│ │  │ • VWAP deviation         │ • Bid/ask imbalance    │ • Opex week │  │   │
│ │  │ • ATR normalized         │ • Trade count          │ • FOMC      │  │   │
│ │  │ • Range position         │ • Avg trade size       │ • Earnings  │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ TECHNICAL FEATURES       │ NEWS/SENTIMENT         │ MARKET      │  │   │
│ │  │ ──────────────────       │ ──────────────         │ ──────      │  │   │
│ │  │ • All TA indicators      │ • Sentiment score      │ • SPY trend │  │   │
│ │  │ • Indicator momentum     │ • News velocity        │ • VIX level │  │   │
│ │  │ • Cross signals          │ • Social momentum      │ • Sector    │  │   │
│ │  │ • Pattern matches        │ • Filing recency       │ • Breadth   │  │   │
│ │  │ • S/R proximity          │ • Catalyst type        │ • Risk-on   │  │   │
│ │  │ • Trend alignment        │ • Influencer score     │ • Corr SPY  │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ HVLF-SPECIFIC FEATURES                                          │  │   │
│ │  │ ──────────────────────                                          │  │   │
│ │  │ • Float utilization (volume / float)                            │  │   │
│ │  │ • Short interest days to cover                                  │  │   │
│ │  │ • Borrow rate change                                            │  │   │
│ │  │ • Squeeze score (SI + Float + Volume)                           │  │   │
│ │  │ • Retail vs institutional volume estimate                       │  │   │
│ │  │ • Historical squeeze pattern similarity                         │  │   │
│ │  │ • Halt frequency score                                          │  │   │
│ │  │ • Dilution risk score                                           │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ └────────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│ ┌────────────────────────────────────────────────────────────────────────┐   │
│ │                    ML MODEL ENSEMBLE                                   │   │
│ │                                                                        │   │
│ │  ┌─────────────────────┐  ┌─────────────────────┐                     │   │
│ │  │ GRADIENT BOOSTING   │  │ DEEP LEARNING       │                     │   │
│ │  │ ─────────────────   │  │ ─────────────       │                     │   │
│ │  │ • XGBoost           │  │ • LSTM              │                     │   │
│ │  │ • LightGBM          │  │ • GRU               │                     │   │
│ │  │ • CatBoost          │  │ • Transformer       │                     │   │
│ │  │                     │  │ • CNN-LSTM          │                     │   │
│ │  │ Predictions:        │  │ • Temporal Fusion   │                     │   │
│ │  │ • Direction (↑↓)    │  │   Transformer       │                     │   │
│ │  │ • Magnitude (%)     │  │                     │                     │   │
│ │  │ • Probability       │  │ Predictions:        │                     │   │
│ │  │ • Feature importance│  │ • Sequence patterns │                     │   │
│ │  │                     │  │ • Multi-step ahead  │                     │   │
│ │  └─────────────────────┘  └─────────────────────┘                     │   │
│ │                                                                        │   │
│ │  ┌─────────────────────┐  ┌─────────────────────┐                     │   │
│ │  │ CLASSIFICATION      │  │ ANOMALY DETECTION   │                     │   │
│ │  │ ──────────────      │  │ ─────────────────   │                     │   │
│ │  │ • Random Forest     │  │ • Isolation Forest  │                     │   │
│ │  │ • SVM               │  │ • Autoencoder       │                     │   │
│ │  │ • Neural Network    │  │ • One-Class SVM     │                     │   │
│ │  │                     │  │ • DBSCAN            │                     │   │
│ │  │ Predictions:        │  │                     │                     │   │
│ │  │ • Setup quality     │  │ Detects:            │                     │   │
│ │  │ • Entry timing      │  │ • Unusual patterns  │                     │   │
│ │  │ • Exit signal       │  │ • Manipulation      │                     │   │
│ │  │ • Risk level        │  │ • Regime changes    │                     │   │
│ │  └─────────────────────┘  └─────────────────────┘                     │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ ENSEMBLE AGGREGATION                                            │  │   │
│ │  │ ────────────────────                                            │  │   │
│ │  │ Method: Weighted voting with dynamic weights based on:          │  │   │
│ │  │ • Recent model performance (rolling accuracy)                   │  │   │
│ │  │ • Market regime detection                                       │  │   │
│ │  │ • Volatility conditions                                         │  │   │
│ │  │ • Model confidence calibration                                  │  │   │
│ │  │                                                                  │  │   │
│ │  │ Output: MLPredictions                                           │  │   │
│ │  │ • move_probability: float (0-1)                                 │  │   │
│ │  │ • direction: str (long/short/neutral)                           │  │   │
│ │  │ • magnitude_estimate: float (expected % move)                   │  │   │
│ │  │ • confidence: float (0-1)                                       │  │   │
│ │  │ • feature_importance: dict                                      │  │   │
│ │  │ • model_agreement: float (0-1)                                  │  │   │
│ │  │ • regime: str (trending/mean_reverting/volatile/quiet)          │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ └────────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│ ┌────────────────────────────────────────────────────────────────────────┐   │
│ │                    BACKTESTING & VALIDATION                            │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ WALK-FORWARD OPTIMIZATION                                       │  │   │
│ │  │ ──────────────────────────                                      │  │   │
│ │  │ • Training window: 6 months rolling                             │  │   │
│ │  │ • Validation window: 1 month                                    │  │   │
│ │  │ • Re-optimization frequency: Monthly                            │  │   │
│ │  │ • Hyperparameter tuning: Optuna                                 │  │   │
│ │  │                                                                  │  │   │
│ │  │ Metrics Tracked:                                                │  │   │
│ │  │ • Sharpe Ratio        • Sortino Ratio      • Calmar Ratio      │  │   │
│ │  │ • Win Rate            • Profit Factor      • Max Drawdown      │  │   │
│ │  │ • Avg Winner/Loser    • Expectancy         • Recovery Factor   │  │   │
│ │  │ • Consecutive Wins/Losses • Trade Duration • Slippage Est.     │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ │                                                                        │   │
│ │  ┌─────────────────────────────────────────────────────────────────┐  │   │
│ │  │ MONTE CARLO SIMULATION                                          │  │   │
│ │  │ ───────────────────────                                         │  │   │
│ │  │ • 10,000 equity curve simulations                               │  │   │
│ │  │ • Confidence intervals (95%, 99%)                               │  │   │
│ │  │ • Ruin probability calculation                                  │  │   │
│ │  │ • Optimal position sizing (Kelly criterion variants)            │  │   │
│ │  └─────────────────────────────────────────────────────────────────┘  │   │
│ │                                                                        │   │
│ │  Output: BacktestResults                                              │   │
│ └────────────────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 6: Trading Strategy Options Generation                                 │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: HVLF Strategy Generator Agent        │                              │
│ │ Input:  TradingRequirementsContext          │                              │
│ │         HVLFResearchSynthesis               │                              │
│ │ Output: TradingStrategyOptions (3-5)        │                              │
│ │                                             │                              │
│ │ Generates strategies like:                  │                              │
│ │ - Pre-market gap & go                       │                              │
│ │ - Opening range breakout (ORB)              │                              │
│ │ - VWAP reclaim plays                        │                              │
│ │ - Short squeeze momentum                    │                              │
│ │ - Afternoon consolidation breakout          │                              │
│ │ - Multi-day runner continuation             │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 5: Strategy Evaluation & Backtesting Criteria                          │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Trading Strategy Evaluation Agent    │                              │
│ │ Input:  TradingStrategyOptions              │                              │
│ │         TradingRequirementsContext          │                              │
│ │ Output: StrategyEvaluationResults           │                              │
│ │                                             │                              │
│ │ Evaluates:                                  │                              │
│ │ - Win rate expectations                     │                              │
│ │ - Risk/reward ratios                        │                              │
│ │ - Max drawdown scenarios                    │                              │
│ │ - Sharpe/Sortino estimates                  │                              │
│ │ - Capital efficiency                        │                              │
│ │ - Scalability constraints                   │                              │
│ │ - Market condition dependencies             │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 6: Trading Strategy Synthesis                                          │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Trading Strategy Synthesis Agent     │                              │
│ │ Input:  StrategyEvaluationResults           │                              │
│ │         TradingStrategyOptions              │                              │
│ │         HVLFResearchSynthesis               │                              │
│ │         TradingRequirementsContext          │                              │
│ │ Output: TradingStrategyDocument             │                              │
│ │                                             │                              │
│ │ Produces:                                   │                              │
│ │ - Complete strategy playbook                │                              │
│ │ - Entry/exit rules (precise)                │                              │
│ │ - Position sizing formula                   │                              │
│ │ - Scanner criteria                          │                              │
│ │ - Pre-trade checklist                       │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 7: Execution Plan & Trade Management Rules                             │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Trade Execution Planner Agent        │                              │
│ │ Input:  TradingStrategyDocument             │                              │
│ │         RiskLiquidityAssessment             │                              │
│ │ Output: ExecutionPlan                       │                              │
│ │                                             │                              │
│ │ Defines:                                    │                              │
│ │ - Order types (limit, market, stop)         │                              │
│ │ - Entry scaling approach                    │                              │
│ │ - Partial profit targets                    │                              │
│ │ - Trailing stop methodology                 │                              │
│ │ - Time-based exits                          │                              │
│ │ - End-of-day procedures                     │                              │
│ │ - Position management rules                 │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 8: Risk Management & Loss Prevention                                   │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: HVLF Risk Management Agent           │                              │
│ │ Input:  TradingStrategyDocument             │                              │
│ │         ExecutionPlan                       │                              │
│ │ Output: RiskManagementPlan                  │                              │
│ │                                             │                              │
│ │ Addresses HVLF-specific risks:              │                              │
│ │ - Circuit breaker / halt scenarios          │                              │
│ │ - Offering announcement response            │                              │
│ │ - Gap down protection                       │                              │
│ │ - Liquidity dry-up protocols                │                              │
│ │ - Max daily loss limits                     │                              │
│ │ - Correlation risk (sector plays)           │                              │
│ │ - Overnight hold risk rules                 │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 9: Strategy Validation & Consistency Check                             │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Trading Strategy Validator Agent     │                              │
│ │ Input:  ALL previous artifacts              │                              │
│ │ Output: ValidationReport                    │                              │
│ │                                             │                              │
│ │ Validates:                                  │                              │
│ │ - Entry/exit rule consistency               │                              │
│ │ - Risk parameters alignment                 │                              │
│ │ - Position sizing vs account size           │                              │
│ │ - Strategy vs market conditions match       │                              │
│ │ - Execution feasibility                     │                              │
│ │ - Edge case handling completeness           │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 10: Strategy Packaging & Export                                        │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Trading Strategy Packager Agent      │                              │
│ │ Input:  TradingStrategyDocument             │                              │
│ │         ExecutionPlan                       │                              │
│ │         RiskManagementPlan                  │                              │
│ │         ValidationReport                    │                              │
│ │ Output: PackagedTradingStrategy             │                              │
│ │                                             │                              │
│ │ Produces:                                   │                              │
│ │ - Trading playbook (PDF/MD)                 │                              │
│ │ - Scanner criteria export                   │                              │
│ │ - Alert configurations                      │                              │
│ │ - Quick reference card                      │                              │
│ │ - Backtesting parameters                    │                              │
│ │ - Journal template                          │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────┐
│ OUTPUT DIR           │
│ Complete HVLF        │
│ Trading Strategy     │
└──────────────────────┘
```

---

## Data Flow Connections

### Agent Input/Output Contract Matrix

| Stage | Agent                         | Inputs                                              | Output Schema                 |
|-------|-------------------------------|-----------------------------------------------------|-------------------------------|
| 1     | Trading Idea Normalization    | `RawTradingIdea`                                    | `NormalizedTradingBrief`      |
| 2     | Trading Context Enrichment    | `NormalizedTradingBrief`                            | `TradingRequirementsContext`  |
| 3a    | Financial News Aggregator     | `TradingRequirements`, `NormalizedBrief`            | `RawNewsData`                 |
| 3b    | SEC/EDGAR Filing Monitor      | `TradingRequirements`, `NormalizedBrief`            | `SECFilingsData`              |
| 3c    | Social Media Sentiment        | `TradingRequirements`, `NormalizedBrief`            | `SocialSentimentData`         |
| 3d    | NLP Processing Engine         | `RawNewsData`, `SECFilingsData`, `SocialSentiment`  | `NewsIntelligence`            |
| 4a    | HVLF Market Structure         | `TradingRequirements`, `NormalizedBrief`            | `MarketStructureIntel`        |
| 4b    | Catalyst & News Flow          | `TradingRequirements`, `NewsIntelligence`           | `CatalystIntelligence`        |
| 4c    | Advanced Technical Analysis   | `TradingRequirements`, `NormalizedBrief`            | `AdvancedTechnicalIntel`      |
| 4d    | Risk & Liquidity              | `TradingRequirements`, `NormalizedBrief`            | `RiskLiquidityAssessment`     |
| 4e    | Social Sentiment Agent        | `NewsIntelligence`, `TradingRequirements`           | `SocialSentimentIntel`        |
| 4f    | Institutional Flow            | `TradingRequirements`, `NormalizedBrief`            | `InstitutionalFlowIntel`      |
| 4*    | Research Merge                | All Stage 4 outputs                                 | `HVLFResearchSynthesis`       |
| 5a    | Feature Engineering           | `HVLFResearchSynthesis`, `AdvancedTechnicalIntel`   | `MLFeatureSet`                |
| 5b    | ML Model Ensemble             | `MLFeatureSet`, `TradingRequirements`               | `MLPredictions`               |
| 5c    | Backtesting Engine            | `MLPredictions`, `HistoricalData`                   | `BacktestResults`             |
| 5*    | ML Synthesis                  | All Stage 5 outputs                                 | `MLEnhancedSynthesis`         |
| 6     | HVLF Strategy Generator       | `TradingRequirements`, `HVLFResearchSynthesis`, `MLEnhancedSynthesis` | `TradingStrategyOptions` |
| 7     | Strategy Evaluation           | `TradingStrategyOptions`, `BacktestResults`         | `StrategyEvaluationResults`   |
| 8     | Strategy Synthesis            | All Stage 6-7 + Research + ML                       | `TradingStrategyDocument`     |
| 9     | Trade Execution Planner       | `TradingStrategyDocument`, `RiskLiquidity`          | `ExecutionPlan`               |
| 10    | HVLF Risk Management          | `TradingStrategyDocument`, `ExecutionPlan`          | `RiskManagementPlan`          |
| 11    | Strategy Validator            | All artifacts (stages 1-10)                         | `ValidationReport`            |
| 12    | Strategy Packager             | `Strategy`, `Execution`, `Risk`, `ML`, `Validation` | `PackagedTradingStrategy`     |

---

## HVLF-Specific Schemas

### Stage 1: Raw Trading Idea

```python
class RawTradingIdea(BaseModel):
    """Input to the HVLF pipeline."""
    idea_text: str                           # "HVLF momentum breakout for small caps"

    # Optional pre-specified criteria
    float_max: int | None = 20_000_000       # Max float shares
    float_min: int | None = 1_000_000        # Min float shares
    price_min: float | None = 1.00           # Min price
    price_max: float | None = 20.00          # Max price
    min_volume: int | None = 500_000         # Min avg daily volume
    volatility_min: float | None = 0.05      # Min ATR as % of price

    # Trading constraints
    account_size: float | None = None
    max_position_pct: float | None = 0.10    # Max 10% of account per trade
    trading_style: str | None = None         # intraday, swing, hybrid
```

### Stage 2: Trading Requirements Context

```python
class TradingRequirementsContext(BaseModel):
    """Enriched trading context and constraints."""

    # Account constraints
    account_size: float
    buying_power: float
    margin_available: float
    pdt_restricted: bool = False             # Pattern Day Trader rule

    # Position limits
    max_position_size: float                 # Dollar amount
    max_position_pct: float                  # % of account
    max_shares_per_trade: int
    max_daily_trades: int | None

    # Risk parameters
    max_daily_loss: float                    # Dollar amount
    max_daily_loss_pct: float                # % of account
    max_single_trade_risk: float             # Dollar amount
    max_single_trade_risk_pct: float         # % of account

    # HVLF-specific constraints
    float_criteria: FloatCriteria
    liquidity_requirements: LiquidityRequirements

    # Broker constraints
    broker: str
    locate_availability: bool = True
    shorting_allowed: bool = True
    pre_market_access: bool = True
    after_hours_access: bool = True

    # Trading hours
    preferred_session: str                   # pre_market, regular, after_hours, all
    avoid_first_minutes: int = 0             # Skip first N minutes
    avoid_last_minutes: int = 0              # Exit before close by N minutes


class FloatCriteria(BaseModel):
    """HVLF float screening criteria."""
    max_float: int = 20_000_000
    ideal_float: int = 10_000_000
    min_float: int = 500_000

    max_institutional_ownership: float = 0.30   # 30%
    min_short_interest: float | None = None     # For squeeze plays
    max_short_interest: float | None = None     # Avoid HTB issues


class LiquidityRequirements(BaseModel):
    """Liquidity thresholds for HVLF stocks."""
    min_avg_volume: int = 500_000
    min_relative_volume: float = 1.5            # RVol vs 20-day avg
    max_spread_pct: float = 0.02                # 2% max bid/ask spread
    min_premarket_volume: int | None = 50_000   # For gap plays
```

### Stage 3: News Aggregation & NLP Schemas

```python
class NewsSource(str, Enum):
    """Supported news sources."""
    REUTERS = "reuters"
    BLOOMBERG = "bloomberg"
    BENZINGA = "benzinga"
    PRNEWSWIRE = "prnewswire"
    GLOBENEWSWIRE = "globenewswire"
    ACCESSWIRE = "accesswire"
    BUSINESSWIRE = "businesswire"
    SEC_EDGAR = "sec_edgar"
    TWITTER = "twitter"
    STOCKTWITS = "stocktwits"
    REDDIT = "reddit"
    DISCORD = "discord"


class NewsItem(BaseModel):
    """A single news item with NLP enrichment."""

    # Identifiers
    news_id: str
    source: NewsSource
    url: str

    # Content
    headline: str
    summary: str | None = None
    full_text: str | None = None

    # Timing
    published_at: datetime
    discovered_at: datetime
    age_seconds: int

    # Entities extracted
    tickers_mentioned: list[str] = []
    people_mentioned: list[str] = []
    companies_mentioned: list[str] = []
    dollar_amounts: list[float] = []

    # NLP Analysis
    sentiment_score: float = Field(ge=-1, le=1)      # -1 (bearish) to +1 (bullish)
    sentiment_magnitude: float = Field(ge=0, le=1)   # Strength of sentiment
    sentiment_model: str                              # Which model produced score

    # Event classification
    event_type: str | None = None                     # earnings, fda, offering, etc.
    event_impact: str | None = None                   # high, medium, low

    # Relevance
    relevance_score: float = Field(ge=0, le=1)
    is_primary_ticker: bool = False

    # Novelty
    is_first_mention: bool = False
    similar_articles_count: int = 0


class SECFiling(BaseModel):
    """SEC filing with parsed data."""

    filing_id: str
    form_type: str                                    # 8-K, 10-Q, S-3, etc.
    filed_at: datetime
    accession_number: str

    # Key extracted data
    filing_summary: str
    key_items: list[str] = []                         # For 8-K: item numbers

    # Financial data extracted
    shares_registered: int | None = None
    offering_amount: float | None = None
    price_per_share: float | None = None

    # Flags
    is_offering: bool = False
    is_dilutive: bool = False
    is_insider_transaction: bool = False

    # Impact assessment
    impact_score: float = Field(ge=-1, le=1)          # Positive or negative
    urgency: str                                       # immediate, same_day, week


class SocialMention(BaseModel):
    """Social media mention with analysis."""

    platform: str                                      # twitter, reddit, stocktwits
    post_id: str
    author: str
    author_followers: int | None = None
    author_credibility: float | None = None           # Historical accuracy

    # Content
    text: str
    posted_at: datetime

    # Engagement
    likes: int = 0
    retweets: int = 0
    comments: int = 0
    engagement_velocity: float | None = None          # Engagement per hour

    # Analysis
    sentiment_score: float = Field(ge=-1, le=1)
    contains_price_target: bool = False
    price_target: float | None = None
    contains_position: bool = False
    position_direction: str | None = None             # long, short

    # Influence
    is_influencer: bool = False
    influencer_tier: str | None = None                # mega, macro, micro


class NewsIntelligence(BaseModel):
    """Complete news intelligence output."""

    # Aggregated news
    news_items: list[NewsItem] = []
    sec_filings: list[SECFiling] = []
    social_mentions: list[SocialMention] = []

    # Summary metrics
    total_news_count: int
    total_social_mentions: int

    # Sentiment summary
    aggregate_sentiment: float = Field(ge=-1, le=1)
    sentiment_trend: str                               # improving, declining, stable
    sentiment_confidence: float = Field(ge=0, le=1)

    # Momentum indicators
    news_velocity: float                               # Articles per hour
    social_velocity: float                             # Mentions per hour
    velocity_trend: str                                # accelerating, decelerating

    # Key events
    primary_catalyst: str | None = None
    catalyst_type: str | None = None
    catalyst_impact: str | None = None

    # Alerts
    offering_risk_detected: bool = False
    halt_risk_detected: bool = False
    manipulation_risk_detected: bool = False

    # Timing
    last_updated: datetime
    data_freshness_seconds: int


class SentimentTimeSeries(BaseModel):
    """Time series of sentiment data."""

    timestamps: list[datetime]
    sentiment_scores: list[float]
    news_counts: list[int]
    social_counts: list[int]

    # Derived
    sentiment_momentum: float                          # Rate of change
    sentiment_acceleration: float                      # Second derivative
```

### Stage 4: Research Outputs

```python
class MarketStructureIntelligence(BaseModel):
    """HVLF market structure analysis."""

    # Float analysis
    float_breakdown: dict[str, Any]
    insider_holdings_pct: float
    institutional_holdings_pct: float
    restricted_shares_pct: float

    # Short data
    short_interest: float
    short_ratio: float                          # Days to cover
    borrow_rate: float | None
    shares_available_to_short: int | None

    # Historical squeeze data
    previous_squeezes: list[SqueezeEvent]
    squeeze_probability: float

    # Key levels
    all_time_high: float
    fifty_two_week_high: float
    fifty_two_week_low: float
    major_resistance_levels: list[float]
    major_support_levels: list[float]


class CatalystIntelligence(BaseModel):
    """Catalyst and news flow analysis."""

    # Recent catalysts
    recent_catalysts: list[Catalyst]
    upcoming_catalysts: list[Catalyst]

    # SEC filings
    recent_filings: list[SECFiling]
    offering_risk: OfferingRisk

    # Social/momentum signals
    social_sentiment: SocialSentiment
    unusual_activity: list[UnusualActivity]

    # Sector context
    sector: str
    sector_momentum: str                        # hot, neutral, cold
    related_tickers: list[str]


class AdvancedTechnicalIntelligence(BaseModel):
    """Comprehensive technical analysis with 40+ indicators."""

    # ==========================================================================
    # CURRENT STATE
    # ==========================================================================
    current_price: float
    bid: float
    ask: float
    spread_pct: float
    last_trade_size: int
    timestamp: datetime

    # ==========================================================================
    # VWAP ANALYSIS
    # ==========================================================================
    vwap: float
    vwap_upper_1std: float
    vwap_upper_2std: float
    vwap_lower_1std: float
    vwap_lower_2std: float
    price_vs_vwap: str                          # above, below, at
    vwap_deviation_pct: float
    anchored_vwap_levels: dict[str, float]      # Key dates -> VWAP

    # ==========================================================================
    # KEY PRICE LEVELS
    # ==========================================================================
    premarket_high: float | None
    premarket_low: float | None
    premarket_volume: int | None
    previous_close: float
    previous_high: float
    previous_low: float
    opening_range: tuple[float, float] | None
    opening_range_size_atr: float | None        # OR size in ATR units

    # 52-week levels
    fifty_two_week_high: float
    fifty_two_week_low: float
    distance_to_52w_high_pct: float
    distance_to_52w_low_pct: float
    all_time_high: float | None

    # ==========================================================================
    # TREND INDICATORS
    # ==========================================================================
    trend_indicators: TrendIndicators

    # ==========================================================================
    # MOMENTUM INDICATORS
    # ==========================================================================
    momentum_indicators: MomentumIndicators

    # ==========================================================================
    # VOLATILITY INDICATORS
    # ==========================================================================
    volatility_indicators: VolatilityIndicators

    # ==========================================================================
    # VOLUME INDICATORS
    # ==========================================================================
    volume_indicators: VolumeIndicators

    # ==========================================================================
    # PATTERN RECOGNITION
    # ==========================================================================
    candlestick_patterns: list[CandlestickPattern]
    chart_patterns: list[ChartPattern]
    pattern_confluence_score: float             # 0-100

    # ==========================================================================
    # SUPPORT/RESISTANCE
    # ==========================================================================
    support_levels: list[PriceLevel]
    resistance_levels: list[PriceLevel]
    pivot_points: PivotPoints
    fibonacci_levels: FibonacciLevels

    # ==========================================================================
    # MULTI-TIMEFRAME ANALYSIS
    # ==========================================================================
    timeframe_analysis: dict[str, TimeframeData]  # 1m, 5m, 15m, 1h, daily

    # ==========================================================================
    # COMPOSITE SCORES
    # ==========================================================================
    overall_trend_score: float                  # -100 to +100
    momentum_score: float                       # 0-100
    trend_strength: str                         # strong, moderate, weak
    trend_direction: str                        # bullish, bearish, neutral
    volatility_regime: str                      # low, normal, high, extreme
    volume_confirmation: bool


class TrendIndicators(BaseModel):
    """All trend-following indicators."""

    # Simple Moving Averages
    sma_10: float
    sma_20: float
    sma_50: float
    sma_100: float
    sma_200: float

    # Exponential Moving Averages
    ema_9: float
    ema_12: float
    ema_21: float
    ema_50: float
    ema_200: float

    # Price vs MAs
    price_vs_sma_20: str                        # above, below
    price_vs_ema_9: str
    price_vs_sma_200: str
    ma_alignment: str                           # bullish_stack, bearish_stack, mixed

    # Advanced MAs
    vwma_20: float                              # Volume Weighted MA
    tema_20: float                              # Triple EMA
    kama_20: float                              # Kaufman Adaptive MA
    hma_20: float                               # Hull MA

    # Trend indicators
    supertrend: SuperTrend
    parabolic_sar: float
    sar_direction: str                          # bullish, bearish
    ichimoku: IchimokuCloud
    adx: float                                  # 0-100
    plus_di: float
    minus_di: float
    adx_trend_strength: str                     # strong >25, weak <20

    # Linear regression
    linreg_slope: float
    linreg_r_squared: float
    linreg_channel_upper: float
    linreg_channel_lower: float


class MomentumIndicators(BaseModel):
    """All momentum oscillators."""

    # RSI family
    rsi_14: float
    rsi_7: float
    rsi_21: float
    rsi_condition: str                          # overbought, oversold, neutral
    stoch_rsi: float
    stoch_rsi_k: float
    stoch_rsi_d: float

    # MACD
    macd_line: float
    macd_signal: float
    macd_histogram: float
    macd_crossover: str | None                  # bullish, bearish, none
    macd_divergence: str | None                 # bullish_div, bearish_div, none

    # Stochastic
    stoch_k: float
    stoch_d: float
    stoch_condition: str                        # overbought, oversold, neutral

    # Other oscillators
    williams_r: float
    cci_20: float
    mfi_14: float                               # Money Flow Index
    roc_14: float                               # Rate of Change
    tsi: float                                  # True Strength Index
    ultimate_oscillator: float
    awesome_oscillator: float
    ppo: float                                  # Percentage Price Oscillator
    kst: float                                  # Know Sure Thing

    # Divergences detected
    divergences: list[Divergence]


class VolatilityIndicators(BaseModel):
    """All volatility measures."""

    # ATR
    atr_14: float
    atr_7: float
    atr_21: float
    atr_percent: float                          # ATR as % of price
    atr_expanding: bool

    # Bollinger Bands
    bb_upper: float
    bb_middle: float
    bb_lower: float
    bb_width: float
    bb_percent_b: float                         # Position within bands
    bb_squeeze: bool                            # Bands contracting

    # Keltner Channels
    kc_upper: float
    kc_middle: float
    kc_lower: float
    in_kc_squeeze: bool                         # Price inside KC but outside BB

    # Donchian
    donchian_upper: float
    donchian_lower: float
    donchian_mid: float

    # Other
    historical_volatility_20: float
    historical_volatility_10: float
    chaikin_volatility: float
    standard_deviation_20: float

    # Regime
    volatility_percentile: float                # 0-100, current vs history
    volatility_regime: str                      # low, normal, high, extreme


class VolumeIndicators(BaseModel):
    """All volume-based indicators."""

    # Basic volume
    current_volume: int
    avg_volume_20: int
    relative_volume: float                      # Current vs average
    volume_trend: str                           # increasing, decreasing, stable
    premarket_volume: int | None
    premarket_rvol: float | None

    # Volume profile
    volume_poc: float                           # Point of Control
    volume_vah: float                           # Value Area High
    volume_val: float                           # Value Area Low
    volume_hvn: list[float]                     # High Volume Nodes
    volume_lvn: list[float]                     # Low Volume Nodes

    # Accumulation/Distribution
    obv: float                                  # On Balance Volume
    obv_trend: str
    ad_line: float                              # Accumulation/Distribution
    cmf: float                                  # Chaikin Money Flow (-1 to +1)
    force_index: float
    ease_of_movement: float
    vzo: float                                  # Volume Zone Oscillator
    nvi: float                                  # Negative Volume Index

    # Buy/Sell pressure
    buy_volume_pct: float                       # Estimated
    sell_volume_pct: float
    volume_delta: int                           # Buy - Sell volume

    # Spikes
    volume_spike_detected: bool
    volume_spike_magnitude: float | None


class CandlestickPattern(BaseModel):
    """Detected candlestick pattern."""

    pattern_name: str                           # doji, hammer, engulfing, etc.
    pattern_type: str                           # bullish, bearish, neutral
    timeframe: str                              # 1m, 5m, 15m, etc.
    bar_index: int                              # How many bars ago
    confidence: float                           # 0-1
    expected_move: str                          # continuation, reversal


class ChartPattern(BaseModel):
    """Detected chart pattern."""

    pattern_name: str                           # flag, triangle, h&s, etc.
    pattern_type: str                           # bullish, bearish
    status: str                                 # forming, complete, triggered

    # Pattern boundaries
    start_bar: int
    end_bar: int | None
    upper_boundary: float
    lower_boundary: float

    # Targets
    breakout_level: float
    target_price: float
    target_distance_pct: float
    stop_level: float

    # Quality
    pattern_quality: float                      # 0-100
    volume_confirmation: bool


class PriceLevel(BaseModel):
    """A support or resistance level."""

    price: float
    level_type: str                             # support, resistance
    strength: str                               # strong, moderate, weak
    source: str                                 # pivot, fib, volume, swing, round
    touch_count: int                            # Times tested
    last_touch_bars_ago: int
    distance_pct: float                         # From current price


class PivotPoints(BaseModel):
    """Pivot point levels."""

    # Standard
    pivot: float
    r1: float
    r2: float
    r3: float
    s1: float
    s2: float
    s3: float

    # Fibonacci pivots
    fib_r1: float
    fib_r2: float
    fib_r3: float
    fib_s1: float
    fib_s2: float
    fib_s3: float

    # Camarilla
    cam_r3: float
    cam_r4: float
    cam_s3: float
    cam_s4: float


class FibonacciLevels(BaseModel):
    """Fibonacci retracement and extension levels."""

    # Retracement (from recent swing)
    swing_high: float
    swing_low: float
    fib_236: float
    fib_382: float
    fib_500: float
    fib_618: float
    fib_786: float

    # Extensions
    fib_1272: float
    fib_1618: float
    fib_2618: float

    # Current position
    current_fib_level: float                    # Where price is in fib terms


class TimeframeData(BaseModel):
    """Technical data for a specific timeframe."""

    timeframe: str
    trend: str                                  # bullish, bearish, neutral
    momentum: str                               # strong, moderate, weak
    rsi: float
    macd_histogram: float
    volume_trend: str
    key_level_proximity: float | None           # Distance to nearest S/R


class SuperTrend(BaseModel):
    """SuperTrend indicator data."""

    value: float
    direction: str                              # bullish, bearish
    since_bars: int                             # Bars since last flip


class IchimokuCloud(BaseModel):
    """Ichimoku Cloud components."""

    tenkan_sen: float                           # Conversion line
    kijun_sen: float                            # Base line
    senkou_span_a: float                        # Leading span A
    senkou_span_b: float                        # Leading span B
    chikou_span: float                          # Lagging span

    cloud_color: str                            # bullish (green), bearish (red)
    price_vs_cloud: str                         # above, below, inside
    tk_cross: str | None                        # bullish, bearish, none


class Divergence(BaseModel):
    """Detected divergence between price and indicator."""

    indicator: str                              # rsi, macd, etc.
    divergence_type: str                        # bullish, bearish
    strength: str                               # regular, hidden
    bars_ago: int
    confidence: float


class RiskLiquidityAssessment(BaseModel):
    """Risk and liquidity analysis for HVLF."""

    # Liquidity metrics
    avg_spread_pct: float
    estimated_slippage: dict[int, float]        # shares -> slippage %
    max_position_without_impact: int

    # Gap risk
    avg_gap_pct: float
    max_gap_pct: float
    gap_frequency: float                        # % of days with >5% gap

    # Halt risk
    halt_history: list[HaltEvent]
    halt_probability: str                       # high, medium, low

    # Dilution risk
    shelf_registration: bool
    atm_offering_active: bool
    dilution_probability: str                   # high, medium, low

    # Overall risk score
    overall_risk_level: RiskLevel
    risk_factors: list[RiskFactor]
```

### Stage 5: Machine Learning Schemas

```python
class MLFeatureSet(BaseModel):
    """Engineered features for ML models."""

    # Metadata
    ticker: str
    timestamp: datetime
    feature_version: str

    # ==========================================================================
    # PRICE FEATURES
    # ==========================================================================
    price_features: PriceFeatures

    # ==========================================================================
    # VOLUME FEATURES
    # ==========================================================================
    volume_features: VolumeFeatures

    # ==========================================================================
    # TECHNICAL FEATURES
    # ==========================================================================
    technical_features: TechnicalFeatures

    # ==========================================================================
    # NEWS/SENTIMENT FEATURES
    # ==========================================================================
    sentiment_features: SentimentFeatures

    # ==========================================================================
    # MARKET CONTEXT FEATURES
    # ==========================================================================
    market_features: MarketFeatures

    # ==========================================================================
    # HVLF-SPECIFIC FEATURES
    # ==========================================================================
    hvlf_features: HVLFFeatures

    # ==========================================================================
    # TIME FEATURES
    # ==========================================================================
    time_features: TimeFeatures

    # Feature vector (flattened for model input)
    feature_vector: list[float]
    feature_names: list[str]


class PriceFeatures(BaseModel):
    """Price-derived features."""

    # Returns at various horizons
    return_1m: float
    return_5m: float
    return_15m: float
    return_30m: float
    return_1h: float
    return_4h: float
    return_1d: float

    # Log returns
    log_return_1m: float
    log_return_5m: float
    log_return_1d: float

    # Momentum
    momentum_5m: float
    momentum_15m: float
    momentum_1h: float

    # Gap features
    gap_pct: float
    gap_filled: bool
    gap_fill_pct: float

    # VWAP deviation
    vwap_deviation: float
    vwap_deviation_zscore: float

    # ATR-normalized features
    atr_normalized_range: float
    atr_normalized_move: float

    # Range position (0-1)
    intraday_range_position: float
    weekly_range_position: float


class VolumeFeatures(BaseModel):
    """Volume-derived features."""

    # Relative volume
    rvol_1m: float
    rvol_5m: float
    rvol_30m: float
    rvol_session: float

    # Volume momentum
    volume_momentum_5m: float
    volume_acceleration: float

    # Buy/sell pressure
    buy_volume_ratio: float
    volume_delta_normalized: float

    # Bid/ask imbalance
    bid_ask_imbalance: float

    # Trade characteristics
    avg_trade_size: float
    trade_count_ratio: float

    # Volume profile position
    above_poc: bool
    distance_to_poc_pct: float


class TechnicalFeatures(BaseModel):
    """Features from technical indicators."""

    # Trend alignment (multi-timeframe)
    trend_alignment_score: float                # -1 to +1

    # RSI features
    rsi_14: float
    rsi_zscore: float
    rsi_divergence: float

    # MACD features
    macd_histogram_normalized: float
    macd_crossover_distance: float

    # Bollinger features
    bb_position: float
    bb_width_percentile: float

    # Moving average features
    price_ma_ratio_9: float
    price_ma_ratio_20: float
    price_ma_ratio_50: float
    ma_spread: float                            # Distance between MAs

    # Pattern features
    pattern_bullish_score: float
    pattern_bearish_score: float
    pattern_strength: float

    # Support/resistance features
    distance_to_support: float
    distance_to_resistance: float
    sr_ratio: float                             # Position between S and R

    # Momentum composite
    momentum_composite: float


class SentimentFeatures(BaseModel):
    """Features from news and social sentiment."""

    # Aggregate sentiment
    news_sentiment: float
    social_sentiment: float
    combined_sentiment: float

    # Sentiment momentum
    sentiment_change_1h: float
    sentiment_change_4h: float

    # Volume of mentions
    news_velocity: float
    social_velocity: float
    mention_acceleration: float

    # Novelty
    news_novelty_score: float                   # Is this new information?

    # Catalyst features
    has_catalyst: bool
    catalyst_type_encoded: int
    catalyst_recency_hours: float

    # Filing features
    recent_sec_filing: bool
    filing_sentiment: float
    offering_risk_score: float


class MarketFeatures(BaseModel):
    """Market context features."""

    # Index features
    spy_return_1h: float
    spy_trend: float
    qqq_return_1h: float

    # VIX features
    vix_level: float
    vix_change: float
    vix_term_structure: float                   # Contango/backwardation

    # Sector features
    sector_return_1h: float
    sector_relative_strength: float

    # Market breadth
    advance_decline_ratio: float
    new_highs_lows_ratio: float

    # Risk-on/risk-off
    risk_appetite_score: float

    # Correlation
    spy_correlation_20d: float
    beta_20d: float


class HVLFFeatures(BaseModel):
    """HVLF-specific features."""

    # Float utilization
    float_utilization: float                    # Volume / Float
    cumulative_float_traded: float

    # Short squeeze features
    short_interest_ratio: float
    days_to_cover: float
    borrow_rate: float | None
    squeeze_score: float                        # Composite

    # Halt features
    halt_probability_score: float
    bars_since_last_halt: int | None

    # Dilution features
    dilution_risk_score: float
    has_shelf_registration: bool
    recent_offering: bool

    # Historical squeeze similarity
    pattern_similarity_to_squeezes: float

    # Retail vs institutional estimate
    retail_flow_estimate: float


class TimeFeatures(BaseModel):
    """Time-based features."""

    # Time of day
    minutes_since_open: int
    minutes_to_close: int
    session: str                                # premarket, regular, afterhours

    # Time encodings (cyclical)
    hour_sin: float
    hour_cos: float
    minute_sin: float
    minute_cos: float

    # Day features
    day_of_week: int
    is_monday: bool
    is_friday: bool
    is_month_end: bool

    # Event proximity
    days_to_earnings: int | None
    days_to_opex: int
    is_fomc_day: bool
    is_cpi_day: bool


class MLPredictions(BaseModel):
    """Output from ML model ensemble."""

    # Primary predictions
    direction: str                              # long, short, neutral
    move_probability: float                     # Probability of significant move
    confidence: float                           # Model confidence

    # Magnitude predictions
    expected_move_pct: float                    # Expected % move
    expected_move_range: tuple[float, float]    # 90% CI

    # Timing predictions
    optimal_entry_window: str | None            # e.g., "next 5 minutes"
    expected_move_duration: str | None

    # Individual model outputs
    model_predictions: dict[str, ModelOutput]

    # Ensemble info
    model_agreement: float                      # 0-1, how much models agree
    ensemble_method: str                        # voting, stacking, etc.

    # Feature importance
    top_features: list[FeatureImportance]

    # Regime detection
    detected_regime: str                        # trending, mean_reverting, volatile
    regime_confidence: float

    # Risk metrics
    predicted_volatility: float
    tail_risk_score: float

    # Anomaly detection
    is_anomalous: bool
    anomaly_score: float
    anomaly_type: str | None                    # manipulation, regime_change, etc.


class ModelOutput(BaseModel):
    """Output from individual ML model."""

    model_name: str                             # xgboost, lstm, etc.
    model_version: str

    prediction: str                             # long, short, neutral
    probability: float
    confidence: float

    # Model-specific outputs
    raw_output: float | list[float]

    # Performance metrics (recent)
    recent_accuracy: float
    recent_sharpe: float


class FeatureImportance(BaseModel):
    """Feature importance from model."""

    feature_name: str
    importance_score: float
    direction: str                              # positive, negative


class BacktestResults(BaseModel):
    """Results from strategy backtesting."""

    # Metadata
    backtest_id: str
    strategy_name: str
    start_date: date
    end_date: date
    initial_capital: float

    # Performance metrics
    total_return_pct: float
    annualized_return_pct: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    max_drawdown_pct: float
    max_drawdown_duration_days: int

    # Trade statistics
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    avg_winner_pct: float
    avg_loser_pct: float
    largest_winner_pct: float
    largest_loser_pct: float
    profit_factor: float
    expectancy: float
    avg_trade_duration_minutes: float

    # Risk metrics
    daily_var_95: float
    daily_var_99: float
    tail_ratio: float
    ulcer_index: float

    # Drawdown analysis
    drawdowns: list[DrawdownPeriod]

    # Monthly returns
    monthly_returns: dict[str, float]

    # Trade distribution
    trades_by_hour: dict[int, int]
    trades_by_day: dict[str, int]

    # Walk-forward results
    walk_forward_windows: list[WalkForwardWindow]
    walk_forward_consistency: float

    # Monte Carlo results
    monte_carlo: MonteCarloResults


class DrawdownPeriod(BaseModel):
    """A drawdown period."""

    start_date: date
    end_date: date | None
    recovery_date: date | None
    max_drawdown_pct: float
    duration_days: int
    recovery_days: int | None


class WalkForwardWindow(BaseModel):
    """Results from one walk-forward window."""

    train_start: date
    train_end: date
    test_start: date
    test_end: date

    # Train performance
    train_sharpe: float
    train_win_rate: float

    # Test performance
    test_sharpe: float
    test_win_rate: float
    test_return_pct: float

    # Degradation
    performance_degradation: float              # Test vs Train


class MonteCarloResults(BaseModel):
    """Monte Carlo simulation results."""

    num_simulations: int

    # Return distribution
    median_return: float
    return_5th_percentile: float
    return_95th_percentile: float

    # Drawdown distribution
    median_max_drawdown: float
    max_drawdown_95th_percentile: float

    # Ruin probability
    probability_of_ruin: float                  # P(account < X%)
    ruin_threshold_pct: float

    # Optimal sizing
    optimal_kelly_fraction: float
    recommended_position_size: float            # Half-Kelly or conservative

    # Confidence intervals
    sharpe_95_ci: tuple[float, float]
    return_95_ci: tuple[float, float]


class MLEnhancedSynthesis(BaseModel):
    """Combined ML outputs with research synthesis."""

    # ML predictions
    predictions: MLPredictions
    backtest_results: BacktestResults

    # Feature importance analysis
    key_drivers: list[str]
    driver_explanation: str

    # Regime analysis
    current_regime: str
    regime_history: list[RegimeChange]
    regime_appropriate_strategies: list[str]

    # Signal strength
    signal_strength: float                      # 0-100
    signal_quality: str                         # strong, moderate, weak

    # Recommendations
    ml_recommended_action: str                  # long, short, wait
    ml_recommended_sizing: float                # % of normal size
    ml_confidence_tier: str                     # high, medium, low

    # Caveats
    model_limitations: list[str]
    data_quality_issues: list[str]


class RegimeChange(BaseModel):
    """A detected regime change."""

    timestamp: datetime
    from_regime: str
    to_regime: str
    confidence: float
    driver: str                                 # What caused the change
```

### Stage 6: Trading Strategy Options

```python
class TradingStrategyOption(BaseModel):
    """A candidate HVLF trading strategy."""

    option_id: str
    strategy_name: str                          # "Pre-Market Gap & Go"
    strategy_type: str                          # momentum, breakout, squeeze, fade

    # Core thesis
    thesis: str
    edge_description: str

    # Setup criteria
    setup_criteria: SetupCriteria

    # Entry rules
    entry_rules: EntryRules

    # Exit rules
    exit_rules: ExitRules

    # Position sizing
    position_sizing: PositionSizing

    # Expected performance
    expected_win_rate: float
    expected_avg_winner: float                  # R-multiple
    expected_avg_loser: float                   # R-multiple
    expected_profit_factor: float

    # Conditions
    best_market_conditions: list[str]
    avoid_conditions: list[str]

    # Risks
    primary_risks: list[str]
    risk_level: RiskLevel


class SetupCriteria(BaseModel):
    """Criteria for identifying valid HVLF setups."""

    # Float requirements
    float_max: int
    float_min: int

    # Price/volume
    price_range: tuple[float, float]
    min_volume: int
    min_relative_volume: float

    # Technical requirements
    gap_requirement: GapRequirement | None
    price_vs_vwap: str | None                   # above, below, any
    premarket_volume_min: int | None

    # Catalyst requirements
    catalyst_required: bool
    catalyst_types: list[str] | None

    # Time requirements
    valid_times: list[TimeWindow]

    # Additional filters
    sector_filter: list[str] | None
    exclude_biotech_binary: bool = True


class EntryRules(BaseModel):
    """Precise entry rules for the strategy."""

    # Trigger
    entry_trigger: str                          # "Break of premarket high"
    confirmation_required: list[str]

    # Entry type
    entry_order_type: str                       # limit, market, stop_limit
    entry_timing: str                           # immediate, pullback, breakout

    # Scaling
    scale_in: bool = False
    scale_in_levels: list[ScaleLevel] | None

    # Invalidation
    entry_invalidation: list[str]
    max_chase_pct: float                        # Don't chase more than X%


class ExitRules(BaseModel):
    """Precise exit rules for the strategy."""

    # Stop loss
    initial_stop_type: str                      # fixed, atr, level, time
    initial_stop_value: float | str

    # Profit targets
    profit_targets: list[ProfitTarget]

    # Trailing stop
    trailing_stop: TrailingStop | None

    # Time-based exits
    time_stop: TimeStop | None
    end_of_day_rule: str                        # close_all, hold_winners, trail

    # Panic exits
    panic_exit_triggers: list[str]              # halt resume, offering news, etc.


class ProfitTarget(BaseModel):
    """A profit target level."""
    target_type: str                            # r_multiple, percentage, level
    target_value: float
    size_to_exit: float                         # % of position
    action_after: str                           # trail_remainder, hold, exit_all
```

### Stage 6: Trading Strategy Document

```python
class TradingStrategyDocument(BaseModel):
    """Complete HVLF trading strategy document."""

    # Metadata
    strategy_name: str
    version: str
    created_at: str

    # Executive summary
    executive_summary: str
    edge_statement: str

    # Strategy overview
    strategy_type: str
    timeframe: str
    expected_trades_per_day: str
    expected_hold_time: str

    # Complete rules
    scanner_criteria: ScannerCriteria
    setup_criteria: SetupCriteria
    entry_rules: EntryRules
    exit_rules: ExitRules
    position_sizing: PositionSizing

    # Pre-trade checklist
    pre_trade_checklist: list[ChecklistItem]

    # Trade management
    trade_management_rules: list[ManagementRule]

    # Performance expectations
    expected_metrics: ExpectedMetrics

    # Market conditions
    ideal_conditions: list[str]
    avoid_conditions: list[str]

    # Examples
    example_trades: list[ExampleTrade]
```

### Stage 7: Execution Plan

```python
class ExecutionPlan(BaseModel):
    """Trade execution methodology."""

    # Pre-market routine
    pre_market_routine: list[RoutineStep]

    # Order execution
    order_flow: OrderFlow

    # Position management
    position_management: PositionManagement

    # Scaling methodology
    scale_in_approach: ScaleApproach | None
    scale_out_approach: ScaleApproach

    # Hot keys / automation
    recommended_hotkeys: list[HotKey]
    automation_rules: list[AutomationRule] | None

    # Communication
    trade_logging_requirements: list[str]
    alert_setup: list[AlertConfig]


class OrderFlow(BaseModel):
    """Order execution flow."""

    entry_order_sequence: list[OrderStep]
    stop_order_placement: str                   # with_entry, after_fill, bracket
    target_order_placement: str

    # Order types by scenario
    momentum_entry: str                         # market, limit_chase
    pullback_entry: str
    breakout_entry: str

    # Slippage management
    max_slippage_acceptable: float
    slippage_abort_threshold: float
```

### Stage 8: Risk Management Plan

```python
class RiskManagementPlan(BaseModel):
    """HVLF-specific risk management."""

    # Position risk
    max_risk_per_trade: float                   # Dollar amount
    max_risk_per_trade_pct: float
    position_size_calculator: PositionSizeFormula

    # Daily risk
    max_daily_loss: float
    max_daily_loss_pct: float
    daily_loss_actions: list[LossAction]

    # HVLF-specific risks
    halt_protocol: HaltProtocol
    offering_protocol: OfferingProtocol
    gap_down_protocol: GapProtocol
    liquidity_crisis_protocol: LiquidityCrisisProtocol

    # Concentration risk
    max_sector_exposure: float
    max_correlated_positions: int

    # Overnight risk
    overnight_hold_rules: OvernightRules

    # Recovery protocols
    tilt_prevention: TiltPrevention
    losing_streak_protocol: LosingStreakProtocol


class HaltProtocol(BaseModel):
    """Protocol for trading halts."""

    pre_halt_actions: list[str]
    during_halt_actions: list[str]
    halt_resume_scenarios: list[HaltResumeScenario]

    # By halt type
    luld_pause_response: str
    news_halt_response: str
    circuit_breaker_response: str


class OfferingProtocol(BaseModel):
    """Protocol for offering announcements."""

    warning_signs: list[str]
    immediate_actions: list[str]
    position_reduction_rules: str
    re_entry_criteria: list[str] | None
```

---

## Output Directory Structure

```
output/
└── hvlf_strategy_{TIMESTAMP}/
    │
    ├── pipeline_state.json              # Complete pipeline state
    │
    ├── stages/                          # Individual stage I/O
    │   │
    │   ├── stage_01_normalization/
    │   │   ├── input.json               # RawTradingIdea
    │   │   └── output.json              # NormalizedTradingBrief
    │   │
    │   ├── stage_02_context/
    │   │   ├── input.json
    │   │   └── output.json              # TradingRequirementsContext
    │   │
    │   ├── stage_03_news/               # NEWS AGGREGATION (NEW)
    │   │   ├── financial_news/
    │   │   │   ├── input.json
    │   │   │   └── output.json          # RawNewsData
    │   │   ├── sec_filings/
    │   │   │   ├── input.json
    │   │   │   └── output.json          # SECFilingsData
    │   │   ├── social_sentiment/
    │   │   │   ├── input.json
    │   │   │   └── output.json          # SocialSentimentData
    │   │   ├── nlp_processing/
    │   │   │   ├── input.json
    │   │   │   └── output.json          # NLPAnalysis
    │   │   └── news_intelligence.json   # NewsIntelligence (merged)
    │   │
    │   ├── stage_04_research/           # MARKET RESEARCH (6 parallel agents)
    │   │   ├── market_structure/
    │   │   │   ├── input.json
    │   │   │   └── output.json          # MarketStructureIntelligence
    │   │   ├── catalyst/
    │   │   │   ├── input.json
    │   │   │   └── output.json          # CatalystIntelligence
    │   │   ├── technical_analysis/      # ENHANCED TECHNICAL (NEW)
    │   │   │   ├── input.json
    │   │   │   ├── output.json          # AdvancedTechnicalIntelligence
    │   │   │   ├── indicators/
    │   │   │   │   ├── trend.json
    │   │   │   │   ├── momentum.json
    │   │   │   │   ├── volatility.json
    │   │   │   │   └── volume.json
    │   │   │   ├── patterns/
    │   │   │   │   ├── candlestick.json
    │   │   │   │   └── chart.json
    │   │   │   └── levels/
    │   │   │       ├── support_resistance.json
    │   │   │       ├── pivots.json
    │   │   │       └── fibonacci.json
    │   │   ├── risk_liquidity/
    │   │   │   ├── input.json
    │   │   │   └── output.json          # RiskLiquidityAssessment
    │   │   ├── social_sentiment/
    │   │   │   ├── input.json
    │   │   │   └── output.json          # SocialSentimentIntelligence
    │   │   ├── institutional_flow/
    │   │   │   ├── input.json
    │   │   │   └── output.json          # InstitutionalFlowIntelligence
    │   │   └── research_synthesis.json  # HVLFResearchSynthesis (merged)
    │   │
    │   ├── stage_05_ml/                 # MACHINE LEARNING (NEW)
    │   │   ├── feature_engineering/
    │   │   │   ├── input.json
    │   │   │   ├── output.json          # MLFeatureSet
    │   │   │   ├── features/
    │   │   │   │   ├── price_features.json
    │   │   │   │   ├── volume_features.json
    │   │   │   │   ├── technical_features.json
    │   │   │   │   ├── sentiment_features.json
    │   │   │   │   ├── market_features.json
    │   │   │   │   ├── hvlf_features.json
    │   │   │   │   └── time_features.json
    │   │   │   └── feature_vector.npy   # NumPy array
    │   │   ├── ml_predictions/
    │   │   │   ├── input.json
    │   │   │   ├── output.json          # MLPredictions
    │   │   │   └── models/
    │   │   │       ├── xgboost_output.json
    │   │   │       ├── lightgbm_output.json
    │   │   │       ├── lstm_output.json
    │   │   │       ├── transformer_output.json
    │   │   │       └── ensemble_weights.json
    │   │   ├── backtesting/
    │   │   │   ├── input.json
    │   │   │   ├── output.json          # BacktestResults
    │   │   │   ├── equity_curve.csv
    │   │   │   ├── trades.csv
    │   │   │   ├── monthly_returns.csv
    │   │   │   ├── drawdowns.csv
    │   │   │   └── walk_forward/
    │   │   │       └── window_{N}.json
    │   │   ├── monte_carlo/
    │   │   │   ├── simulations.csv
    │   │   │   └── results.json         # MonteCarloResults
    │   │   └── ml_synthesis.json        # MLEnhancedSynthesis
    │   │
    │   ├── stage_06_options/
    │   │   ├── input.json
    │   │   └── output.json              # TradingStrategyOptions
    │   │
    │   ├── stage_07_evaluation/
    │   │   ├── input.json
    │   │   └── output.json              # StrategyEvaluationResults
    │   │
    │   ├── stage_08_synthesis/
    │   │   ├── input.json
    │   │   └── output.json              # TradingStrategyDocument
    │   │
    │   ├── stage_09_execution/
    │   │   ├── input.json
    │   │   └── output.json              # ExecutionPlan
    │   │
    │   ├── stage_10_risk/
    │   │   ├── input.json
    │   │   └── output.json              # RiskManagementPlan
    │   │
    │   ├── stage_11_validation/
    │   │   ├── input.json
    │   │   └── output.json              # ValidationReport
    │   │
    │   └── stage_12_packaging/
    │       ├── input.json
    │       └── output.json              # PackagedTradingStrategy
    │
    ├── deliverables/                    # Final outputs
    │   ├── trading_playbook.md          # Complete strategy playbook
    │   ├── trading_playbook.pdf         # PDF version
    │   ├── quick_reference_card.md      # 1-page cheat sheet
    │   ├── scanner_criteria.json        # Export for scanner setup
    │   ├── alert_configs.json           # Alert platform configs
    │   ├── backtest_params.json         # Backtesting parameters
    │   ├── trade_journal_template.md    # Journal template
    │   │
    │   ├── ml_exports/                  # ML-SPECIFIC EXPORTS (NEW)
    │   │   ├── model_weights/           # Trained model files
    │   │   │   ├── xgboost_model.json
    │   │   │   ├── lightgbm_model.txt
    │   │   │   └── lstm_model.h5
    │   │   ├── feature_config.json      # Feature engineering config
    │   │   ├── scaler_params.json       # Normalization parameters
    │   │   ├── prediction_api.py        # Standalone prediction script
    │   │   └── requirements.txt         # ML dependencies
    │   │
    │   └── dashboards/                  # VISUALIZATION EXPORTS (NEW)
    │       ├── technical_analysis.html  # Interactive TA dashboard
    │       ├── sentiment_timeline.html  # Sentiment over time
    │       ├── backtest_report.html     # Backtest visualization
    │       └── feature_importance.html  # ML feature analysis
    │
    ├── data/                            # RAW DATA CACHE (NEW)
    │   ├── news/
    │   │   └── {date}/
    │   │       ├── articles.json
    │   │       └── social.json
    │   ├── prices/
    │   │   └── {ticker}_{timeframe}.csv
    │   └── features/
    │       └── {ticker}_features.parquet
    │
    ├── traces/
    │   ├── agent_traces.json
    │   ├── timeline.json
    │   └── ml_training_logs/            # ML TRAINING LOGS (NEW)
    │       ├── hyperparameter_search.json
    │       ├── training_metrics.json
    │       └── validation_curves.json
    │
    └── report.md                        # Pipeline execution report
```

---

## Final Report Template

```markdown
# HVLF Trading Strategy Generation Report

## Run Information
- **Run ID:** {run_id}
- **Generated:** {timestamp}
- **Status:** {status}
- **Duration:** {duration}

## Input Summary
**Trading Thesis:** {raw_idea}
**Account Size:** ${account_size}
**Risk Tolerance:** {risk_tolerance}

## Strategy Generated

### {strategy_name}

**Type:** {strategy_type}
**Timeframe:** {timeframe}
**Edge:** {edge_statement}

### Scanner Criteria
| Parameter | Value |
|-----------|-------|
| Float | < {float_max} |
| Price | ${price_min} - ${price_max} |
| Volume | > {min_volume} |
| Relative Volume | > {min_rvol}x |

### Entry Rules
{entry_rules_summary}

### Exit Rules
| Type | Rule |
|------|------|
| Stop Loss | {stop_rule} |
| Target 1 | {target_1} |
| Target 2 | {target_2} |
| Trailing | {trailing_rule} |

### Position Sizing
- **Risk per trade:** ${risk_amount} ({risk_pct}%)
- **Formula:** {position_formula}

### Expected Performance
| Metric | Value |
|--------|-------|
| Win Rate | {win_rate}% |
| Avg Winner | {avg_winner}R |
| Avg Loser | {avg_loser}R |
| Profit Factor | {profit_factor} |
| Expected Daily P&L | ${expected_pnl} |

## Risk Management Summary
- **Max Daily Loss:** ${max_daily_loss}
- **Halt Protocol:** {halt_summary}
- **Offering Protocol:** {offering_summary}

## Validation Results
- **Status:** {validation_status}
- **Consistency Score:** {consistency_score}
- **Issues Found:** {issue_count}

## Deliverables
- trading_playbook.md
- quick_reference_card.md
- scanner_criteria.json
- backtest_params.json

## Warnings
{warnings_list}

---
*Generated by HVLF Strategy Pipeline v1.0*
```

---

## Usage Example

```python
from pathlib import Path
from src.pipeline import run_hvlf_pipeline
from src.models.hvlf_schemas import HVLFPipelineConfig

# Configure pipeline
config = HVLFPipelineConfig(
    account_size=25000,
    max_risk_per_trade_pct=0.02,      # 2% risk per trade
    max_daily_loss_pct=0.06,          # 6% max daily loss
    trading_style="intraday",
    float_max=10_000_000,
    price_range=(2.0, 15.0),
)

# Run pipeline
result = await run_hvlf_pipeline(
    idea="HVLF momentum breakout strategy for pre-market gappers with news catalyst",
    config=config,
    output_dir=Path("./output"),
)

# Access results
print(f"Strategy: {result.trading_strategy_document.strategy_name}")
print(f"Expected Win Rate: {result.trading_strategy_document.expected_metrics.win_rate}%")
print(f"Scanner Criteria: {result.packaged_outputs.scanner_criteria}")
```

---

## HVLF-Specific Considerations

### Why Low Float Matters
- Fewer shares available = easier to move price
- Supply/demand imbalance creates momentum
- Short squeezes more likely
- Higher volatility = larger moves

### Key Risks
1. **Liquidity Risk** - Wide spreads, slippage on exits
2. **Halt Risk** - LULD pauses, news halts
3. **Dilution Risk** - ATM offerings, shelf registrations
4. **Gap Risk** - Overnight gaps against position
5. **Manipulation Risk** - Pump and dump schemes

### Best Practices
- Never hold overnight without hard catalyst
- Size positions for worst-case slippage
- Have halt protocols ready
- Monitor SEC filings for offering risk
- Track short interest and borrow rates
- Use level 2 for entry/exit timing

---

## News Aggregation Configuration

### Supported News Sources

| Source | Type | Data Provided | Rate Limit | API Required |
|--------|------|---------------|------------|--------------|
| Reuters | Financial News | Headlines, summaries | Varies | Yes |
| Bloomberg | Financial News | Full articles | Enterprise | Yes |
| Benzinga | Stock News | Headlines, sentiment | 100/min | Yes |
| PRNewswire | Press Releases | Full text | Unlimited | No |
| GlobeNewswire | Press Releases | Full text | Unlimited | No |
| AccessWire | Press Releases | Full text | Unlimited | No |
| BusinessWire | Press Releases | Full text | Unlimited | No |
| SEC EDGAR | Filings | All public filings | 10/sec | No |

### Social Media Sources

| Platform | Data Collected | Sentiment Model | Update Frequency |
|----------|----------------|-----------------|------------------|
| Twitter/X | Cashtag mentions, influencer posts | RoBERTa | Real-time |
| StockTwits | All ticker mentions | Custom LSTM | Real-time |
| Reddit (WSB, stocks) | Posts, comments | FinBERT | 1 minute |
| Discord | Trading server mentions | VADER + GPT | 5 minutes |
| Telegram | Channel broadcasts | VADER | 5 minutes |

### NLP Models Used

```python
class NLPConfig(BaseModel):
    """NLP processing configuration."""

    # Sentiment models
    sentiment_models: list[str] = [
        "ProsusAI/finbert",              # Financial sentiment
        "cardiffnlp/twitter-roberta-base-sentiment",  # Social media
        "nlptown/bert-base-multilingual-uncased-sentiment",  # General
    ]

    # Entity extraction
    ner_model: str = "dslim/bert-base-NER"

    # Event classification
    event_classifier: str = "custom-hvlf-event-classifier"

    # Ensemble weights
    sentiment_weights: dict[str, float] = {
        "finbert": 0.5,
        "roberta": 0.3,
        "vader": 0.2,
    }

    # Processing settings
    max_articles_per_source: int = 100
    lookback_hours: int = 24
    min_relevance_score: float = 0.3
```

---

## Advanced Technical Analysis Configuration

### Indicator Configuration

```python
class TechnicalAnalysisConfig(BaseModel):
    """Configuration for technical analysis engine."""

    # Timeframes to analyze
    timeframes: list[str] = ["1m", "5m", "15m", "30m", "1h", "4h", "1d"]

    # Moving average periods
    sma_periods: list[int] = [10, 20, 50, 100, 200]
    ema_periods: list[int] = [9, 12, 21, 50, 200]

    # Momentum settings
    rsi_periods: list[int] = [7, 14, 21]
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9

    # Volatility settings
    atr_periods: list[int] = [7, 14, 21]
    bb_period: int = 20
    bb_std: float = 2.0

    # Volume profile
    volume_profile_bins: int = 50
    volume_profile_lookback: int = 20  # days

    # Pattern detection
    pattern_min_confidence: float = 0.7
    candlestick_patterns: list[str] = [
        "doji", "hammer", "engulfing", "morning_star",
        "evening_star", "shooting_star", "harami"
    ]
    chart_patterns: list[str] = [
        "flag", "triangle", "wedge", "head_shoulders",
        "double_top", "double_bottom", "channel"
    ]

    # Support/Resistance
    sr_lookback_bars: int = 100
    sr_min_touches: int = 2
    sr_tolerance_pct: float = 0.5
```

---

## Machine Learning Configuration

### Model Configuration

```python
class MLConfig(BaseModel):
    """Machine learning pipeline configuration."""

    # Feature engineering
    feature_lookback_bars: int = 100
    feature_scaling: str = "robust"          # robust, standard, minmax

    # Model selection
    models_enabled: list[str] = [
        "xgboost",
        "lightgbm",
        "catboost",
        "lstm",
        "transformer",
        "random_forest",
    ]

    # Ensemble settings
    ensemble_method: str = "weighted_voting"  # voting, stacking, blending
    ensemble_weight_method: str = "performance"  # equal, performance, dynamic

    # Training settings
    train_window_days: int = 180
    validation_window_days: int = 30
    retraining_frequency: str = "weekly"

    # Hyperparameter optimization
    optimization_method: str = "optuna"
    optimization_trials: int = 100
    optimization_metric: str = "sharpe_ratio"

    # Cross-validation
    cv_method: str = "walk_forward"
    cv_splits: int = 5

    # Prediction settings
    prediction_horizon: str = "1h"           # Time horizon for predictions
    probability_threshold: float = 0.6       # Min prob to generate signal
    min_model_agreement: float = 0.6         # Min % of models agreeing


class XGBoostConfig(BaseModel):
    """XGBoost model configuration."""

    objective: str = "binary:logistic"
    eval_metric: str = "auc"
    max_depth: int = 6
    learning_rate: float = 0.1
    n_estimators: int = 100
    subsample: float = 0.8
    colsample_bytree: float = 0.8
    reg_alpha: float = 0.1
    reg_lambda: float = 1.0
    early_stopping_rounds: int = 10


class LSTMConfig(BaseModel):
    """LSTM model configuration."""

    sequence_length: int = 60
    lstm_units: list[int] = [128, 64]
    dropout: float = 0.2
    dense_units: list[int] = [32]
    optimizer: str = "adam"
    learning_rate: float = 0.001
    batch_size: int = 32
    epochs: int = 100
    early_stopping_patience: int = 10


class TransformerConfig(BaseModel):
    """Transformer model configuration."""

    d_model: int = 64
    nhead: int = 4
    num_encoder_layers: int = 2
    dim_feedforward: int = 256
    dropout: float = 0.1
    sequence_length: int = 60
```

### Backtesting Configuration

```python
class BacktestConfig(BaseModel):
    """Backtesting configuration."""

    # Data settings
    start_date: date
    end_date: date
    initial_capital: float = 100000
    commission_per_share: float = 0.005
    slippage_pct: float = 0.001

    # Position sizing
    position_sizing_method: str = "fixed_risk"  # fixed_risk, kelly, volatility
    max_position_pct: float = 0.10
    risk_per_trade_pct: float = 0.02

    # Execution simulation
    use_limit_orders: bool = True
    max_slippage_pct: float = 0.02
    partial_fills: bool = True

    # Walk-forward settings
    walk_forward_train_days: int = 180
    walk_forward_test_days: int = 30
    walk_forward_step_days: int = 30

    # Monte Carlo settings
    monte_carlo_simulations: int = 10000
    monte_carlo_confidence: float = 0.95
```

---

## Data Sources & APIs

### Market Data

| Provider | Data Type | Latency | Cost |
|----------|-----------|---------|------|
| Polygon.io | Trades, quotes, bars | Real-time | $199/mo |
| Alpaca | Trades, bars | Real-time | Free (with account) |
| IEX Cloud | Quotes, fundamentals | 15-min delay | $9/mo+ |
| Yahoo Finance | Daily bars | EOD | Free |
| Alpha Vantage | Bars, indicators | 1 min delay | Free tier |

### Alternative Data

| Provider | Data Type | Use Case |
|----------|-----------|----------|
| Quiver Quant | Congress trades, lobbying | Sentiment |
| Unusual Whales | Options flow | Institutional signals |
| Fintel | Short interest, ownership | Float analysis |
| Ortex | Real-time SI, borrow rates | Squeeze detection |
| Finra | Short volume | Daily shorts |

### News & Social

| Provider | Coverage | API |
|----------|----------|-----|
| Benzinga | Stock news, ratings | REST |
| NewsAPI | General news | REST |
| Twitter API | Social mentions | REST/Stream |
| Reddit API (PRAW) | Subreddit posts | REST |
| Discord.py | Server monitoring | WebSocket |

---

## Usage Example (Enhanced)

```python
from pathlib import Path
from src.pipeline import run_hvlf_pipeline
from src.models.hvlf_schemas import (
    HVLFPipelineConfig,
    MLConfig,
    TechnicalAnalysisConfig,
    NLPConfig,
    BacktestConfig,
)

# Configure ML
ml_config = MLConfig(
    models_enabled=["xgboost", "lightgbm", "lstm"],
    ensemble_method="weighted_voting",
    prediction_horizon="30m",
    probability_threshold=0.65,
)

# Configure Technical Analysis
ta_config = TechnicalAnalysisConfig(
    timeframes=["1m", "5m", "15m", "1h"],
    pattern_min_confidence=0.75,
)

# Configure News/NLP
nlp_config = NLPConfig(
    sentiment_models=["ProsusAI/finbert"],
    lookback_hours=12,
)

# Configure Backtesting
backtest_config = BacktestConfig(
    start_date=date(2023, 1, 1),
    end_date=date(2024, 1, 1),
    initial_capital=50000,
    walk_forward_train_days=90,
)

# Main pipeline config
config = HVLFPipelineConfig(
    # Account
    account_size=25000,
    max_risk_per_trade_pct=0.02,
    max_daily_loss_pct=0.06,

    # HVLF criteria
    float_max=10_000_000,
    price_range=(2.0, 15.0),
    min_volume=500_000,

    # Sub-configs
    ml_config=ml_config,
    ta_config=ta_config,
    nlp_config=nlp_config,
    backtest_config=backtest_config,

    # Features
    enable_news_aggregation=True,
    enable_ml_predictions=True,
    enable_backtesting=True,
)

# Run pipeline
result = await run_hvlf_pipeline(
    idea="HVLF momentum breakout with news catalyst and ML confirmation",
    config=config,
    output_dir=Path("./output"),
)

# Access ML-enhanced results
print(f"Strategy: {result.trading_strategy_document.strategy_name}")
print(f"ML Direction: {result.ml_synthesis.predictions.direction}")
print(f"ML Confidence: {result.ml_synthesis.predictions.confidence:.2%}")
print(f"Backtest Sharpe: {result.backtest_results.sharpe_ratio:.2f}")
print(f"Backtest Win Rate: {result.backtest_results.win_rate:.1%}")
print(f"Key Features: {result.ml_synthesis.key_drivers[:5]}")
```

---

## Real-Time Signal Generation

For live trading, the pipeline can generate real-time signals:

```python
class RealTimeSignal(BaseModel):
    """Real-time trading signal from ML pipeline."""

    # Identification
    signal_id: str
    ticker: str
    timestamp: datetime

    # Signal
    direction: str                # long, short
    strength: float               # 0-1
    confidence: float             # 0-1

    # Entry
    entry_price: float
    entry_type: str               # market, limit
    limit_price: float | None

    # Exit
    stop_loss: float
    target_1: float
    target_2: float | None
    trailing_stop: float | None

    # Position sizing
    suggested_shares: int
    suggested_risk_dollars: float

    # Supporting data
    ml_predictions: MLPredictions
    news_catalyst: str | None
    technical_setup: str
    sentiment_score: float

    # Timing
    valid_until: datetime
    urgency: str                  # immediate, within_5m, within_15m

    # Risk warnings
    warnings: list[str]
```

### Signal Generation Flow

```
News Event → NLP Analysis → Feature Update → ML Prediction → Signal Generation
     ↓            ↓              ↓               ↓               ↓
  < 100ms      < 200ms       < 50ms          < 100ms         < 50ms
                                                              ─────────
                                                              < 500ms total
```
