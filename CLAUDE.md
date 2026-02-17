---
noteId: "ee5cf9400acd11f19e648d993c6d17ab"
tags: []

---

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Trading Strategy Generator is a multi-agent pipeline that transforms raw algorithmic trading ideas into complete, backtestable strategies with executable Python code. The system uses a coordinator/dispatcher pattern where a central orchestrator routes work to specialized trading-focused agents.

## Commands

```bash
# Install dependencies
uv sync

# Run with a strategy idea
uv run python main.py "Momentum strategy on crypto using RSI and MACD"

# Interactive mode
uv run python main.py --interactive

# With options
uv run python main.py "Mean reversion on forex" --asset forex --timeframe 1h --framework vectorbt

# List available TT2 strategy templates
uv run python main.py --list-strategies

# Use a TT2 strategy template
uv run python main.py --strategy tt2-doji-day-one "MULN gapped up 50%, closed red"

# Use custom pipeline config
uv run python main.py --pipeline-config config/my-pipeline.yaml "strategy idea"

# Use original v1 orchestrator
uv run python main.py --use-v1 "strategy idea"
```

## Architecture

### Pipeline Stages

The system processes input through 10 sequential stages:

1. **Strategy Ideation** - Parse idea, identify strategy family, asset class, timeframe
2. **Market Context** - Analyze regime, liquidity, execution considerations
3. **Research (parallel)**:
   - Market Research - Academic papers, historical patterns
   - Strategy Archetypes - Match to known strategy templates
   - Similar Strategies - Find comparable strategies
   - Feasibility Assessment - Capital, infrastructure needs
4. **Strategy Variants** - Generate 3-5 distinct strategy variations
5. **Evaluation** - Score variants on expected Sharpe, drawdown, etc.
6. **Strategy Specification** - Full trading rules, entry/exit, position sizing
7. **Implementation Plan** - Code architecture, module design
8. **Risk Assessment** - Position, portfolio, market risks
9. **Validation** - Check for overfitting, lookahead bias
10. **Code Generation** - Produce executable Python code

### Directory Structure

```
src/
├── models/
│   ├── schemas.py          # Trading-specific Pydantic models
│   └── pipeline_config.py  # Modular pipeline configuration models
├── agents/
│   └── base.py             # Base agent class
├── pipeline/
│   ├── orchestrator.py     # Original TradingStrategyOrchestrator (v1)
│   ├── orchestrator_v2.py  # Modular orchestrator with YAML config
│   └── stage_executor.py   # Multi-node stage execution
├── knowledge/
│   ├── loader.py           # Strategy knowledge base loader
│   ├── strategies/tt2/     # TT2 strategy templates (YAML)
│   └── algo-trading-knowledge/  # Symlink to external knowledge base
├── templates/
│   ├── strategy-ideation-agent.md
│   ├── tt2-strategy-matcher-agent.md
│   ├── dilution-analysis-agent.md
│   └── ... (other agent templates)
└── utils/
config/
└── pipeline.yaml           # Default pipeline configuration
docs/
└── MODULAR_PIPELINE.md     # Comprehensive pipeline documentation
```

### Key Data Models

```python
# Asset classes
AssetClass: equities | crypto | forex | futures

# Strategy families
StrategyFamily: momentum | mean_reversion | trend_following | breakout | stat_arb | volatility | ml_based

# Timeframes
Timeframe: 1m | 5m | 15m | 1h | 4h | 1d | 1w

# Key outputs
StrategySpecification  # Full trading rules
CodeOutput             # Generated Python code
BacktestMetrics        # Sharpe, drawdown, win rate, etc.
```

### Target Frameworks

- **VectorBT** (default) - Fast vectorized backtesting
- **Backtrader** - Event-driven backtesting
- **Zipline** - Quantopian-style
- **Custom** - Framework-agnostic code

### Modular Pipeline (v2)

The pipeline uses a YAML-driven plug-and-play architecture:

- **Up to 10 nodes per stage** - Run multiple agents in parallel
- **4 execution modes** - `sequential`, `parallel`, `conditional`, `ensemble`
- **5 aggregation strategies** - `merge`, `synthesis`, `voting`, `weighted_voting`, `select_first`
- **Conditional nodes** - Enable/disable based on runtime conditions

See `docs/MODULAR_PIPELINE.md` for complete documentation.

### TT2 Strategy Templates

Tim Grittani's Trading Tickers 2 strategies are codified as templates:

**Shorts:**
- `tt2-frontside-short` - Day 2+ multi-day runners
- `tt2-doji-day-one` - 40%+ gapper closing below open (84% gap down rate)
- `tt2-bounce-short` - Failed bounce into resistance
- `tt2-overextended-gap-down` - Gap down from extended stock
- `tt2-daily-resistance-short` - Daily chart resistance rejection

**Longs:**
- `tt2-reversal-long` - 300%+ runner after first red day
- `tt2-afternoon-breakout` - 60min consolidation breakout
- `tt2-multi-day-breakout` - 3+ day base breakout

**Risk Rules (Golden Rule):**
- Never add to a losing position
- 12% max loss per trade
- Position size based on chart-defined stop distance

### Knowledge Base

The knowledge base at `src/knowledge/` contains:
- **TT2 Strategies** (`strategies/tt2/`) - YAML strategy templates
- **Strategy Templates** (`strategies/`) - Categorized strategy YAML files:
  - `low-cap/` - Low-cap momentum, parabolic shorts, float rotation
  - `mid-cap/` - Relative weakness, momentum factor strategies
  - `large-cap/` - Pairs cointegration, multi-factor strategies
  - `options/` - VRP harvesting, iron condor, gamma scalping
  - `systematic/` - Trend following, mean reversion, regime detection
  - `ml-based/` - LSTM prediction, XGBoost factor timing
- **Algo Trading Knowledge** (`algo-trading-knowledge/`) - External knowledge base with:
  - Books on ML for finance, algorithmic trading
  - Analysis notebooks and research
  - Domain knowledge documentation

### External References

- **QuantConnect Lean** (`/Users/nvega/Documents/src/algo/quantconnect/Lean`) - Open-source algorithmic trading engine:
  - C# implementation of backtesting and live trading
  - Reference for strategy patterns, indicators, and execution
  - Universe selection, alpha models, risk management patterns
  - Use as reference for code generation targeting QuantConnect

### QuantConnect Code Generation

- **QC Templates** (`src/qc/`) - QuantConnect strategy generation:
  - `comprehensive_strategy_template.py` - Full strategy with all elements
  - `QUANTCONNECT_LEAN_SPECIFICATION.md` - Complete framework specification
  - Use specification for generating QuantConnect algorithms

## Swapping Pipeline Elements

To customize the pipeline, edit `config/pipeline.yaml`:

```yaml
# Add a new node to research stage
stages:
  - stage_id: 3
    name: "research"
    execution_mode: "parallel"
    nodes:
      - node_id: "market-research"
        template: "market-research-agent"
      - node_id: "my-custom-research"   # Add new node
        template: "my-custom-agent"
        enabled: true
```

To create a custom agent, add a template to `src/templates/my-custom-agent.md`.

## Usage Example

```python
from src.pipeline.orchestrator import TradingStrategyOrchestrator
from src.models import PipelineConfig, RawIdea, AssetClass, Timeframe

# Simple usage
orchestrator = TradingStrategyOrchestrator()
state = await orchestrator.run("RSI divergence strategy on BTC/USD 4H")

# With configuration
config = PipelineConfig(
    target_framework="vectorbt",
    depth=Depth.DEEP,
)
idea = RawIdea(
    idea_text="Momentum strategy with volume confirmation",
    asset_class=AssetClass.CRYPTO,
    timeframe=Timeframe.H4,
)
state = await orchestrator.run(idea)

# Access outputs
print(state.strategy_spec.name)
print(state.code_output.strategy_code.content)
```

## Output Structure

```
output/strategy_YYYYMMDD_HHMMSS/
├── pipeline_state.json      # Full pipeline state
├── strategy_spec.json       # Strategy specification
└── code/
    ├── strategy.py          # Main strategy class
    ├── indicators.py        # Technical indicators
    ├── signals.py           # Signal generation
    ├── risk.py              # Position sizing/risk
    ├── backtest.py          # Backtest harness
    └── README.md            # Usage documentation
```

## Active Technologies
- Python 3.13 (QuantConnect Lean compatible) (001-hvlf-lean-strategy)
- In-memory during backtest; QC ObjectStore for model persistence (001-hvlf-lean-strategy)

## Recent Changes
- 001-hvlf-lean-strategy: Added Python 3.13 (QuantConnect Lean compatible)
