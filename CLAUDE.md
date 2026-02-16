---
noteId: "ee5cf9400acd11f19e648d993c6d17ab"
tags: []

---

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Strategy Generator is a multi-agent pipeline that transforms a raw idea or sentence into a comprehensive, execution-ready strategy. The system uses a coordinator/dispatcher pattern where a central orchestrator routes work to specialized agents.

## Commands

```bash
# Install dependencies
uv sync

# Run the pipeline with an idea
uv run python main.py "Build a SaaS product for freelance designers"

# Run in interactive mode
uv run python main.py --interactive

# Run from file
uv run python main.py --file idea.txt

# With options
uv run python main.py "Your idea" --type product --depth deep --output ./my-output
```

## Architecture

### Directory Structure

```
src/
├── __init__.py
├── models/
│   ├── __init__.py
│   └── schemas.py          # Pydantic models for all agent I/O
├── agents/
│   ├── __init__.py
│   ├── base.py             # BaseAgent class
│   ├── idea_normalization.py
│   ├── context_enrichment.py
│   ├── domain_research.py
│   ├── audience_persona.py
│   ├── competitor_analogue.py
│   ├── constraints_reality.py
│   ├── strategic_options.py
│   ├── evaluation_tradeoff.py
│   ├── strategy_synthesis.py
│   ├── execution_roadmap.py
│   ├── risk_failure.py
│   ├── validation_coherence.py
│   └── packaging_export.py
├── pipeline/
│   ├── __init__.py
│   ├── orchestrator.py     # Main StrategyOrchestrator class
│   └── runner.py           # Pipeline runner utilities
├── templates/
│   └── *.md                # Agent prompt templates (14 files)
└── utils/
    └── __init__.py
```

### Pipeline Stages

The system processes input through 10 sequential stages:

1. **Input Normalization & Intent Detection** - Transform messy input into structured problem statement
2. **Context & Constraints Enrichment** - Clarify missing context, infer defaults
3. **Research & Insight Generation** - Parallel agents for domain research, personas, competitors, feasibility
4. **Strategic Options Generation** - Produce 3-5 distinct strategy theses
5. **Evaluation & Trade-off Analysis** - Score and compare candidates
6. **Strategy Synthesis** - Create coherent strategy narrative
7. **Plan Breakdown** - Generate roadmap, milestones, KPIs
8. **Risk & Failure Mode Assessment** - Identify risks, propose mitigations
9. **Validation & Coherence Check** - Check consistency, flag issues
10. **Packaging & Export** - Output as JSON, PRD, markdown, or slides

### Agent Inventory

| Stage | Agent | File | Purpose |
|-------|-------|------|---------|
| 0 | Strategy Orchestrator | `pipeline/orchestrator.py` | Central coordinator |
| 1 | Idea Normalization | `agents/idea_normalization.py` | Parse and normalize raw input |
| 2 | Context Enrichment | `agents/context_enrichment.py` | Fill gaps, infer defaults |
| 3 | Domain Research | `agents/domain_research.py` | Market landscape, trends |
| 3 | Audience & Persona | `agents/audience_persona.py` | Personas, JTBD, triggers |
| 3 | Competitor & Analogue | `agents/competitor_analogue.py` | Competitive analysis |
| 3 | Constraints Reality | `agents/constraints_reality.py` | Feasibility assessment |
| 4 | Strategic Options | `agents/strategic_options.py` | Generate strategy options |
| 5 | Evaluation & Trade-off | `agents/evaluation_tradeoff.py` | Score and rank options |
| 6 | Strategy Synthesis | `agents/strategy_synthesis.py` | Create strategy document |
| 7 | Execution Roadmap | `agents/execution_roadmap.py` | Phases, milestones, KPIs |
| 8 | Risk & Failure Mode | `agents/risk_failure.py` | Risk assessment |
| 9 | Validation & Coherence | `agents/validation_coherence.py` | QA layer |
| 10 | Packaging & Export | `agents/packaging_export.py` | Multi-format output |

### Design Principles

- Use strict JSON schemas (Pydantic models) for all agent handoffs
- Research agents (Stage 3) run in parallel, then merge results
- Each agent has explicit I/O contracts for composability and debugging
- Agent templates in `src/templates/` define prompts and structure
- Pipeline state is tracked throughout for observability

## Key Files

- `main.py` - CLI entry point
- `src/pipeline/orchestrator.py` - Main orchestration logic
- `src/models/schemas.py` - All Pydantic schemas
- `src/agents/base.py` - Base agent class with common functionality
- `src/templates/*.md` - Agent prompt templates

## Usage Example

```python
from src.pipeline import run_pipeline
from src.models import PipelineConfig, Depth

# Simple usage
state = await run_pipeline("Build a SaaS for freelance designers")

# With configuration
config = PipelineConfig(
    depth=Depth.DEEP,
    parallelization="aggressive",
    model="claude-sonnet-4-20250514",
)
state = await run_pipeline(idea, config=config, output_dir="./output")

# Access outputs
print(state.strategy_document.executive_summary)
print(state.packaged_outputs.markdown_document)
```
