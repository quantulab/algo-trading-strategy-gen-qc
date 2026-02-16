---
noteId: "30eabd600ad811f19e648d993c6d17ab"
tags: []

---

# Modular Pipeline Architecture

This document explains how to use and customize the modular, plug-and-play pipeline architecture for the Trading Strategy Generator.

## Table of Contents

- [Overview](#overview)
- [Quick Start](#quick-start)
- [TT2 Strategy Templates](#tt2-strategy-templates)
- [Pipeline Configuration](#pipeline-configuration)
- [Execution Modes](#execution-modes)
- [Aggregation Strategies](#aggregation-strategies)
- [Swapping and Adding Nodes](#swapping-and-adding-nodes)
- [Adding Custom Strategies](#adding-custom-strategies)
- [Advanced Configuration](#advanced-configuration)
- [Judge Evaluation System](#judge-evaluation-system)

---

## Overview

The pipeline uses a YAML-driven architecture that supports:

- **Up to 10 nodes per stage** - Run multiple agents in parallel or sequence
- **4 execution modes** - Sequential, parallel, conditional, ensemble
- **5 aggregation strategies** - Merge, synthesis, voting, weighted voting, select first
- **TT2 integration** - Tim Grittani's Trading Tickers 2 strategies as templates
- **Conditional nodes** - Enable/disable nodes based on runtime conditions

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        config/pipeline.yaml                      │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      ModularOrchestrator                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │   Stage 1   │  │   Stage 2   │  │   Stage N   │              │
│  │  ┌───────┐  │  │  ┌───────┐  │  │  ┌───────┐  │              │
│  │  │Node 1 │  │  │  │Node 1 │  │  │  │Node 1 │  │              │
│  │  │Node 2 │  │  │  │Node 2 │  │  │  │Node 2 │  │              │
│  │  │  ...  │  │  │  │  ...  │  │  │  │  ...  │  │              │
│  │  └───────┘  │  │  └───────┘  │  │  └───────┘  │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    src/knowledge/strategies/                     │
│                    (TT2 Strategy Templates)                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Basic Usage

```bash
# Run with default pipeline (v2)
uv run python main.py "Momentum strategy on crypto using RSI"

# List available TT2 strategy templates
uv run python main.py --list-strategies

# Use a specific TT2 template
uv run python main.py --strategy tt2-doji-day-one "MULN gapped up 50%, closed red"

# Use custom pipeline configuration
uv run python main.py --pipeline-config my-pipeline.yaml "strategy idea"

# Use original v1 orchestrator (backward compatible)
uv run python main.py --use-v1 "strategy idea"
```

### Interactive Mode

```bash
uv run python main.py --interactive
```

This prompts for:
1. Strategy idea
2. Asset class
3. Timeframe
4. TT2 strategy template (optional)

---

## TT2 Strategy Templates

### Available Strategies

**Short Strategies:**
| ID | Name | Description |
|----|------|-------------|
| `tt2-frontside-short` | Frontside Short | Day 2+ multi-day runners showing exhaustion |
| `tt2-doji-day-one` | Doji Day One | 40%+ gapper closing below open (84% gap down rate) |
| `tt2-bounce-short` | Bounce Short | Failed bounce into key resistance |
| `tt2-overextended-gap-down` | Overextended Gap Down | Gap down from extended stock |
| `tt2-daily-resistance-short` | Daily Resistance Short | Rejection at major daily resistance |

**Long Strategies:**
| ID | Name | Description |
|----|------|-------------|
| `tt2-reversal-long` | Reversal Long | 300%+ runner after first red day |
| `tt2-afternoon-breakout` | Afternoon Breakout | 60min consolidation breakout, <$100M cap |
| `tt2-multi-day-breakout` | Multi-Day Breakout | 3+ day base breakout |

**Fundamentals:**
| ID | Name | Description |
|----|------|-------------|
| `tt2-dilution-detection` | Dilution Detection | Identify dilution risk in small-caps |

### Using TT2 Templates

```bash
# Specify template directly
uv run python main.py --strategy tt2-doji-day-one "Stock XYZ showing doji pattern"

# The template guides all downstream agents with:
# - Entry/exit rules from the strategy
# - Risk management (12% max loss, never add to losers)
# - Historical statistics and probabilities
```

---

## Pipeline Configuration

The pipeline is configured via `config/pipeline.yaml`. Here's the structure:

### Basic Structure

```yaml
name: "my-pipeline"
version: "1.0"
description: "Custom trading strategy pipeline"

# Global defaults
default_model: "claude-sonnet-4-20250514"
default_max_tokens: 8192
default_timeout_seconds: 300

# Pipeline settings
parallelization: "aggressive"  # aggressive | conservative | sequential
fail_fast: false
total_timeout_seconds: 3600

# Knowledge base
knowledge_base: "src/knowledge/strategies"
enable_tt2_strategies: true

# Stages
stages:
  - stage_id: 1
    name: "my-stage"
    execution_mode: "parallel"
    nodes:
      - node_id: "node-1"
        template: "my-agent-template"
        enabled: true
```

### Stage Configuration

```yaml
stages:
  - stage_id: 3
    name: "research"
    description: "Multi-angle research"
    execution_mode: "parallel"      # How nodes execute
    required: true                   # Pipeline fails if stage fails
    retry_count: 1                   # Retries on failure

    # Skip entire stage based on condition
    skip_condition:
      field: "config.skip_research"
      operator: "=="
      value: true

    # How to combine node outputs
    aggregation:
      strategy: "merge"              # merge | synthesis | voting
      synthesizer: "research-synthesis-agent"  # For synthesis strategy

    nodes:
      - node_id: "market-research"
        template: "market-research-agent"
        enabled: true
        output_field: "market_research"  # Key in merged output
```

---

## Execution Modes

### Sequential

Nodes run one after another. Each node can access previous node's output.

```yaml
execution_mode: "sequential"
nodes:
  - node_id: "step-1"
    template: "first-agent"
  - node_id: "step-2"
    template: "second-agent"  # Can access step-1 output
```

### Parallel

All nodes run concurrently. Best for independent analysis.

```yaml
execution_mode: "parallel"
nodes:
  - node_id: "research-1"
    template: "market-research-agent"
  - node_id: "research-2"
    template: "academic-research-agent"
  - node_id: "research-3"
    template: "competitor-analysis-agent"
```

### Conditional

Nodes run only if their condition is met.

```yaml
execution_mode: "conditional"
nodes:
  - node_id: "equity-analysis"
    template: "equity-agent"
    condition:
      field: "state.parsed_idea.asset_class"
      operator: "=="
      value: "equities"

  - node_id: "crypto-analysis"
    template: "crypto-agent"
    condition:
      field: "state.parsed_idea.asset_class"
      operator: "=="
      value: "crypto"
```

### Ensemble

All nodes run, outputs aggregated by voting.

```yaml
execution_mode: "ensemble"
aggregation:
  strategy: "weighted_voting"
  voting_field: "recommendation"
  voting_threshold: 0.6
nodes:
  - node_id: "evaluator-1"
    template: "conservative-evaluator"
    weight: 1.0
  - node_id: "evaluator-2"
    template: "aggressive-evaluator"
    weight: 0.8
  - node_id: "evaluator-3"
    template: "neutral-evaluator"
    weight: 1.2
```

---

## Aggregation Strategies

### Merge (Default)

Combines outputs into a dictionary keyed by `output_field` or `node_id`.

```yaml
aggregation:
  strategy: "merge"

# Result: {"market_research": {...}, "archetype": {...}}
```

### Synthesis

Uses another agent to combine outputs intelligently.

```yaml
aggregation:
  strategy: "synthesis"
  synthesizer: "research-synthesis-agent"  # Template name
```

### Voting

Simple majority vote on a specific field.

```yaml
aggregation:
  strategy: "voting"
  voting_field: "overall_recommendation"
  voting_threshold: 0.5  # Minimum % to accept
```

### Weighted Voting

Votes weighted by node weight.

```yaml
aggregation:
  strategy: "weighted_voting"
  voting_field: "risk_rating"
  voting_threshold: 0.6

nodes:
  - node_id: "expert-1"
    weight: 2.0  # Counts double
  - node_id: "expert-2"
    weight: 1.0
```

### Select First

Returns output from first matching node in priority order.

```yaml
aggregation:
  strategy: "select_first"
  select_first_priority:
    - "preferred-node"
    - "fallback-node"
    - "last-resort-node"
```

---

## Swapping and Adding Nodes

### Replacing a Node

To use a different agent for a stage, change the template:

```yaml
# Before
nodes:
  - node_id: "evaluation"
    template: "evaluation-agent"

# After - using custom evaluator
nodes:
  - node_id: "evaluation"
    template: "my-custom-evaluator"  # Your template in src/templates/
```

### Adding Nodes to a Stage

Add more nodes to run in parallel or sequence:

```yaml
stages:
  - stage_id: 3
    name: "research"
    execution_mode: "parallel"
    nodes:
      # Existing nodes
      - node_id: "market-research"
        template: "market-research-agent"

      # Add new node
      - node_id: "sentiment-analysis"
        template: "sentiment-analysis-agent"
        enabled: true
        output_field: "sentiment"
```

### Conditional Nodes

Enable nodes only under certain conditions:

```yaml
nodes:
  # Always runs
  - node_id: "base-analysis"
    template: "base-agent"

  # Only for equities
  - node_id: "dilution-check"
    template: "dilution-analysis-agent"
    condition:
      field: "state.parsed_idea.asset_class"
      operator: "=="
      value: "equities"

  # Only if config flag is set
  - node_id: "ml-enhancement"
    template: "ml-agent"
    condition:
      field: "config.include_ml"
      operator: "=="
      value: true
```

### Disabling Nodes

```yaml
nodes:
  - node_id: "expensive-analysis"
    template: "deep-analysis-agent"
    enabled: false  # Temporarily disabled
```

### Node with Fallback

```yaml
nodes:
  - node_id: "primary-research"
    template: "primary-agent"
    fallback_node: "backup-research"

  - node_id: "backup-research"
    template: "backup-agent"
    enabled: false  # Only runs as fallback
```

---

## Adding Custom Strategies

### Creating a Strategy YAML

Add your strategy to `src/knowledge/strategies/tt2/` or create a new directory:

```yaml
# src/knowledge/strategies/custom/my-strategy.yaml

strategy_id: "custom-my-strategy"
name: "My Custom Strategy"
source: "Custom"
category: "long"  # or "short"
description: "Description of the strategy"

keywords:
  - "keyword1"
  - "keyword2"

prerequisites:
  - gain_pct_min: 20
    description: "Must be up at least 20%"
  - volume_above_average: true
    description: "Volume must be above average"

entry_rules:
  - trigger: "Buy on breakout above resistance"
    confirmation: "Volume spike"
    timing: "First 2 hours"

exit_rules:
  - type: "stop_loss"
    condition: "Below support"
    max_loss_pct: 5

  - type: "profit_target"
    condition: "2:1 risk/reward"

risk_management:
  golden_rule: "Never add to losing position"
  max_loss_pct: 10
  position_sizing: "Fixed percentage"

statistics:
  win_rate_estimate: "55%"
  risk_reward: "2:1"
```

### Creating an Agent Template

Add your agent template to `src/templates/`:

```markdown
# src/templates/my-custom-agent.md

---
noteId: "my-custom-001"
tags: [custom, analysis]
---

# My Custom Agent — v1.0

Description of what this agent does.

---

## Role & Identity

You are a **Custom Analyst** that...

## Analysis Framework

### Step 1 — ...

## Output Schema

```yaml
output:
  field1: "value"
  field2: 0.0-1.0
```

## Tone & Constraints

### DO This
✅ ...

### DON'T Do This
❌ ...
```

### Registering Custom Strategies

Update the knowledge base loader or add your strategy directory:

```python
# In your code
from src.knowledge import StrategyKnowledgeBase

kb = StrategyKnowledgeBase(base_path="src/knowledge/strategies")
kb.load()

# Your strategy is now available
strategy = kb.get_strategy("custom-my-strategy")
```

---

## Advanced Configuration

### Custom Pipeline File

Create your own pipeline configuration:

```yaml
# my-pipeline.yaml

name: "minimal-pipeline"
version: "1.0"

stages:
  - stage_id: 1
    name: "ideation"
    execution_mode: "sequential"
    nodes:
      - node_id: "ideation"
        template: "strategy-ideation-agent"

  - stage_id: 2
    name: "code-generation"
    execution_mode: "sequential"
    nodes:
      - node_id: "codegen"
        template: "code-generation-agent"
```

Run with:
```bash
uv run python main.py --pipeline-config my-pipeline.yaml "strategy idea"
```

### Condition Operators

Available operators for conditions:

| Operator | Description | Example |
|----------|-------------|---------|
| `==` | Equal | `value: "equities"` |
| `!=` | Not equal | `value: "crypto"` |
| `>` | Greater than | `value: 0.5` |
| `>=` | Greater or equal | `value: 100` |
| `<` | Less than | `value: 0.3` |
| `<=` | Less or equal | `value: 50` |
| `in` | In list | `value: ["a", "b"]` |
| `not_in` | Not in list | `value: ["x", "y"]` |
| `exists` | Field exists | (no value needed) |
| `not_exists` | Field doesn't exist | (no value needed) |
| `contains` | String contains | `value: "momentum"` |
| `matches` | Regex match | `value: "^tt2-.*"` |

### Context Fields

Available fields for conditions:

```yaml
# Configuration
config.depth
config.target_framework
config.include_ml
config.enable_tt2_strategies

# Pipeline State (after each stage)
state.parsed_idea.asset_class
state.parsed_idea.strategy_family
state.parsed_idea.primary_timeframe
state.market_context.current_regime
state.research_synthesis.feasibility.overall_feasibility
```

### Model Overrides

Override model per node:

```yaml
nodes:
  - node_id: "complex-analysis"
    template: "deep-analysis-agent"
    model: "claude-opus-4-20250514"  # Use Opus for this node
    max_tokens: 16384
    timeout_seconds: 600
```

---

## Judge Evaluation System

The pipeline includes a judge/evaluator system that examines, scores, and provides feedback on AI model outputs with automatic retry logic. **The judge is enabled by default.**

### Overview

The judge system:
- **Evaluates outputs** on completeness, accuracy, coherence, and actionability
- **Scores outputs** from 0-100
- **Retries automatically** if score is below threshold (up to 3 times)
- **Provides feedback** to improve subsequent attempts

### Default Behavior

The judge is **enabled by default** with these settings:
- **Threshold**: 75/100 (outputs must score at least 75 to pass)
- **Max Retries**: 3 attempts before accepting best result
- **Evaluation**: All 4 dimensions (completeness, accuracy, coherence, actionability)

### Configuring the Judge

#### Via CLI:

```bash
# Run with default judge (enabled, threshold=75, retries=3)
uv run python main.py "strategy idea"

# Disable judge if needed
uv run python main.py "strategy idea" --disable-judge

# Custom threshold and retries
uv run python main.py "strategy idea" --judge-threshold 80 --judge-retries 5
```

#### Via Pipeline YAML:

```yaml
# Global judge defaults
judge_defaults:
  enabled: false
  threshold: 75
  max_retries: 3

stages:
  - stage_id: 6
    name: "strategy-specification"
    nodes:
      - node_id: "strategy-spec"
        template: "strategy-specification-agent"
    # Enable judge for this specific stage
    judge:
      enabled: true
      threshold: 75
      max_retries: 3
      expected_schema:
        required_fields:
          - name
          - entry_rules
          - exit_rules
          - position_sizing
```

### How It Works

1. **Execute Stage** - Run all nodes in the stage normally
2. **Judge Evaluation** - Judge agent scores the output (0-100)
3. **Pass/Fail Decision** - If score >= threshold, pass; otherwise retry
4. **Retry with Feedback** - On failure, re-run with judge feedback included
5. **Best Result** - After max retries, return the best scoring output

### Judge Scoring

The judge evaluates four dimensions (each 0-25 points):

| Dimension | Description |
|-----------|-------------|
| Completeness | Are all required fields present? |
| Accuracy | Is information factually correct? |
| Coherence | Is output logically structured? |
| Actionability | Can output be directly used? |

### Score Ranges

| Score | Status | Action |
|-------|--------|--------|
| 90-100 | Excellent | Pass |
| 75-89 | Good | Pass (default threshold) |
| 60-74 | Acceptable | Retry |
| 40-59 | Poor | Retry |
| 0-39 | Fail | Retry |

### Custom Judge Template

Create a custom judge by modifying `src/templates/judge-evaluator-agent.md`.

### Example Output

```
Stage 6: strategy-specification
  [Judge] Attempt 1: Score 68/100 - RETRY
    Issues: 2 total (1 major/critical)
  [Judge] Attempt 2: Score 82/100 - PASS
  Judge: Score 82/100 (PASS) [2 attempts]
```

---

## Troubleshooting

### Common Issues

**Node not running:**
- Check `enabled: true`
- Verify condition is met
- Check template file exists in `src/templates/`

**Aggregation not working:**
- Ensure `output_field` is set for merge strategy
- Verify `voting_field` exists in node outputs for voting

**Pipeline fails:**
- Check `required: true` stages
- Review `fail_fast` setting
- Check agent template for valid JSON output

### Debug Mode

```bash
# Verbose output
uv run python main.py "idea" 2>&1 | tee debug.log
```

### Validation

```python
# Validate pipeline config
from src.models.pipeline_config import PipelineDefinition
import yaml

with open("config/pipeline.yaml") as f:
    data = yaml.safe_load(f)

pipeline = PipelineDefinition(**data)  # Raises on invalid config
print(f"Valid: {len(pipeline.stages)} stages")
```
