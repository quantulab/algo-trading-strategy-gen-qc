"""Trading Strategy Pipeline Orchestrator.

The central coordinator that owns the end-to-end workflow for generating
algorithmic trading strategies, routing work to specialized agents.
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
    ParsedStrategyIdea,
    MarketContext,
    MarketResearch,
    ArchetypeAnalysis,
    SimilarStrategiesAnalysis,
    FeasibilityAssessment,
    ResearchSynthesis,
    StrategyVariants,
    EvaluationResults,
    StrategySpecification,
    ImplementationPlan,
    RiskAssessment,
    ValidationReport,
    CodeOutput,
    PipelineConfig,
    PipelineState,
    AgentTrace,
)
from src.agents.base import BaseAgent


console = Console()


class TradingStrategyOrchestrator:
    """Orchestrates the complete trading strategy generation pipeline.

    Pipeline Stages:
    1. Strategy Ideation - Parse idea, identify strategy family
    2. Market Context - Analyze market conditions, asset characteristics
    3. Research (parallel):
       - Market Research - Academic research, historical patterns
       - Strategy Archetypes - Match to known strategy templates
       - Similar Strategies - Find comparable strategies
       - Feasibility Assessment - Capital, execution constraints
    4. Strategy Variants - Generate multiple strategy variations
    5. Evaluation - Score and rank variants
    6. Strategy Specification - Full trading rules document
    7. Implementation Plan - Code architecture, tasks
    8. Risk Assessment - Position, portfolio, market risks
    9. Validation - Check for overfitting, lookahead bias
    10. Code Generation - Produce executable Python code
    """

    def __init__(
        self,
        client: Anthropic | None = None,
        config: PipelineConfig | None = None,
    ):
        self.client = client or Anthropic()
        self.config = config or PipelineConfig()
        self.state: PipelineState | None = None

    async def run(self, idea: str | RawIdea) -> PipelineState:
        """Run the complete trading strategy generation pipeline.

        Args:
            idea: Raw strategy idea text or RawIdea object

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

        console.print(Panel(
            f"[bold blue]Trading Strategy Pipeline[/bold blue]\n\n"
            f"[dim]Run ID:[/dim] {self.state.run_id}\n"
            f"[dim]Idea:[/dim] {raw_idea.idea_text[:100]}...\n"
            f"[dim]Framework:[/dim] {self.config.target_framework}",
            title="📈 Strategy Generator",
        ))

        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                # Stage 1: Strategy Ideation
                task = progress.add_task("[cyan]Stage 1: Parsing strategy idea...", total=None)
                await self._run_stage_1()
                progress.update(task, completed=True, description="[green]✓ Stage 1: Idea parsed")

                # Stage 2: Market Context
                task = progress.add_task("[cyan]Stage 2: Analyzing market context...", total=None)
                await self._run_stage_2()
                progress.update(task, completed=True, description="[green]✓ Stage 2: Context analyzed")

                # Stage 3: Research (parallel)
                task = progress.add_task("[cyan]Stage 3: Researching (4 agents in parallel)...", total=None)
                await self._run_stage_3()
                progress.update(task, completed=True, description="[green]✓ Stage 3: Research complete")

                # Stage 4: Strategy Variants
                task = progress.add_task("[cyan]Stage 4: Generating strategy variants...", total=None)
                await self._run_stage_4()
                progress.update(task, completed=True, description="[green]✓ Stage 4: Variants generated")

                # Stage 5: Evaluation
                task = progress.add_task("[cyan]Stage 5: Evaluating variants...", total=None)
                await self._run_stage_5()
                progress.update(task, completed=True, description="[green]✓ Stage 5: Variants evaluated")

                # Stage 6: Strategy Specification
                task = progress.add_task("[cyan]Stage 6: Creating specification...", total=None)
                await self._run_stage_6()
                progress.update(task, completed=True, description="[green]✓ Stage 6: Spec created")

                # Stage 7: Implementation Plan
                task = progress.add_task("[cyan]Stage 7: Planning implementation...", total=None)
                await self._run_stage_7()
                progress.update(task, completed=True, description="[green]✓ Stage 7: Plan created")

                # Stage 8: Risk Assessment
                task = progress.add_task("[cyan]Stage 8: Assessing risks...", total=None)
                await self._run_stage_8()
                progress.update(task, completed=True, description="[green]✓ Stage 8: Risks assessed")

                # Stage 9: Validation
                task = progress.add_task("[cyan]Stage 9: Validating strategy...", total=None)
                await self._run_stage_9()
                progress.update(task, completed=True, description="[green]✓ Stage 9: Validated")

                # Stage 10: Code Generation
                task = progress.add_task("[cyan]Stage 10: Generating code...", total=None)
                await self._run_stage_10()
                progress.update(task, completed=True, description="[green]✓ Stage 10: Code generated")

            # Complete
            self.state.status = "completed"
            self.state.completed_at = datetime.now().isoformat()

            # Show summary
            self._print_summary()

        except Exception as e:
            self.state.status = "failed"
            self.state.errors.append(str(e))
            self.state.completed_at = datetime.now().isoformat()
            console.print(f"[red]Pipeline failed: {e}[/red]")
            raise

        return self.state

    async def _run_stage_1(self) -> None:
        """Stage 1: Strategy Ideation - Parse and classify the idea."""
        result = await self._call_agent(
            "strategy-ideation",
            stage=1,
            system_prompt=self._load_template("strategy-ideation-agent"),
            user_prompt=self._build_ideation_prompt(),
        )
        self.state.parsed_idea = ParsedStrategyIdea(**result)

    async def _run_stage_2(self) -> None:
        """Stage 2: Market Context - Analyze market conditions."""
        result = await self._call_agent(
            "market-context",
            stage=2,
            system_prompt=self._load_template("market-context-agent"),
            user_prompt=self._build_context_prompt(),
        )
        self.state.market_context = MarketContext(**result)

    async def _run_stage_3(self) -> None:
        """Stage 3: Research - Run parallel research agents."""
        if self.config.parallelization == "sequential":
            # Sequential
            results = []
            for name in ["market-research", "strategy-archetype", "similar-strategies", "feasibility"]:
                result = await self._call_agent(
                    name,
                    stage=3,
                    system_prompt=self._get_research_prompt(name),
                    user_prompt=self._build_research_prompt(),
                )
                results.append(result)
        else:
            # Parallel
            tasks = [
                self._call_agent("market-research", 3, self._get_research_prompt("market-research"), self._build_research_prompt()),
                self._call_agent("strategy-archetype", 3, self._get_research_prompt("strategy-archetype"), self._build_research_prompt()),
                self._call_agent("similar-strategies", 3, self._get_research_prompt("similar-strategies"), self._build_research_prompt()),
                self._call_agent("feasibility", 3, self._get_research_prompt("feasibility"), self._build_research_prompt()),
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        market_research = None
        archetype_analysis = None
        similar_strategies = None
        feasibility = None

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.state.warnings.append(f"Research agent {i} failed: {result}")
                continue
            if i == 0:
                market_research = MarketResearch(**result)
            elif i == 1:
                archetype_analysis = ArchetypeAnalysis(**result)
            elif i == 2:
                similar_strategies = SimilarStrategiesAnalysis(**result)
            elif i == 3:
                feasibility = FeasibilityAssessment(**result)

        self.state.research_synthesis = ResearchSynthesis(
            market_research=market_research,
            archetype_analysis=archetype_analysis,
            similar_strategies=similar_strategies,
            feasibility=feasibility,
            synthesis_confidence=0.8,
        )

    async def _run_stage_4(self) -> None:
        """Stage 4: Strategy Variants - Generate multiple variations."""
        result = await self._call_agent(
            "strategy-variants",
            stage=4,
            system_prompt=self._get_variants_prompt(),
            user_prompt=self._build_variants_prompt(),
        )
        self.state.strategy_variants = StrategyVariants(**result)

    async def _run_stage_5(self) -> None:
        """Stage 5: Evaluation - Score and rank variants."""
        result = await self._call_agent(
            "evaluation",
            stage=5,
            system_prompt=self._get_evaluation_prompt(),
            user_prompt=self._build_evaluation_prompt(),
        )
        self.state.evaluation_results = EvaluationResults(**result)

    async def _run_stage_6(self) -> None:
        """Stage 6: Strategy Specification - Full trading rules."""
        result = await self._call_agent(
            "strategy-spec",
            stage=6,
            system_prompt=self._get_spec_prompt(),
            user_prompt=self._build_spec_prompt(),
        )
        self.state.strategy_spec = StrategySpecification(**result)

    async def _run_stage_7(self) -> None:
        """Stage 7: Implementation Plan - Code architecture."""
        result = await self._call_agent(
            "implementation-plan",
            stage=7,
            system_prompt=self._get_impl_prompt(),
            user_prompt=self._build_impl_prompt(),
        )
        self.state.implementation_plan = ImplementationPlan(**result)

    async def _run_stage_8(self) -> None:
        """Stage 8: Risk Assessment - Trading risks."""
        result = await self._call_agent(
            "risk-assessment",
            stage=8,
            system_prompt=self._get_risk_prompt(),
            user_prompt=self._build_risk_prompt(),
        )
        self.state.risk_assessment = RiskAssessment(**result)

    async def _run_stage_9(self) -> None:
        """Stage 9: Validation - Check for bias, overfitting."""
        result = await self._call_agent(
            "validation",
            stage=9,
            system_prompt=self._get_validation_prompt(),
            user_prompt=self._build_validation_prompt(),
        )
        self.state.validation_report = ValidationReport(**result)

    async def _run_stage_10(self) -> None:
        """Stage 10: Code Generation - Produce Python code."""
        result = await self._call_agent(
            "code-generation",
            stage=10,
            system_prompt=self._load_template("code-generation-agent"),
            user_prompt=self._build_code_prompt(),
        )
        self.state.code_output = CodeOutput(**result)

    async def _call_agent(
        self,
        agent_name: str,
        stage: int,
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        """Call an agent and return parsed JSON response."""
        import json

        started_at = datetime.now()
        trace = AgentTrace(
            agent_name=agent_name,
            stage=stage,
            started_at=started_at.isoformat(),
            status="running",
        )

        try:
            response = self.client.messages.create(
                model=self.config.model,
                max_tokens=8192,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )

            raw_text = response.content[0].text

            # Extract JSON
            result = self._extract_json(raw_text)

            trace.status = "completed"
            trace.completed_at = datetime.now().isoformat()
            trace.duration_seconds = (datetime.now() - started_at).total_seconds()

            self.state.agent_traces.append(trace)
            return result

        except Exception as e:
            trace.status = "failed"
            trace.error = str(e)
            trace.completed_at = datetime.now().isoformat()
            self.state.agent_traces.append(trace)
            raise

    def _extract_json(self, text: str) -> dict[str, Any]:
        """Extract JSON from text, handling code blocks."""
        import json

        # Try code blocks first
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            if end > start:
                text = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            if end > start:
                text = text[start:end].strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Find JSON object
            for i, char in enumerate(text):
                if char == "{":
                    depth = 0
                    for j, c in enumerate(text[i:], i):
                        if c == "{":
                            depth += 1
                        elif c == "}":
                            depth -= 1
                            if depth == 0:
                                try:
                                    return json.loads(text[i:j+1])
                                except:
                                    continue
            raise ValueError(f"Could not extract JSON from response")

    def _load_template(self, name: str) -> str:
        """Load agent template from file."""
        from pathlib import Path
        template_path = Path(__file__).parent.parent / "templates" / f"{name}.md"
        if template_path.exists():
            return template_path.read_text()
        return f"You are the {name} agent for trading strategy generation."

    def _build_ideation_prompt(self) -> str:
        """Build prompt for strategy ideation."""
        import json
        return f"""Parse this trading strategy idea:

## Raw Idea
{self.state.raw_idea.idea_text}

## Additional Context
{json.dumps(self.state.raw_idea.constraints or {}, indent=2)}

Respond with JSON matching the ParsedStrategyIdea schema."""

    def _build_context_prompt(self) -> str:
        """Build prompt for market context."""
        import json
        return f"""Analyze market context for this strategy:

## Parsed Strategy
{json.dumps(self.state.parsed_idea.model_dump(), indent=2, default=str)}

Respond with JSON matching the MarketContext schema."""

    def _build_research_prompt(self) -> str:
        """Build prompt for research agents."""
        import json
        return f"""Research this trading strategy:

## Parsed Strategy
{json.dumps(self.state.parsed_idea.model_dump(), indent=2, default=str)}

## Market Context
{json.dumps(self.state.market_context.model_dump(), indent=2, default=str)}

Respond with JSON."""

    def _get_research_prompt(self, agent: str) -> str:
        """Get system prompt for research agent."""
        template_map = {
            "market-research": "market-research-agent",
            "strategy-archetype": "strategy-archetype-agent",
            "similar-strategies": "similar-strategies-agent",
            "feasibility": "feasibility-agent",
        }
        template_name = template_map.get(agent)
        if template_name:
            return self._load_template(template_name)
        return "You are a trading strategy research agent."

    def _get_variants_prompt(self) -> str:
        return self._load_template("strategy-variants-agent")

    def _build_variants_prompt(self) -> str:
        import json
        return f"""Generate strategy variants:

## Research Synthesis
{json.dumps(self.state.research_synthesis.model_dump(), indent=2, default=str)}

Respond with JSON matching StrategyVariants schema."""

    def _get_evaluation_prompt(self) -> str:
        return self._load_template("evaluation-agent")

    def _build_evaluation_prompt(self) -> str:
        import json
        return f"""Evaluate strategy variants:

## Variants
{json.dumps(self.state.strategy_variants.model_dump(), indent=2, default=str)}

Respond with JSON matching EvaluationResults schema."""

    def _get_spec_prompt(self) -> str:
        return self._load_template("strategy-specification-agent")

    def _build_spec_prompt(self) -> str:
        import json
        return f"""Create strategy specification:

## Best Variant
{json.dumps(self.state.evaluation_results.model_dump(), indent=2, default=str)}

Respond with JSON matching StrategySpecification schema."""

    def _get_impl_prompt(self) -> str:
        return self._load_template("implementation-plan-agent")

    def _build_impl_prompt(self) -> str:
        import json
        return f"""Create implementation plan:

## Strategy Specification
{json.dumps(self.state.strategy_spec.model_dump(), indent=2, default=str)}

Target framework: {self.config.target_framework}

Respond with JSON matching ImplementationPlan schema."""

    def _get_risk_prompt(self) -> str:
        return self._load_template("risk-assessment-agent")

    def _build_risk_prompt(self) -> str:
        import json
        return f"""Assess strategy risks:

## Strategy Specification
{json.dumps(self.state.strategy_spec.model_dump(), indent=2, default=str)}

Respond with JSON matching RiskAssessment schema."""

    def _get_validation_prompt(self) -> str:
        return self._load_template("validation-agent")

    def _build_validation_prompt(self) -> str:
        import json
        return f"""Validate strategy:

## Strategy Specification
{json.dumps(self.state.strategy_spec.model_dump(), indent=2, default=str)}

## Risk Assessment
{json.dumps(self.state.risk_assessment.model_dump(), indent=2, default=str)}

Respond with JSON matching ValidationReport schema."""

    def _build_code_prompt(self) -> str:
        import json
        return f"""Generate Python code for this strategy:

## Strategy Specification
{json.dumps(self.state.strategy_spec.model_dump(), indent=2, default=str)}

## Implementation Plan
{json.dumps(self.state.implementation_plan.model_dump(), indent=2, default=str)}

Target framework: {self.config.target_framework}

Generate complete, executable Python code. Respond with JSON matching CodeOutput schema."""

    def _print_summary(self) -> None:
        """Print pipeline summary."""
        console.print("\n")

        if self.state.strategy_spec:
            console.print(Panel(
                f"[bold green]Strategy:[/bold green] {self.state.strategy_spec.name}\n\n"
                f"[dim]Family:[/dim] {self.state.strategy_spec.strategy_family.value}\n"
                f"[dim]Asset:[/dim] {self.state.strategy_spec.asset_class.value}\n"
                f"[dim]Timeframe:[/dim] {self.state.strategy_spec.primary_timeframe.value}\n\n"
                f"[dim]Hypothesis:[/dim] {self.state.strategy_spec.core_hypothesis[:200]}...",
                title="📊 Strategy Generated",
            ))

        if self.state.code_output and self.state.code_output.strategy_code:
            console.print(Panel(
                f"[bold green]Code Generated![/bold green]\n\n"
                f"[dim]Main file:[/dim] {self.state.code_output.strategy_code.filename}\n"
                f"[dim]Framework:[/dim] {', '.join(self.state.code_output.compatible_frameworks)}",
                title="💻 Code Output",
            ))

        if self.state.validation_report:
            status_color = "green" if self.state.validation_report.overall_status == "pass" else "yellow"
            console.print(Panel(
                f"[bold {status_color}]Validation:[/bold {status_color}] {self.state.validation_report.overall_status.upper()}\n"
                f"[dim]Score:[/dim] {self.state.validation_report.validation_score:.0%}\n"
                f"[dim]Issues:[/dim] {self.state.validation_report.critical_issues} critical, {self.state.validation_report.warnings} warnings",
                title="✅ Validation",
            ))


# Alias for backward compatibility
StrategyOrchestrator = TradingStrategyOrchestrator
