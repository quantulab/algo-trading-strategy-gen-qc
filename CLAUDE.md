---
noteId: "0a8b48800ab311f19e648d993c6d17ab"
tags: []

---

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Strategy Generator is a multi-agent pipeline that transforms a raw idea or sentence into a comprehensive, execution-ready strategy. The system uses a coordinator/dispatcher pattern where a central orchestrator routes work to specialized agents.

## Commands

```bash
# Run the application
uv run python main.py

# Install dependencies (when added)
uv sync
```

## Architecture

### Pipeline Stages

The system processes input through 9 sequential stages:

1. **Input Normalization & Intent Detection** - Transform messy input into structured problem statement
2. **Context & Constraints Enrichment** - Clarify missing context, infer defaults
3. **Research & Insight Generation** - Parallel agents for domain research, personas, competitors, feasibility
4. **Strategic Options Generation** - Produce 3-5 distinct strategy theses
5. **Evaluation & Trade-off Analysis** - Score and compare candidates
6. **Strategy Synthesis** - Create coherent strategy narrative
7. **Plan Breakdown** - Generate roadmap, milestones, KPIs
8. **Validation & Risk Review** - Check consistency, identify risks
9. **Packaging & Export** - Output as JSON, PRD, markdown, or slides

### Agent Inventory

- **Strategy Orchestrator Agent** - Central coordinator that owns end-to-end workflow
- **Idea Normalization Agent** - Extracts entities, detects intent
- **Context & Constraint Enrichment Agent** - Generates requirements context
- **Domain Research Agent** - Market landscape, trends, benchmarks
- **Audience & Persona Agent** - Personas, JTBD, engagement triggers
- **Competitor & Analogue Agent** - Competitive analysis
- **Constraints Reality Check Agent** - Feasibility assessment
- **Strategic Options Generator Agent** - Creates candidate strategies
- **Evaluation & Trade-off Agent** - Scores and ranks options
- **Strategy Synthesis Agent** - Produces structured strategy document
- **Execution Plan / Roadmap Agent** - Phases, activities, dependencies, KPIs
- **Risk & Failure Mode Agent** - Identifies risks, proposes mitigations
- **Validation & Coherence Checker Agent** - QA layer for consistency
- **Packaging & Export Agent** - Multi-format output generation

### Design Principles

- Use strict JSON schemas (Pydantic models) for all agent handoffs
- Research agents (stages 3) run in parallel, then merge results
- Each agent has explicit I/O contracts for composability and debugging
