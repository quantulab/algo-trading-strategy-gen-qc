"""Modular Trading Strategy Pipeline Orchestrator (v2).

YAML-driven orchestrator that supports:
- Configurable pipeline stages via config/pipeline.yaml
- Multiple nodes per stage with different execution modes
- Knowledge base integration for TT2 strategies
- Backward compatibility with original TradingStrategyOrchestrator
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from anthropic import Anthropic
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.models.pipeline_config import (
    ExecutionMode,
    NodeConfig,
    PipelineDefinition,
    StageConfig,
    StageResult,
)
from src.models.schemas import (
    AgentTrace,
    ArchetypeAnalysis,
    CodeOutput,
    EvaluationResults,
    FeasibilityAssessment,
    ImplementationPlan,
    MarketContext,
    MarketResearch,
    ParsedStrategyIdea,
    PipelineConfig,
    PipelineState,
    RawIdea,
    ResearchSynthesis,
    RiskAssessment,
    SimilarStrategiesAnalysis,
    StrategySpecification,
    StrategyVariants,
    ValidationReport,
)
from src.pipeline.stage_executor import StageExecutor


console = Console()


# Stage ID to state attribute mapping
STAGE_OUTPUT_MAPPING = {
    1: "parsed_idea",
    2: "market_context",
    3: "research_synthesis",
    4: "strategy_variants",
    5: "evaluation_results",
    6: "strategy_spec",
    7: "implementation_plan",
    8: "risk_assessment",
    9: "validation_report",
    10: "code_output",
}

# Stage ID to output model mapping
STAGE_MODEL_MAPPING = {
    1: ParsedStrategyIdea,
    2: MarketContext,
    3: ResearchSynthesis,
    4: StrategyVariants,
    5: EvaluationResults,
    6: StrategySpecification,
    7: ImplementationPlan,
    8: RiskAssessment,
    9: ValidationReport,
    10: CodeOutput,
}


class ModularOrchestrator:
    """YAML-driven modular pipeline orchestrator.

    Loads pipeline configuration from YAML and executes stages using
    the StageExecutor for multi-node support.
    """

    def __init__(
        self,
        client: Anthropic | None = None,
        config: PipelineConfig | None = None,
        pipeline_config_path: Path | None = None,
        knowledge_base: Any | None = None,
        enable_judge: bool = True,  # Enabled by default
        judge_threshold: int = 75,
        judge_max_retries: int = 3,
    ):
        self.client = client or Anthropic()
        self.config = config or PipelineConfig()
        self.knowledge_base = knowledge_base
        self.state: PipelineState | None = None

        # Judge settings
        self.enable_judge = enable_judge
        self.judge_threshold = judge_threshold
        self.judge_max_retries = judge_max_retries

        # Load pipeline definition
        self.pipeline_def = self._load_pipeline_config(pipeline_config_path)

        # Set up paths
        self.templates_dir = Path(__file__).parent.parent / "templates"

        # Initialize stage executor
        self.stage_executor = StageExecutor(
            client=self.client,
            templates_dir=self.templates_dir,
            default_model=self.pipeline_def.default_model,
            default_max_tokens=self.pipeline_def.default_max_tokens,
            enable_judge=enable_judge,
            judge_max_retries=judge_max_retries,
            judge_threshold=judge_threshold,
        )

    def _load_pipeline_config(self, config_path: Path | None) -> PipelineDefinition:
        """Load pipeline definition from YAML file."""
        if config_path is None:
            config_path = Path(__file__).parent.parent.parent / "config" / "pipeline.yaml"

        if config_path.exists():
            with open(config_path) as f:
                data = yaml.safe_load(f)
            return PipelineDefinition(**data)

        # Return default pipeline if no config found
        return self._create_default_pipeline()

    def _create_default_pipeline(self) -> PipelineDefinition:
        """Create default 10-stage pipeline matching original orchestrator."""
        return PipelineDefinition(
            name="trading-strategy-generator",
            version="2.0",
            description="Default trading strategy generation pipeline",
            stages=[
                StageConfig(
                    stage_id=1,
                    name="strategy-ideation",
                    description="Parse and classify the strategy idea",
                    execution_mode=ExecutionMode.SEQUENTIAL,
                    nodes=[
                        NodeConfig(
                            node_id="strategy-ideation",
                            template="strategy-ideation-agent",
                        )
                    ],
                ),
                StageConfig(
                    stage_id=2,
                    name="market-context",
                    description="Analyze market conditions and context",
                    execution_mode=ExecutionMode.SEQUENTIAL,
                    nodes=[
                        NodeConfig(
                            node_id="market-context",
                            template="market-context-agent",
                        )
                    ],
                ),
                StageConfig(
                    stage_id=3,
                    name="research",
                    description="Research strategy from multiple angles",
                    execution_mode=ExecutionMode.PARALLEL,
                    nodes=[
                        NodeConfig(
                            node_id="market-research",
                            template="market-research-agent",
                            output_field="market_research",
                        ),
                        NodeConfig(
                            node_id="strategy-archetype",
                            template="strategy-archetype-agent",
                            output_field="archetype_analysis",
                        ),
                        NodeConfig(
                            node_id="similar-strategies",
                            template="similar-strategies-agent",
                            output_field="similar_strategies",
                        ),
                        NodeConfig(
                            node_id="feasibility",
                            template="feasibility-agent",
                            output_field="feasibility",
                        ),
                    ],
                ),
                StageConfig(
                    stage_id=4,
                    name="strategy-variants",
                    description="Generate strategy variations",
                    execution_mode=ExecutionMode.SEQUENTIAL,
                    nodes=[
                        NodeConfig(
                            node_id="strategy-variants",
                            template="strategy-variants-agent",
                        )
                    ],
                ),
                StageConfig(
                    stage_id=5,
                    name="evaluation",
                    description="Evaluate and rank variants",
                    execution_mode=ExecutionMode.SEQUENTIAL,
                    nodes=[
                        NodeConfig(
                            node_id="evaluation",
                            template="evaluation-agent",
                        )
                    ],
                ),
                StageConfig(
                    stage_id=6,
                    name="strategy-specification",
                    description="Create full strategy specification",
                    execution_mode=ExecutionMode.SEQUENTIAL,
                    nodes=[
                        NodeConfig(
                            node_id="strategy-spec",
                            template="strategy-specification-agent",
                        )
                    ],
                ),
                StageConfig(
                    stage_id=7,
                    name="implementation-plan",
                    description="Plan code implementation",
                    execution_mode=ExecutionMode.SEQUENTIAL,
                    nodes=[
                        NodeConfig(
                            node_id="implementation-plan",
                            template="implementation-plan-agent",
                        )
                    ],
                ),
                StageConfig(
                    stage_id=8,
                    name="risk-assessment",
                    description="Assess trading risks",
                    execution_mode=ExecutionMode.SEQUENTIAL,
                    nodes=[
                        NodeConfig(
                            node_id="risk-assessment",
                            template="risk-assessment-agent",
                        )
                    ],
                ),
                StageConfig(
                    stage_id=9,
                    name="validation",
                    description="Validate strategy for bias and overfitting",
                    execution_mode=ExecutionMode.SEQUENTIAL,
                    nodes=[
                        NodeConfig(
                            node_id="validation",
                            template="validation-agent",
                        )
                    ],
                ),
                StageConfig(
                    stage_id=10,
                    name="code-generation",
                    description="Generate executable Python code",
                    execution_mode=ExecutionMode.SEQUENTIAL,
                    nodes=[
                        NodeConfig(
                            node_id="code-generation",
                            template="code-generation-agent",
                        )
                    ],
                ),
            ],
        )

    async def run(
        self,
        idea: str | RawIdea,
        strategy_template: str | None = None,
    ) -> PipelineState:
        """Run the complete trading strategy generation pipeline.

        Args:
            idea: Raw strategy idea text or RawIdea object
            strategy_template: Optional TT2 strategy template ID to use

        Returns:
            PipelineState with all artifacts and generated code
        """
        # Initialize state
        if isinstance(idea, str):
            raw_idea = RawIdea(idea_text=idea)
        else:
            raw_idea = idea

        self.state = PipelineState(
            run_id=str(uuid.uuid4()),
            started_at=datetime.now().isoformat(),
            status="running",
            config=self.config,
            raw_idea=raw_idea,
        )

        # Build context with knowledge base and strategy template
        self.context = {
            "config": self.config.model_dump(),
            "state": {},
            "knowledge_base": self.knowledge_base,
            "strategy_template": strategy_template,
        }

        console.print(
            Panel(
                f"[bold blue]Trading Strategy Pipeline v2.0[/bold blue]\n\n"
                f"[dim]Run ID:[/dim] {self.state.run_id}\n"
                f"[dim]Idea:[/dim] {raw_idea.idea_text[:100]}...\n"
                f"[dim]Framework:[/dim] {self.config.target_framework}\n"
                f"[dim]Pipeline:[/dim] {self.pipeline_def.name}",
                title="📈 Modular Strategy Generator",
            )
        )

        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                for stage in self.pipeline_def.stages:
                    # Check if stage should be skipped
                    if not stage.required and stage.skip_condition:
                        from src.pipeline.stage_executor import ConditionEvaluator
                        if ConditionEvaluator.evaluate(stage.skip_condition, self.context):
                            continue

                    task = progress.add_task(
                        f"[cyan]Stage {stage.stage_id}: {stage.name}...",
                        total=None,
                    )

                    # Execute stage
                    await self._run_stage(stage)

                    progress.update(
                        task,
                        completed=True,
                        description=f"[green]✓ Stage {stage.stage_id}: {stage.name}",
                    )

            # Complete
            self.state.status = "completed"
            self.state.completed_at = datetime.now().isoformat()
            self._print_summary()

        except Exception as e:
            self.state.status = "failed"
            self.state.errors.append(str(e))
            self.state.completed_at = datetime.now().isoformat()
            console.print(f"[red]Pipeline failed: {e}[/red]")
            raise

        return self.state

    async def _run_stage(self, stage: StageConfig) -> None:
        """Execute a single pipeline stage."""
        # Build prompt function for this stage
        def build_prompt(node: NodeConfig, context: dict[str, Any]) -> str:
            return self._build_stage_prompt(stage.stage_id, node, context)

        # Check if judge is enabled for this stage
        use_judge = (self.enable_judge or stage.judge.enabled) and stage.judge.enabled is not False

        if use_judge:
            # Execute with judge evaluation and retry
            result, judge_result, retry_ctx = await self.stage_executor.execute_with_judge(
                stage=stage,
                build_prompt=build_prompt,
                context=self.context,
                expected_schema=stage.judge.expected_schema,
                max_retries=stage.judge.max_retries or self.judge_max_retries,
                threshold=stage.judge.threshold or self.judge_threshold,
            )

            # Log judge results
            if judge_result:
                console.print(
                    f"  [dim]Judge:[/dim] Score {judge_result.score}/100 "
                    f"({'PASS' if judge_result.passed else 'FAIL'}) "
                    f"[{retry_ctx.attempt_number} attempts]"
                )
        else:
            # Execute without judge
            result = await self.stage_executor.execute(stage, build_prompt, self.context)

        # Record trace
        trace = AgentTrace(
            agent_name=stage.name,
            stage=stage.stage_id,
            started_at=datetime.now().isoformat(),
            completed_at=datetime.now().isoformat(),
            duration_seconds=result.duration_seconds,
            status="completed" if result.success else "failed",
        )
        self.state.agent_traces.append(trace)

        # Handle errors
        if result.errors:
            self.state.warnings.extend(result.errors)

        if not result.success:
            if stage.required:
                raise RuntimeError(f"Required stage {stage.name} failed: {result.errors}")
            return

        # Map output to state
        self._map_output_to_state(stage.stage_id, result)

        # Update context for next stages
        attr_name = STAGE_OUTPUT_MAPPING.get(stage.stage_id)
        if attr_name and hasattr(self.state, attr_name):
            output = getattr(self.state, attr_name)
            if output:
                self.context["state"][attr_name] = output.model_dump() if hasattr(output, "model_dump") else output

    def _map_output_to_state(self, stage_id: int, result: StageResult) -> None:
        """Map stage output to pipeline state."""
        attr_name = STAGE_OUTPUT_MAPPING.get(stage_id)
        model_class = STAGE_MODEL_MAPPING.get(stage_id)

        if not attr_name or not model_class:
            return

        output = result.aggregated_output
        if output is None:
            return

        try:
            # Handle stage 3 (research) specially - it has multiple sub-outputs
            if stage_id == 3:
                # Output is a dict with multiple research results
                if isinstance(output, dict):
                    synthesis = ResearchSynthesis(
                        market_research=MarketResearch(**output["market_research"]) if "market_research" in output and output["market_research"] else None,
                        archetype_analysis=ArchetypeAnalysis(**output["archetype_analysis"]) if "archetype_analysis" in output and output["archetype_analysis"] else None,
                        similar_strategies=SimilarStrategiesAnalysis(**output["similar_strategies"]) if "similar_strategies" in output and output["similar_strategies"] else None,
                        feasibility=FeasibilityAssessment(**output["feasibility"]) if "feasibility" in output and output["feasibility"] else None,
                        synthesis_confidence=0.8,
                    )
                    setattr(self.state, attr_name, synthesis)
                else:
                    setattr(self.state, attr_name, model_class(**output))
            else:
                setattr(self.state, attr_name, model_class(**output))
        except Exception as e:
            self.state.warnings.append(f"Failed to parse stage {stage_id} output: {e}")

    def _build_stage_prompt(
        self,
        stage_id: int,
        node: NodeConfig,
        context: dict[str, Any],
    ) -> str:
        """Build user prompt for a specific stage and node."""
        # Include TT2 strategy template if available
        tt2_context = ""
        if context.get("strategy_template") and self.knowledge_base:
            template = self.knowledge_base.get_strategy(context["strategy_template"])
            if template:
                tt2_context = f"""
## TT2 Strategy Template
The user wants to implement the following TT2 strategy:
{json.dumps(template, indent=2, default=str)}

Use this template to guide your analysis and recommendations.
"""

        match stage_id:
            case 1:
                return f"""Parse this trading strategy idea:

## Raw Idea
{self.state.raw_idea.idea_text}

## Additional Context
{json.dumps(self.state.raw_idea.constraints or {}, indent=2)}
{tt2_context}
Respond with JSON matching the ParsedStrategyIdea schema."""

            case 2:
                return f"""Analyze market context for this strategy:

## Parsed Strategy
{json.dumps(self.state.parsed_idea.model_dump(), indent=2, default=str)}
{tt2_context}
Respond with JSON matching the MarketContext schema."""

            case 3:
                return f"""Research this trading strategy:

## Parsed Strategy
{json.dumps(self.state.parsed_idea.model_dump(), indent=2, default=str)}

## Market Context
{json.dumps(self.state.market_context.model_dump(), indent=2, default=str)}
{tt2_context}
Respond with JSON."""

            case 4:
                return f"""Generate strategy variants:

## Research Synthesis
{json.dumps(self.state.research_synthesis.model_dump(), indent=2, default=str)}
{tt2_context}
Respond with JSON matching StrategyVariants schema."""

            case 5:
                return f"""Evaluate strategy variants:

## Variants
{json.dumps(self.state.strategy_variants.model_dump(), indent=2, default=str)}

Respond with JSON matching EvaluationResults schema."""

            case 6:
                return f"""Create strategy specification:

## Best Variant
{json.dumps(self.state.evaluation_results.model_dump(), indent=2, default=str)}
{tt2_context}
Respond with JSON matching StrategySpecification schema."""

            case 7:
                return f"""Create implementation plan:

## Strategy Specification
{json.dumps(self.state.strategy_spec.model_dump(), indent=2, default=str)}

Target framework: {self.config.target_framework}

Respond with JSON matching ImplementationPlan schema."""

            case 8:
                # Include TT2 risk rules if available
                tt2_risk_rules = ""
                if self.knowledge_base:
                    risk_mgmt = self.knowledge_base.get_risk_management()
                    if risk_mgmt:
                        tt2_risk_rules = f"""
## TT2 Risk Management Rules
Apply these risk management principles from Trading Tickers 2:
{json.dumps(risk_mgmt, indent=2, default=str)}
"""
                return f"""Assess strategy risks:

## Strategy Specification
{json.dumps(self.state.strategy_spec.model_dump(), indent=2, default=str)}
{tt2_risk_rules}
Respond with JSON matching RiskAssessment schema."""

            case 9:
                return f"""Validate strategy:

## Strategy Specification
{json.dumps(self.state.strategy_spec.model_dump(), indent=2, default=str)}

## Risk Assessment
{json.dumps(self.state.risk_assessment.model_dump(), indent=2, default=str)}

Respond with JSON matching ValidationReport schema."""

            case 10:
                return f"""Generate Python code for this strategy:

## Strategy Specification
{json.dumps(self.state.strategy_spec.model_dump(), indent=2, default=str)}

## Implementation Plan
{json.dumps(self.state.implementation_plan.model_dump(), indent=2, default=str)}

Target framework: {self.config.target_framework}

Generate complete, executable Python code. Respond with JSON matching CodeOutput schema."""

            case _:
                return "Process the input and respond with JSON."

    def _print_summary(self) -> None:
        """Print pipeline summary."""
        console.print("\n")

        if self.state.strategy_spec:
            console.print(
                Panel(
                    f"[bold green]Strategy:[/bold green] {self.state.strategy_spec.name}\n\n"
                    f"[dim]Family:[/dim] {self.state.strategy_spec.strategy_family.value}\n"
                    f"[dim]Asset:[/dim] {self.state.strategy_spec.asset_class.value}\n"
                    f"[dim]Timeframe:[/dim] {self.state.strategy_spec.primary_timeframe.value}\n\n"
                    f"[dim]Hypothesis:[/dim] {self.state.strategy_spec.core_hypothesis[:200]}...",
                    title="📊 Strategy Generated",
                )
            )

        if self.state.code_output and self.state.code_output.strategy_code:
            console.print(
                Panel(
                    f"[bold green]Code Generated![/bold green]\n\n"
                    f"[dim]Main file:[/dim] {self.state.code_output.strategy_code.filename}\n"
                    f"[dim]Framework:[/dim] {', '.join(self.state.code_output.compatible_frameworks)}",
                    title="💻 Code Output",
                )
            )

        if self.state.validation_report:
            status_color = (
                "green" if self.state.validation_report.overall_status == "pass" else "yellow"
            )
            console.print(
                Panel(
                    f"[bold {status_color}]Validation:[/bold {status_color}] "
                    f"{self.state.validation_report.overall_status.upper()}\n"
                    f"[dim]Score:[/dim] {self.state.validation_report.validation_score:.0%}\n"
                    f"[dim]Issues:[/dim] {self.state.validation_report.critical_issues} critical, "
                    f"{self.state.validation_report.warnings} warnings",
                    title="✅ Validation",
                )
            )


# Alias for backward compatibility
TradingStrategyOrchestratorV2 = ModularOrchestrator
