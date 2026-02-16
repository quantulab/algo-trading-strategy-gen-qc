"""Strategy Pipeline Orchestrator.

The central coordinator that owns the end-to-end workflow, routing work
to specialized agents and synthesizing their outputs.
"""

import asyncio
import uuid
from datetime import datetime
from typing import Any

from anthropic import Anthropic
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.models.schemas import (
    RawIdea,
    NormalizedBrief,
    RequirementsContext,
    DomainIntelligence,
    AudienceIntelligence,
    CompetitiveIntelligence,
    FeasibilityAssessment,
    ResearchSynthesis,
    StrategicOptions,
    EvaluationResults,
    StrategyDocument,
    ExecutionRoadmap,
    RiskAssessment,
    ValidationReport,
    PackagedOutputs,
    PipelineConfig,
    PipelineState,
    AgentTrace,
)
from src.agents import (
    IdeaNormalizationAgent,
    ContextEnrichmentAgent,
    DomainResearchAgent,
    AudiencePersonaAgent,
    CompetitorAnalogueAgent,
    ConstraintsRealityAgent,
    StrategicOptionsAgent,
    EvaluationTradeoffAgent,
    StrategySynthesisAgent,
    ExecutionRoadmapAgent,
    RiskFailureAgent,
    ValidationCoherenceAgent,
    PackagingExportAgent,
)


console = Console()


class StrategyOrchestrator:
    """Orchestrates the complete strategy generation pipeline.

    The orchestrator:
    1. Receives raw ideas and normalizes them
    2. Enriches context and constraints
    3. Runs research agents in parallel
    4. Generates and evaluates strategic options
    5. Synthesizes the recommended strategy
    6. Creates execution roadmap
    7. Assesses risks
    8. Validates coherence
    9. Packages outputs

    Follows the coordinator/dispatcher pattern where this central orchestrator
    routes work to specialized agents and aggregates results.
    """

    def __init__(
        self,
        client: Anthropic | None = None,
        config: PipelineConfig | None = None,
    ):
        self.client = client or Anthropic()
        self.config = config or PipelineConfig()
        self.state: PipelineState | None = None

        # Initialize agents
        self._init_agents()

    def _init_agents(self) -> None:
        """Initialize all pipeline agents."""
        model = self.config.model

        # Stage 1
        self.idea_normalization = IdeaNormalizationAgent(self.client, model)

        # Stage 2
        self.context_enrichment = ContextEnrichmentAgent(self.client, model)

        # Stage 3 (parallel)
        self.domain_research = DomainResearchAgent(self.client, model)
        self.audience_persona = AudiencePersonaAgent(self.client, model)
        self.competitor_analogue = CompetitorAnalogueAgent(self.client, model)
        self.constraints_reality = ConstraintsRealityAgent(self.client, model)

        # Stage 4
        self.strategic_options = StrategicOptionsAgent(self.client, model)

        # Stage 5
        self.evaluation_tradeoff = EvaluationTradeoffAgent(self.client, model)

        # Stage 6
        self.strategy_synthesis = StrategySynthesisAgent(self.client, model)

        # Stage 7
        self.execution_roadmap = ExecutionRoadmapAgent(self.client, model)

        # Stage 8
        self.risk_failure = RiskFailureAgent(self.client, model)

        # Stage 9
        self.validation_coherence = ValidationCoherenceAgent(self.client, model)

        # Stage 10
        self.packaging_export = PackagingExportAgent(self.client, model)

    async def run(self, idea: str | RawIdea) -> PipelineState:
        """Run the complete strategy generation pipeline.

        Args:
            idea: Raw idea text or RawIdea object

        Returns:
            PipelineState with all artifacts and traces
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

        console.print(Panel(
            f"[bold blue]Starting Strategy Pipeline[/bold blue]\n\n"
            f"[dim]Run ID:[/dim] {self.state.run_id}\n"
            f"[dim]Idea:[/dim] {raw_idea.idea_text[:100]}...",
            title="🚀 Strategy Generator",
        ))

        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                # Stage 1: Idea Normalization
                task = progress.add_task("[cyan]Stage 1: Normalizing idea...", total=None)
                await self._run_stage_1()
                progress.update(task, completed=True, description="[green]✓ Stage 1: Idea normalized")

                # Stage 2: Context Enrichment
                task = progress.add_task("[cyan]Stage 2: Enriching context...", total=None)
                await self._run_stage_2()
                progress.update(task, completed=True, description="[green]✓ Stage 2: Context enriched")

                # Stage 3: Research (parallel)
                task = progress.add_task("[cyan]Stage 3: Researching (4 agents in parallel)...", total=None)
                await self._run_stage_3()
                progress.update(task, completed=True, description="[green]✓ Stage 3: Research complete")

                # Stage 4: Strategic Options
                task = progress.add_task("[cyan]Stage 4: Generating strategic options...", total=None)
                await self._run_stage_4()
                progress.update(task, completed=True, description="[green]✓ Stage 4: Options generated")

                # Stage 5: Evaluation
                task = progress.add_task("[cyan]Stage 5: Evaluating options...", total=None)
                await self._run_stage_5()
                progress.update(task, completed=True, description="[green]✓ Stage 5: Options evaluated")

                # Stage 6: Strategy Synthesis
                task = progress.add_task("[cyan]Stage 6: Synthesizing strategy...", total=None)
                await self._run_stage_6()
                progress.update(task, completed=True, description="[green]✓ Stage 6: Strategy synthesized")

                # Stage 7: Execution Roadmap
                task = progress.add_task("[cyan]Stage 7: Creating roadmap...", total=None)
                await self._run_stage_7()
                progress.update(task, completed=True, description="[green]✓ Stage 7: Roadmap created")

                # Stage 8: Risk Assessment
                task = progress.add_task("[cyan]Stage 8: Assessing risks...", total=None)
                await self._run_stage_8()
                progress.update(task, completed=True, description="[green]✓ Stage 8: Risks assessed")

                # Stage 9: Validation
                task = progress.add_task("[cyan]Stage 9: Validating coherence...", total=None)
                await self._run_stage_9()
                progress.update(task, completed=True, description="[green]✓ Stage 9: Validation complete")

                # Stage 10: Packaging
                task = progress.add_task("[cyan]Stage 10: Packaging outputs...", total=None)
                await self._run_stage_10()
                progress.update(task, completed=True, description="[green]✓ Stage 10: Outputs packaged")

            # Complete
            self.state.status = "completed"
            self.state.completed_at = datetime.now().isoformat()

            console.print(Panel(
                f"[bold green]Pipeline Complete![/bold green]\n\n"
                f"[dim]Duration:[/dim] {self._calculate_duration()}\n"
                f"[dim]Agents run:[/dim] {len(self.state.agent_traces)}\n"
                f"[dim]Errors:[/dim] {len(self.state.errors)}",
                title="✅ Success",
            ))

        except Exception as e:
            self.state.status = "failed"
            self.state.errors.append(str(e))
            self.state.completed_at = datetime.now().isoformat()
            console.print(f"[red]Pipeline failed: {e}[/red]")
            raise

        return self.state

    async def _run_stage_1(self) -> None:
        """Stage 1: Idea Normalization."""
        result = await self.idea_normalization.run(
            raw_idea=self.state.raw_idea.model_dump()
        )

        if result.trace:
            self.state.agent_traces.append(result.trace)

        if not result.success:
            raise RuntimeError(f"Stage 1 failed: {result.error}")

        self.state.normalized_brief = result.output

    async def _run_stage_2(self) -> None:
        """Stage 2: Context Enrichment."""
        result = await self.context_enrichment.run(
            normalized_brief=self.state.normalized_brief
        )

        if result.trace:
            self.state.agent_traces.append(result.trace)

        if not result.success:
            raise RuntimeError(f"Stage 2 failed: {result.error}")

        self.state.requirements_context = result.output

    async def _run_stage_3(self) -> None:
        """Stage 3: Research (parallel execution)."""
        # Run all research agents in parallel
        if self.config.parallelization == "sequential":
            # Sequential execution
            results = []
            for agent in [
                self.domain_research,
                self.audience_persona,
                self.competitor_analogue,
                self.constraints_reality,
            ]:
                result = await agent.run(
                    requirements_context=self.state.requirements_context,
                    normalized_brief=self.state.normalized_brief,
                )
                results.append(result)
        else:
            # Parallel execution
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
            results = await asyncio.gather(*tasks)

        # Collect traces
        for result in results:
            if result.trace:
                self.state.agent_traces.append(result.trace)

        # Check for failures
        for i, result in enumerate(results):
            if not result.success:
                agent_names = ["domain", "audience", "competitor", "constraints"]
                self.state.warnings.append(f"Stage 3 {agent_names[i]} agent failed: {result.error}")

        # Extract outputs
        domain = results[0].output if results[0].success else None
        audience = results[1].output if results[1].success else None
        competitive = results[2].output if results[2].success else None
        feasibility = results[3].output if results[3].success else None

        # Synthesize research
        self.state.research_synthesis = ResearchSynthesis(
            domain=domain,
            audience=audience,
            competitive=competitive,
            feasibility=feasibility,
            synthesis_confidence=0.8,
        )

    async def _run_stage_4(self) -> None:
        """Stage 4: Strategic Options Generation."""
        result = await self.strategic_options.run(
            requirements_context=self.state.requirements_context,
            research_synthesis=self.state.research_synthesis,
        )

        if result.trace:
            self.state.agent_traces.append(result.trace)

        if not result.success:
            raise RuntimeError(f"Stage 4 failed: {result.error}")

        self.state.strategic_options = result.output

    async def _run_stage_5(self) -> None:
        """Stage 5: Evaluation & Trade-off Analysis."""
        result = await self.evaluation_tradeoff.run(
            strategic_options=self.state.strategic_options,
            requirements_context=self.state.requirements_context,
        )

        if result.trace:
            self.state.agent_traces.append(result.trace)

        if not result.success:
            raise RuntimeError(f"Stage 5 failed: {result.error}")

        self.state.evaluation_results = result.output

    async def _run_stage_6(self) -> None:
        """Stage 6: Strategy Synthesis."""
        result = await self.strategy_synthesis.run(
            evaluation_results=self.state.evaluation_results,
            strategic_options=self.state.strategic_options,
            research_synthesis=self.state.research_synthesis,
            requirements_context=self.state.requirements_context,
        )

        if result.trace:
            self.state.agent_traces.append(result.trace)

        if not result.success:
            raise RuntimeError(f"Stage 6 failed: {result.error}")

        self.state.strategy_document = result.output

    async def _run_stage_7(self) -> None:
        """Stage 7: Execution Roadmap."""
        result = await self.execution_roadmap.run(
            strategy_document=self.state.strategy_document,
            feasibility_assessment=self.state.research_synthesis.feasibility if self.state.research_synthesis else None,
        )

        if result.trace:
            self.state.agent_traces.append(result.trace)

        if not result.success:
            raise RuntimeError(f"Stage 7 failed: {result.error}")

        self.state.execution_roadmap = result.output

    async def _run_stage_8(self) -> None:
        """Stage 8: Risk & Failure Mode Assessment."""
        result = await self.risk_failure.run(
            strategy_document=self.state.strategy_document,
            execution_roadmap=self.state.execution_roadmap,
        )

        if result.trace:
            self.state.agent_traces.append(result.trace)

        if not result.success:
            raise RuntimeError(f"Stage 8 failed: {result.error}")

        self.state.risk_assessment = result.output

    async def _run_stage_9(self) -> None:
        """Stage 9: Validation & Coherence Check."""
        result = await self.validation_coherence.run(
            normalized_brief=self.state.normalized_brief,
            requirements_context=self.state.requirements_context,
            research_synthesis=self.state.research_synthesis,
            strategic_options=self.state.strategic_options,
            evaluation_results=self.state.evaluation_results,
            strategy_document=self.state.strategy_document,
            execution_roadmap=self.state.execution_roadmap,
            risk_assessment=self.state.risk_assessment,
        )

        if result.trace:
            self.state.agent_traces.append(result.trace)

        if not result.success:
            raise RuntimeError(f"Stage 9 failed: {result.error}")

        self.state.validation_report = result.output

        # Check if validation passed
        if self.config.require_validation_pass:
            if self.state.validation_report.overall_status == "fail":
                self.state.warnings.append(
                    f"Validation failed with {self.state.validation_report.critical_issues} critical issues"
                )

    async def _run_stage_10(self) -> None:
        """Stage 10: Packaging & Export."""
        result = await self.packaging_export.run(
            strategy_document=self.state.strategy_document,
            execution_roadmap=self.state.execution_roadmap,
            risk_assessment=self.state.risk_assessment,
            validation_report=self.state.validation_report,
            output_formats=self.config.output_formats,
        )

        if result.trace:
            self.state.agent_traces.append(result.trace)

        if not result.success:
            raise RuntimeError(f"Stage 10 failed: {result.error}")

        self.state.packaged_outputs = result.output

    def _calculate_duration(self) -> str:
        """Calculate pipeline duration."""
        if not self.state or not self.state.completed_at:
            return "N/A"

        start = datetime.fromisoformat(self.state.started_at)
        end = datetime.fromisoformat(self.state.completed_at)
        duration = end - start

        minutes = int(duration.total_seconds() // 60)
        seconds = int(duration.total_seconds() % 60)

        return f"{minutes}m {seconds}s"
