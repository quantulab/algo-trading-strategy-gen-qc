"""Pipeline runner for strategy generation."""

import asyncio
import json
from pathlib import Path
from datetime import datetime

from anthropic import Anthropic
from rich.console import Console

from src.models.schemas import RawIdea, PipelineConfig, PipelineState
from src.pipeline.orchestrator import StrategyOrchestrator


console = Console()


async def run_pipeline(
    idea: str | RawIdea,
    config: PipelineConfig | None = None,
    output_dir: Path | None = None,
    client: Anthropic | None = None,
) -> PipelineState:
    """Run the strategy generation pipeline.

    Args:
        idea: Raw idea text or RawIdea object
        config: Pipeline configuration
        output_dir: Directory to save outputs (optional)
        client: Anthropic client (optional, will create one if not provided)

    Returns:
        PipelineState with all artifacts

    Example:
        ```python
        from src.pipeline import run_pipeline

        result = await run_pipeline(
            "Build a SaaS product for freelance designers",
            output_dir=Path("./output")
        )
        ```
    """
    # Create orchestrator
    orchestrator = StrategyOrchestrator(
        client=client,
        config=config,
    )

    # Run pipeline
    state = await orchestrator.run(idea)

    # Save outputs if directory provided
    if output_dir and state.status == "completed":
        await save_outputs(state, output_dir)

    return state


async def save_outputs(state: PipelineState, output_dir: Path) -> None:
    """Save pipeline outputs to directory.

    Args:
        state: Completed pipeline state
        output_dir: Directory to save outputs
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = output_dir / f"strategy_{timestamp}"
    run_dir.mkdir(parents=True, exist_ok=True)

    console.print(f"\n[dim]Saving outputs to {run_dir}[/dim]")

    # Save full state as JSON
    state_path = run_dir / "pipeline_state.json"
    with open(state_path, "w") as f:
        json.dump(state.model_dump(), f, indent=2, default=str)
    console.print(f"  [green]✓[/green] pipeline_state.json")

    # Save markdown document
    if state.packaged_outputs and state.packaged_outputs.markdown_document:
        md_path = run_dir / "strategy_document.md"
        with open(md_path, "w") as f:
            f.write(state.packaged_outputs.markdown_document)
        console.print(f"  [green]✓[/green] strategy_document.md")

    # Save JSON spec
    if state.packaged_outputs and state.packaged_outputs.json_spec:
        json_path = run_dir / "strategy_spec.json"
        with open(json_path, "w") as f:
            json.dump(state.packaged_outputs.json_spec, f, indent=2, default=str)
        console.print(f"  [green]✓[/green] strategy_spec.json")

    # Save executive summary
    if state.packaged_outputs and state.packaged_outputs.executive_summary:
        summary_path = run_dir / "executive_summary.md"
        with open(summary_path, "w") as f:
            f.write(state.packaged_outputs.executive_summary)
        console.print(f"  [green]✓[/green] executive_summary.md")

    # Save slide outline
    if state.packaged_outputs and state.packaged_outputs.slide_outline:
        slides_path = run_dir / "slide_outline.json"
        with open(slides_path, "w") as f:
            json.dump(state.packaged_outputs.slide_outline, f, indent=2, default=str)
        console.print(f"  [green]✓[/green] slide_outline.json")

    # Save agent traces
    traces_path = run_dir / "agent_traces.json"
    with open(traces_path, "w") as f:
        traces = [t.model_dump() for t in state.agent_traces]
        json.dump(traces, f, indent=2, default=str)
    console.print(f"  [green]✓[/green] agent_traces.json")

    console.print(f"\n[bold green]Outputs saved to:[/bold green] {run_dir}")


def run_pipeline_sync(
    idea: str | RawIdea,
    config: PipelineConfig | None = None,
    output_dir: Path | None = None,
    client: Anthropic | None = None,
) -> PipelineState:
    """Synchronous wrapper for run_pipeline.

    Args:
        idea: Raw idea text or RawIdea object
        config: Pipeline configuration
        output_dir: Directory to save outputs (optional)
        client: Anthropic client (optional)

    Returns:
        PipelineState with all artifacts
    """
    return asyncio.run(run_pipeline(idea, config, output_dir, client))
