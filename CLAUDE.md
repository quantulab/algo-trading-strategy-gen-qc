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
│   └── schemas.py          # Trading-specific Pydantic models
├── agents/
│   └── base.py             # Base agent class
├── pipeline/
│   ├── orchestrator.py     # Main TradingStrategyOrchestrator
│   └── runner.py           # Pipeline utilities
├── templates/
│   ├── strategy-ideation-agent.md
│   ├── market-context-agent.md
│   ├── code-generation-agent.md
│   └── ... (other agent templates)
└── utils/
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
