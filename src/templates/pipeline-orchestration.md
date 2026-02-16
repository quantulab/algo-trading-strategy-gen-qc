---
noteId: "330767600ace11f19e648d993c6d17ab"
tags: []

---

# Strategy Generator Pipeline Orchestration

This document defines the complete multi-agent pipeline architecture, data flow, and output management.

---

## Pipeline Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        STRATEGY GENERATOR PIPELINE                          │
│                                                                             │
│  Input: Raw Idea → Output: Comprehensive Strategy Package                   │
│  Stages: 10 | Agents: 14 | Parallelization: Stage 3                        │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Stage Execution Flow

```
┌──────────────┐
│  RAW IDEA    │
│  (User Input)│
└──────┬───────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 1: Input Normalization & Intent Detection                              │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Idea Normalization Agent             │                              │
│ │ Input:  RawIdea                             │                              │
│ │ Output: NormalizedBrief                     │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 2: Context & Constraints Enrichment                                    │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Context Enrichment Agent             │                              │
│ │ Input:  NormalizedBrief                     │                              │
│ │ Output: RequirementsContext                 │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 3: Research & Insight Generation (PARALLEL)                            │
│                                                                              │
│ ┌─────────────────────┐  ┌─────────────────────┐                             │
│ │ Domain Research     │  │ Audience & Persona  │                             │
│ │ Agent               │  │ Agent               │                             │
│ │ In:  Requirements   │  │ In:  Requirements   │                             │
│ │      NormalizedBrief│  │      NormalizedBrief│                             │
│ │ Out: DomainIntel    │  │ Out: AudienceIntel  │                             │
│ └─────────────────────┘  └─────────────────────┘                             │
│                                                                              │
│ ┌─────────────────────┐  ┌─────────────────────┐                             │
│ │ Competitor Analogue │  │ Constraints Reality │                             │
│ │ Agent               │  │ Check Agent         │                             │
│ │ In:  Requirements   │  │ In:  Requirements   │                             │
│ │      NormalizedBrief│  │      NormalizedBrief│                             │
│ │ Out: CompetitiveInt │  │ Out: FeasibilityAss │                             │
│ └─────────────────────┘  └─────────────────────┘                             │
│                                                                              │
│                    ┌─────────────────────┐                                   │
│                    │ MERGE INTO          │                                   │
│                    │ ResearchSynthesis   │                                   │
│                    └─────────────────────┘                                   │
└──────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 4: Strategic Options Generation                                        │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Strategic Options Generator Agent    │                              │
│ │ Input:  RequirementsContext                 │                              │
│ │         ResearchSynthesis                   │                              │
│ │ Output: StrategicOptions (3-5 options)      │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 5: Evaluation & Trade-off Analysis                                     │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Evaluation & Trade-off Agent         │                              │
│ │ Input:  StrategicOptions                    │                              │
│ │         RequirementsContext                 │                              │
│ │ Output: EvaluationResults + Recommendation  │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 6: Strategy Synthesis                                                  │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Strategy Synthesis Agent             │                              │
│ │ Input:  EvaluationResults                   │                              │
│ │         StrategicOptions                    │                              │
│ │         ResearchSynthesis                   │                              │
│ │         RequirementsContext                 │                              │
│ │ Output: StrategyDocument                    │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 7: Plan Breakdown / Execution Roadmap                                  │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Execution Roadmap Agent              │                              │
│ │ Input:  StrategyDocument                    │                              │
│ │         FeasibilityAssessment               │                              │
│ │ Output: ExecutionRoadmap (phases, KPIs)     │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 8: Risk & Failure Mode Assessment                                      │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Risk & Failure Mode Agent            │                              │
│ │ Input:  StrategyDocument                    │                              │
│ │         ExecutionRoadmap                    │                              │
│ │ Output: RiskAssessment                      │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 9: Validation & Coherence Check                                        │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Validation & Coherence Agent         │                              │
│ │ Input:  ALL previous artifacts              │                              │
│ │         - NormalizedBrief                   │                              │
│ │         - RequirementsContext               │                              │
│ │         - ResearchSynthesis                 │                              │
│ │         - StrategicOptions                  │                              │
│ │         - EvaluationResults                 │                              │
│ │         - StrategyDocument                  │                              │
│ │         - ExecutionRoadmap                  │                              │
│ │         - RiskAssessment                    │                              │
│ │ Output: ValidationReport                    │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 10: Packaging & Export                                                 │
│ ┌─────────────────────────────────────────────┐                              │
│ │ Agent: Packaging & Export Agent             │                              │
│ │ Input:  StrategyDocument                    │                              │
│ │         ExecutionRoadmap                    │                              │
│ │         RiskAssessment                      │                              │
│ │         ValidationReport                    │                              │
│ │ Output: PackagedOutputs                     │                              │
│ │         - markdown_document                 │                              │
│ │         - json_spec                         │                              │
│ │         - executive_summary                 │                              │
│ │         - slide_outline                     │                              │
│ └─────────────────────────────────────────────┘                              │
└──────────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────┐
│ OUTPUT DIR   │
│ Final Report │
└──────────────┘
```

---

## Data Flow Connections

### Agent Input/Output Contract Matrix

| Stage | Agent                    | Inputs                                      | Output Schema          |
|-------|--------------------------|---------------------------------------------|------------------------|
| 1     | Idea Normalization       | `RawIdea`                                   | `NormalizedBrief`      |
| 2     | Context Enrichment       | `NormalizedBrief`                           | `RequirementsContext`  |
| 3a    | Domain Research          | `RequirementsContext`, `NormalizedBrief`    | `DomainIntelligence`   |
| 3b    | Audience Persona         | `RequirementsContext`, `NormalizedBrief`    | `AudienceIntelligence` |
| 3c    | Competitor Analogue      | `RequirementsContext`, `NormalizedBrief`    | `CompetitiveIntel`     |
| 3d    | Constraints Reality      | `RequirementsContext`, `NormalizedBrief`    | `FeasibilityAssessment`|
| 3*    | Research Merge           | All Stage 3 outputs                         | `ResearchSynthesis`    |
| 4     | Strategic Options        | `RequirementsContext`, `ResearchSynthesis`  | `StrategicOptions`     |
| 5     | Evaluation Tradeoff      | `StrategicOptions`, `RequirementsContext`   | `EvaluationResults`    |
| 6     | Strategy Synthesis       | `EvaluationResults`, `StrategicOptions`, `ResearchSynthesis`, `RequirementsContext` | `StrategyDocument` |
| 7     | Execution Roadmap        | `StrategyDocument`, `FeasibilityAssessment` | `ExecutionRoadmap`     |
| 8     | Risk Failure             | `StrategyDocument`, `ExecutionRoadmap`      | `RiskAssessment`       |
| 9     | Validation Coherence     | All artifacts (stages 1-8)                  | `ValidationReport`     |
| 10    | Packaging Export         | `StrategyDocument`, `ExecutionRoadmap`, `RiskAssessment`, `ValidationReport` | `PackagedOutputs` |

---

## Output Directory Structure

```
output/
└── strategy_{TIMESTAMP}/
    │
    ├── pipeline_state.json          # Complete pipeline state (all artifacts)
    │
    ├── stages/                      # Individual stage inputs/outputs
    │   ├── stage_01_normalization/
    │   │   ├── input.json           # RawIdea
    │   │   └── output.json          # NormalizedBrief
    │   │
    │   ├── stage_02_context/
    │   │   ├── input.json           # NormalizedBrief
    │   │   └── output.json          # RequirementsContext
    │   │
    │   ├── stage_03_research/
    │   │   ├── domain/
    │   │   │   ├── input.json
    │   │   │   └── output.json      # DomainIntelligence
    │   │   ├── audience/
    │   │   │   ├── input.json
    │   │   │   └── output.json      # AudienceIntelligence
    │   │   ├── competitor/
    │   │   │   ├── input.json
    │   │   │   └── output.json      # CompetitiveIntelligence
    │   │   ├── constraints/
    │   │   │   ├── input.json
    │   │   │   └── output.json      # FeasibilityAssessment
    │   │   └── synthesis.json       # ResearchSynthesis (merged)
    │   │
    │   ├── stage_04_options/
    │   │   ├── input.json
    │   │   └── output.json          # StrategicOptions
    │   │
    │   ├── stage_05_evaluation/
    │   │   ├── input.json
    │   │   └── output.json          # EvaluationResults
    │   │
    │   ├── stage_06_synthesis/
    │   │   ├── input.json
    │   │   └── output.json          # StrategyDocument
    │   │
    │   ├── stage_07_roadmap/
    │   │   ├── input.json
    │   │   └── output.json          # ExecutionRoadmap
    │   │
    │   ├── stage_08_risk/
    │   │   ├── input.json
    │   │   └── output.json          # RiskAssessment
    │   │
    │   ├── stage_09_validation/
    │   │   ├── input.json
    │   │   └── output.json          # ValidationReport
    │   │
    │   └── stage_10_packaging/
    │       ├── input.json
    │       └── output.json          # PackagedOutputs
    │
    ├── deliverables/                # Final packaged outputs
    │   ├── strategy_document.md     # Full strategy markdown
    │   ├── strategy_spec.json       # Machine-readable spec
    │   ├── executive_summary.md     # 1-page summary
    │   └── slide_outline.json       # Presentation structure
    │
    ├── traces/                      # Debugging & observability
    │   ├── agent_traces.json        # All agent execution traces
    │   └── timeline.json            # Stage timing breakdown
    │
    └── report.md                    # Final pipeline report
```

---

## Pipeline State Schema

```python
class PipelineState:
    # Identity
    run_id: str                      # Unique pipeline run ID
    started_at: str                  # ISO timestamp
    completed_at: str | None         # ISO timestamp
    status: str                      # running | completed | failed

    # Configuration
    config: PipelineConfig

    # Input
    raw_idea: RawIdea

    # Stage Outputs (populated progressively)
    normalized_brief: NormalizedBrief | None
    requirements_context: RequirementsContext | None
    research_synthesis: ResearchSynthesis | None
    strategic_options: StrategicOptions | None
    evaluation_results: EvaluationResults | None
    strategy_document: StrategyDocument | None
    execution_roadmap: ExecutionRoadmap | None
    risk_assessment: RiskAssessment | None
    validation_report: ValidationReport | None
    packaged_outputs: PackagedOutputs | None

    # Observability
    agent_traces: list[AgentTrace]   # Execution traces
    errors: list[str]                # Error messages
    warnings: list[str]              # Warning messages
```

---

## Agent Trace Schema

Each agent execution produces a trace for debugging and observability:

```python
class AgentTrace:
    agent_name: str          # e.g., "idea-normalization"
    stage: int               # 1-10
    started_at: str          # ISO timestamp
    completed_at: str | None # ISO timestamp
    duration_seconds: float  # Execution time
    status: str              # pending | running | completed | failed
    error: str | None        # Error message if failed
    input_summary: str       # Truncated input for debugging
    output_summary: str      # Truncated output for debugging
```

---

## Step-by-Step Execution Logic

### Stage Execution Template

```python
async def _run_stage_N(self) -> None:
    """Stage N: {Stage Name}."""

    # 1. Save stage input
    stage_input = {
        "key1": self.state.previous_artifact_1,
        "key2": self.state.previous_artifact_2,
    }
    self._save_stage_input(stage=N, input_data=stage_input)

    # 2. Execute agent
    result = await self.agent_name.run(**stage_input)

    # 3. Record trace
    if result.trace:
        self.state.agent_traces.append(result.trace)

    # 4. Handle failure
    if not result.success:
        raise RuntimeError(f"Stage N failed: {result.error}")

    # 5. Save stage output
    self._save_stage_output(stage=N, output_data=result.output)

    # 6. Update pipeline state
    self.state.stage_artifact = result.output
```

### Parallel Execution (Stage 3)

```python
async def _run_stage_3(self) -> None:
    """Stage 3: Research (parallel execution)."""

    # Define all research tasks
    tasks = [
        self.domain_research.run(
            requirements_context=self.state.requirements_context,
            normalized_brief=self.state.normalized_brief,
        ),
        self.audience_persona.run(
            requirements_context=self.state.requirements_context,
            normalized_brief=self.state.normalized_brief,
        ),
        self.competitor_analogue.run(
            requirements_context=self.state.requirements_context,
            normalized_brief=self.state.normalized_brief,
        ),
        self.constraints_reality.run(
            requirements_context=self.state.requirements_context,
            normalized_brief=self.state.normalized_brief,
        ),
    ]

    # Execute in parallel
    results = await asyncio.gather(*tasks)

    # Collect traces and merge outputs
    for result in results:
        if result.trace:
            self.state.agent_traces.append(result.trace)

    # Synthesize research
    self.state.research_synthesis = ResearchSynthesis(
        domain=results[0].output if results[0].success else None,
        audience=results[1].output if results[1].success else None,
        competitive=results[2].output if results[2].success else None,
        feasibility=results[3].output if results[3].success else None,
    )
```

---

## Output Saving Functions

### Save Stage Input/Output

```python
def _save_stage_input(self, stage: int, input_data: dict) -> None:
    """Save stage input to output directory."""
    stage_dir = self.output_dir / "stages" / f"stage_{stage:02d}_{STAGE_NAMES[stage]}"
    stage_dir.mkdir(parents=True, exist_ok=True)

    input_path = stage_dir / "input.json"
    with open(input_path, "w") as f:
        json.dump(input_data, f, indent=2, default=str)

def _save_stage_output(self, stage: int, output_data: BaseModel) -> None:
    """Save stage output to output directory."""
    stage_dir = self.output_dir / "stages" / f"stage_{stage:02d}_{STAGE_NAMES[stage]}"
    stage_dir.mkdir(parents=True, exist_ok=True)

    output_path = stage_dir / "output.json"
    with open(output_path, "w") as f:
        json.dump(output_data.model_dump(), f, indent=2, default=str)
```

### Save Final Report

```python
def _generate_final_report(self) -> str:
    """Generate final pipeline execution report."""

    report = f"""# Strategy Generation Report

## Run Information
- **Run ID:** {self.state.run_id}
- **Started:** {self.state.started_at}
- **Completed:** {self.state.completed_at}
- **Status:** {self.state.status}
- **Duration:** {self._calculate_duration()}

## Input
**Raw Idea:** {self.state.raw_idea.idea_text}

## Pipeline Execution

| Stage | Agent | Status | Duration |
|-------|-------|--------|----------|
"""

    for trace in self.state.agent_traces:
        report += f"| {trace.stage} | {trace.agent_name} | {trace.status} | {trace.duration_seconds:.2f}s |\n"

    report += f"""

## Strategy Summary

### Title
{self.state.strategy_document.title if self.state.strategy_document else "N/A"}

### Executive Summary
{self.state.strategy_document.executive_summary if self.state.strategy_document else "N/A"}

### Key Metrics
"""

    if self.state.strategy_document and self.state.strategy_document.success_metrics:
        for metric in self.state.strategy_document.success_metrics:
            report += f"- **{metric.name}:** {metric.target}\n"

    report += f"""

## Risk Overview
- **Overall Risk Level:** {self.state.risk_assessment.overall_risk_level if self.state.risk_assessment else "N/A"}
- **Top Risks:** {len(self.state.risk_assessment.top_risks) if self.state.risk_assessment else 0}

## Validation
- **Status:** {self.state.validation_report.overall_status if self.state.validation_report else "N/A"}
- **Consistency Score:** {self.state.validation_report.consistency_score if self.state.validation_report else "N/A"}
- **Critical Issues:** {self.state.validation_report.critical_issues if self.state.validation_report else 0}

## Deliverables
"""

    if self.state.packaged_outputs:
        for fmt in self.state.packaged_outputs.formats_produced:
            report += f"- {fmt}\n"

    if self.state.errors:
        report += "\n## Errors\n"
        for error in self.state.errors:
            report += f"- {error}\n"

    if self.state.warnings:
        report += "\n## Warnings\n"
        for warning in self.state.warnings:
            report += f"- {warning}\n"

    return report
```

---

## Configuration Options

```python
class PipelineConfig:
    # Depth control
    depth: Depth = "standard"        # quick | standard | deep

    # Parallelization
    parallelization: str = "aggressive"  # aggressive | conservative | sequential

    # Output formats
    output_formats: list[str] = ["markdown", "json"]

    # Model selection
    model: str = "claude-sonnet-4-20250514"
    orchestrator_model: str = "claude-sonnet-4-20250514"

    # Timeouts
    agent_timeout_seconds: int = 300
    total_timeout_seconds: int = 1800

    # Validation
    require_validation_pass: bool = True
    max_validation_retries: int = 2
```

---

## Usage Example

```python
from pathlib import Path
from src.pipeline import run_pipeline
from src.models.schemas import PipelineConfig

# Configure pipeline
config = PipelineConfig(
    depth="deep",
    output_formats=["markdown", "json", "slides"],
    parallelization="aggressive",
)

# Run pipeline
result = await run_pipeline(
    idea="Build a SaaS product for freelance designers to manage client projects",
    config=config,
    output_dir=Path("./output"),
)

# Access results
print(f"Strategy: {result.strategy_document.title}")
print(f"Status: {result.status}")
print(f"Output: ./output/strategy_{timestamp}/")
```

---

## Error Handling

### Stage Failure Recovery

```python
async def _run_with_retry(self, stage_fn, max_retries: int = 2) -> None:
    """Run stage with retry logic."""
    for attempt in range(max_retries + 1):
        try:
            await stage_fn()
            return
        except Exception as e:
            if attempt < max_retries:
                self.state.warnings.append(
                    f"Stage retry {attempt + 1}/{max_retries}: {e}"
                )
            else:
                raise
```

### Graceful Degradation

- Stage 3 agents can fail independently without stopping pipeline
- Validation failures generate warnings but allow completion
- Missing optional outputs don't block packaging

---

## Observability

### Logging

Each stage logs:
1. Stage start with input summary
2. Agent execution progress
3. Stage completion with output summary
4. Duration and resource usage

### Metrics

- Total pipeline duration
- Per-stage durations
- Token usage per agent
- Success/failure rates

### Traces

Full execution trace saved to `traces/agent_traces.json` with:
- Input/output summaries
- Timing information
- Error details
- Model responses

---

## Extension Points

### Adding a New Agent

1. Create schema in `src/models/schemas.py`
2. Create agent in `src/agents/{agent_name}.py`
3. Create template in `src/templates/{agent-name}-agent.md`
4. Register in orchestrator `_init_agents()`
5. Add stage method `_run_stage_N()`
6. Update data flow connections

### Custom Output Formats

Extend `PackagingExportAgent` to support:
- Custom templates
- Different export formats (PDF, DOCX)
- Integration with external tools
