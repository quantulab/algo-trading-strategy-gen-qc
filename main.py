#!/usr/bin/env python3
"""Strategy Generator - Multi-agent pipeline for strategy generation.

Usage:
    uv run python main.py "Your idea here"
    uv run python main.py --file idea.txt
    uv run python main.py --interactive

Examples:
    uv run python main.py "Build a SaaS product for freelance designers"
    uv run python main.py "Growth strategy for a YouTube channel about AI"
    uv run python main.py "Go-to-market strategy for B2B API product"
"""

import argparse
import asyncio
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

from src.models.schemas import RawIdea, PipelineConfig, StrategyType, Depth
from src.pipeline.runner import run_pipeline, save_outputs


console = Console()


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate execution-ready strategies from ideas",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Input options
    input_group = parser.add_mutually_exclusive_group()
    input_group.add_argument(
        "idea",
        nargs="?",
        help="The idea or strategy request",
    )
    input_group.add_argument(
        "--file", "-f",
        type=Path,
        help="Read idea from file",
    )
    input_group.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Interactive mode",
    )

    # Configuration
    parser.add_argument(
        "--type", "-t",
        choices=["product", "go-to-market", "growth", "content", "operational", "business"],
        help="Strategy type (auto-detected if not specified)",
    )
    parser.add_argument(
        "--depth", "-d",
        choices=["quick", "standard", "deep"],
        default="standard",
        help="Analysis depth (default: standard)",
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=Path("./output"),
        help="Output directory (default: ./output)",
    )
    parser.add_argument(
        "--model", "-m",
        default="claude-sonnet-4-20250514",
        help="Model to use (default: claude-sonnet-4-20250514)",
    )
    parser.add_argument(
        "--sequential",
        action="store_true",
        help="Run research agents sequentially instead of in parallel",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Don't save outputs to files",
    )

    return parser.parse_args()


def get_idea_interactive() -> RawIdea:
    """Get idea from interactive prompt."""
    console.print(Panel(
        "[bold]Strategy Generator[/bold]\n\n"
        "I'll help you transform your idea into an execution-ready strategy.\n"
        "Enter your idea below - it can be a sentence, a question, or a brief description.",
        title="🚀 Welcome",
    ))

    # Get idea
    idea_text = Prompt.ask("\n[bold cyan]Your idea[/bold cyan]")

    # Optionally get strategy type
    console.print("\n[dim]Strategy types: product, go-to-market, growth, content, operational, business[/dim]")
    strategy_type_str = Prompt.ask(
        "[cyan]Strategy type[/cyan]",
        default="auto",
    )

    strategy_type = None
    if strategy_type_str != "auto":
        try:
            strategy_type = StrategyType(strategy_type_str)
        except ValueError:
            console.print(f"[yellow]Unknown strategy type '{strategy_type_str}', will auto-detect[/yellow]")

    # Get constraints
    console.print("\n[dim]Optional: Add any constraints (budget, timeline, team size)[/dim]")
    constraints_str = Prompt.ask(
        "[cyan]Constraints[/cyan]",
        default="none",
    )

    constraints = None
    if constraints_str != "none":
        constraints = {"raw": constraints_str}

    return RawIdea(
        idea_text=idea_text,
        strategy_type=strategy_type,
        constraints=constraints,
    )


async def main() -> int:
    """Main entry point."""
    args = parse_args()

    # Get the idea
    if args.interactive:
        raw_idea = get_idea_interactive()
    elif args.file:
        if not args.file.exists():
            console.print(f"[red]Error: File not found: {args.file}[/red]")
            return 1
        idea_text = args.file.read_text().strip()
        raw_idea = RawIdea(idea_text=idea_text)
    elif args.idea:
        raw_idea = RawIdea(idea_text=args.idea)
    else:
        console.print("[red]Error: No idea provided. Use --help for usage.[/red]")
        return 1

    # Set strategy type if provided
    if args.type:
        raw_idea.strategy_type = StrategyType(args.type)

    # Create config
    config = PipelineConfig(
        depth=Depth(args.depth),
        parallelization="sequential" if args.sequential else "aggressive",
        model=args.model,
        output_formats=["markdown", "json", "executive_summary"],
    )

    # Run pipeline
    try:
        state = await run_pipeline(
            idea=raw_idea,
            config=config,
            output_dir=args.output if not args.no_save else None,
        )

        # Print summary
        if state.status == "completed":
            console.print("\n")

            # Show recommendation if available
            if state.evaluation_results and state.evaluation_results.recommendation:
                rec = state.evaluation_results.recommendation
                console.print(Panel(
                    f"[bold green]Recommended Strategy:[/bold green] {rec.primary_option_name}\n\n"
                    f"[dim]Confidence:[/dim] {rec.confidence:.0%}\n\n"
                    f"{rec.rationale[:500]}...",
                    title="📊 Recommendation",
                ))

            # Show validation status
            if state.validation_report:
                status_color = {
                    "pass": "green",
                    "pass_with_issues": "yellow",
                    "fail": "red",
                }.get(state.validation_report.overall_status, "white")

                console.print(Panel(
                    f"[bold {status_color}]Status:[/bold {status_color}] {state.validation_report.overall_status.upper()}\n"
                    f"[dim]Consistency Score:[/dim] {state.validation_report.consistency_score:.0%}\n"
                    f"[dim]Issues:[/dim] {state.validation_report.critical_issues} critical, "
                    f"{state.validation_report.significant_issues} significant, "
                    f"{state.validation_report.minor_issues} minor",
                    title="✅ Validation",
                ))

            return 0
        else:
            console.print(f"[red]Pipeline failed with status: {state.status}[/red]")
            for error in state.errors:
                console.print(f"[red]  - {error}[/red]")
            return 1

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
