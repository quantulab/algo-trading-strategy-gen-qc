#!/usr/bin/env python3
"""Trading Strategy Generator - Multi-agent pipeline for algorithmic trading strategies.

Usage:
    uv run python main.py "Your strategy idea"
    uv run python main.py --interactive
    uv run python main.py "RSI mean reversion on crypto" --framework vectorbt

TT2 Strategy Templates:
    uv run python main.py "MULN showing doji pattern today" --strategy tt2-doji-day-one
    uv run python main.py "Short the bounce on XYZ" --strategy tt2-bounce-short

Examples:
    uv run python main.py "Momentum strategy on crypto using RSI and MACD"
    uv run python main.py "Mean reversion pairs trading on forex majors"
    uv run python main.py "Breakout strategy on equities with volume confirmation"
    uv run python main.py --strategy tt2-frontside-short "Day 2 runner fading"
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from src.models.schemas import (
    AssetClass,
    Depth,
    PipelineConfig,
    RawIdea,
    StrategyFamily,
    Timeframe,
)

console = Console()


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate algorithmic trading strategies from ideas",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Input
    input_group = parser.add_mutually_exclusive_group()
    input_group.add_argument("idea", nargs="?", help="Trading strategy idea")
    input_group.add_argument("--interactive", "-i", action="store_true", help="Interactive mode")
    input_group.add_argument("--file", "-f", type=Path, help="Read idea from file")
    input_group.add_argument(
        "--list-strategies",
        action="store_true",
        help="List available TT2 strategy templates",
    )

    # Strategy options
    parser.add_argument(
        "--asset",
        "-a",
        choices=["equities", "crypto", "forex", "futures"],
        help="Asset class",
    )
    parser.add_argument(
        "--timeframe",
        "-t",
        choices=["1m", "5m", "15m", "1h", "4h", "1d"],
        help="Primary timeframe",
    )
    parser.add_argument(
        "--family",
        choices=["momentum", "mean_reversion", "trend_following", "breakout", "stat_arb"],
        help="Strategy family",
    )

    # TT2 Strategy Template
    parser.add_argument(
        "--strategy",
        "-s",
        help="TT2 strategy template ID (e.g., tt2-doji-day-one, tt2-frontside-short)",
    )

    # Framework
    parser.add_argument(
        "--framework",
        choices=["vectorbt", "backtrader", "zipline", "custom"],
        default="vectorbt",
        help="Target backtesting framework (default: vectorbt)",
    )

    # Pipeline Configuration
    parser.add_argument(
        "--pipeline-config",
        type=Path,
        help="Path to custom pipeline YAML configuration",
    )
    parser.add_argument(
        "--use-v2",
        action="store_true",
        default=True,
        help="Use modular orchestrator v2 (default: True)",
    )
    parser.add_argument(
        "--use-v1",
        action="store_true",
        help="Use original orchestrator v1",
    )

    # Judge Configuration (enabled by default)
    parser.add_argument(
        "--disable-judge",
        action="store_true",
        help="Disable judge evaluation (judge is enabled by default)",
    )
    parser.add_argument(
        "--judge-threshold",
        type=int,
        default=75,
        help="Score threshold for judge to pass (0-100, default: 75)",
    )
    parser.add_argument(
        "--judge-retries",
        type=int,
        default=3,
        help="Max retry attempts for judge failures (default: 3)",
    )

    # Output
    parser.add_argument(
        "--output", "-o", type=Path, default=Path("./output"), help="Output directory"
    )
    parser.add_argument("--no-save", action="store_true", help="Don't save outputs")

    # Model
    parser.add_argument("--model", "-m", default="claude-sonnet-4-20250514", help="Model to use")
    parser.add_argument("--depth", choices=["quick", "standard", "deep"], default="standard")

    return parser.parse_args()


def list_tt2_strategies() -> None:
    """List available strategy templates."""
    from src.knowledge import StrategyKnowledgeBase

    kb = StrategyKnowledgeBase()
    kb.load()

    console.print(
        Panel(
            "[bold]Strategy Templates[/bold]\n\n"
            "Available strategy templates from various sources that can be used\n"
            "with the --strategy flag to guide strategy generation.",
            title="📚 Available Strategies",
        )
    )

    # Helper to print a category table
    def print_category_table(title: str, strategies: list, show_refs: bool = False):
        if not strategies:
            return
        table = Table(title=title, show_header=True)
        table.add_column("Strategy ID", style="cyan")
        table.add_column("Name", style="green")
        if show_refs:
            table.add_column("Source", style="dim")
        table.add_column("Description")

        for s in strategies:
            desc = s.get("description", "")
            desc = desc[:55] + "..." if len(desc) > 55 else desc
            if show_refs:
                refs = s.get("references", {}).get("books", [])
                source = refs[0].get("title", s.get("source", ""))[:20] if refs else s.get("source", "")[:20]
                table.add_row(s["strategy_id"], s["name"], source, desc)
            else:
                table.add_row(s["strategy_id"], s["name"], desc)

        console.print(table)
        console.print()

    # TT2 Strategies
    console.print("[bold yellow]TT2 (Trading Tickers 2)[/bold yellow]")
    shorts = [s for s in kb.get_strategies_by_category("short") if s["strategy_id"].startswith("tt2-")]
    longs = [s for s in kb.get_strategies_by_category("long") if s["strategy_id"].startswith("tt2-")]
    print_category_table("TT2 Short Strategies", shorts)
    print_category_table("TT2 Long Strategies", longs)
    print_category_table("TT2 Fundamentals", kb.get_strategies_by_category("fundamentals"))

    # Low Cap Strategies
    console.print("[bold yellow]Low Cap Strategies (< $300M)[/bold yellow]")
    low_cap = [s for s in kb.get_all_strategies().values() if s["strategy_id"].startswith("low-cap-")]
    print_category_table("Low Cap", low_cap, show_refs=True)

    # Mid Cap Strategies
    console.print("[bold yellow]Mid Cap Strategies ($300M - $10B)[/bold yellow]")
    mid_cap = [s for s in kb.get_all_strategies().values() if s["strategy_id"].startswith("mid-cap-")]
    print_category_table("Mid Cap", mid_cap, show_refs=True)

    # Large Cap Strategies
    console.print("[bold yellow]Large Cap Strategies (> $10B)[/bold yellow]")
    large_cap = [s for s in kb.get_all_strategies().values() if s["strategy_id"].startswith("large-cap-")]
    print_category_table("Large Cap", large_cap, show_refs=True)

    console.print("[dim]Usage: uv run python main.py --strategy <strategy_id> \"your idea\"[/dim]")


def get_idea_interactive() -> tuple[RawIdea, str | None]:
    """Get strategy idea interactively.

    Returns:
        Tuple of (RawIdea, optional strategy template ID)
    """
    console.print(
        Panel(
            "[bold]Trading Strategy Generator v2.0[/bold]\n\n"
            "I'll help you design and implement an algorithmic trading strategy.\n"
            "Describe your strategy idea - include any indicators, assets, or conditions.\n\n"
            "[dim]TT2 Templates: Use --list-strategies to see available templates[/dim]",
            title="📈 Welcome",
        )
    )

    idea_text = Prompt.ask("\n[bold cyan]Your strategy idea[/bold cyan]")

    console.print("\n[dim]Asset classes: equities, crypto, forex, futures[/dim]")
    asset = Prompt.ask("[cyan]Asset class[/cyan]", default="auto")

    console.print("\n[dim]Timeframes: 1m, 5m, 15m, 1h, 4h, 1d[/dim]")
    timeframe = Prompt.ask("[cyan]Primary timeframe[/cyan]", default="auto")

    console.print("\n[dim]TT2 strategy template (or 'auto' for auto-detection)[/dim]")
    strategy = Prompt.ask("[cyan]TT2 Strategy[/cyan]", default="auto")

    asset_class = None
    if asset != "auto":
        try:
            asset_class = AssetClass(asset)
        except ValueError:
            pass

    tf = None
    if timeframe != "auto":
        try:
            tf = Timeframe(timeframe)
        except ValueError:
            pass

    strategy_template = strategy if strategy != "auto" else None

    return (
        RawIdea(
            idea_text=idea_text,
            asset_class=asset_class,
            timeframe=tf,
        ),
        strategy_template,
    )


async def save_outputs(state, output_dir: Path) -> None:
    """Save pipeline outputs."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = output_dir / f"strategy_{timestamp}"
    run_dir.mkdir(parents=True, exist_ok=True)

    console.print(f"\n[dim]Saving outputs to {run_dir}[/dim]")

    # Save state
    with open(run_dir / "pipeline_state.json", "w") as f:
        json.dump(state.model_dump(), f, indent=2, default=str)

    # Save strategy spec
    if state.strategy_spec:
        with open(run_dir / "strategy_spec.json", "w") as f:
            json.dump(state.strategy_spec.model_dump(), f, indent=2, default=str)
        console.print("  [green]✓[/green] strategy_spec.json")

    # Save generated code
    if state.code_output:
        code_dir = run_dir / "code"
        code_dir.mkdir(exist_ok=True)

        for code_file in state.code_output.all_files:
            file_path = code_dir / code_file.filename
            with open(file_path, "w") as f:
                f.write(code_file.content)
            console.print(f"  [green]✓[/green] code/{code_file.filename}")

        if state.code_output.strategy_code:
            with open(code_dir / state.code_output.strategy_code.filename, "w") as f:
                f.write(state.code_output.strategy_code.content)
            console.print(f"  [green]✓[/green] code/{state.code_output.strategy_code.filename}")

        if state.code_output.readme:
            with open(code_dir / "README.md", "w") as f:
                f.write(state.code_output.readme)
            console.print("  [green]✓[/green] code/README.md")

    console.print(f"\n[bold green]Outputs saved to:[/bold green] {run_dir}")


async def main() -> int:
    """Main entry point."""
    args = parse_args()

    # Handle --list-strategies
    if args.list_strategies:
        list_tt2_strategies()
        return 0

    # Get idea
    strategy_template = args.strategy
    if args.interactive:
        raw_idea, interactive_strategy = get_idea_interactive()
        if interactive_strategy:
            strategy_template = interactive_strategy
    elif args.file:
        if not args.file.exists():
            console.print(f"[red]File not found: {args.file}[/red]")
            return 1
        raw_idea = RawIdea(idea_text=args.file.read_text().strip())
    elif args.idea:
        raw_idea = RawIdea(idea_text=args.idea)
    else:
        console.print("[red]No idea provided. Use --help for usage.[/red]")
        return 1

    # Apply CLI options
    if args.asset:
        raw_idea.asset_class = AssetClass(args.asset)
    if args.timeframe:
        raw_idea.timeframe = Timeframe(args.timeframe)
    if args.family:
        raw_idea.strategy_family = StrategyFamily(args.family)

    # Config
    config = PipelineConfig(
        depth=Depth(args.depth),
        target_framework=args.framework,
        model=args.model,
    )

    # Load knowledge base if using TT2 strategies
    knowledge_base = None
    if strategy_template or not args.use_v1:
        from src.knowledge import StrategyKnowledgeBase

        knowledge_base = StrategyKnowledgeBase()
        knowledge_base.load()

        # Validate strategy template if provided
        if strategy_template:
            if not knowledge_base.get_strategy(strategy_template):
                console.print(f"[red]Unknown strategy template: {strategy_template}[/red]")
                console.print("[dim]Use --list-strategies to see available templates[/dim]")
                return 1

            # Show strategy info
            strategy = knowledge_base.get_strategy(strategy_template)
            console.print(
                Panel(
                    f"[bold]{strategy['name']}[/bold]\n\n"
                    f"[dim]Category:[/dim] {strategy['category']}\n"
                    f"[dim]Description:[/dim] {strategy.get('description', 'N/A')[:200]}",
                    title=f"📋 Using TT2 Template: {strategy_template}",
                )
            )

    # Run pipeline
    try:
        # Choose orchestrator version
        if args.use_v1:
            from src.pipeline.orchestrator import TradingStrategyOrchestrator

            orchestrator = TradingStrategyOrchestrator(config=config)
            state = await orchestrator.run(raw_idea)
        else:
            from src.pipeline.orchestrator_v2 import ModularOrchestrator

            orchestrator = ModularOrchestrator(
                config=config,
                pipeline_config_path=args.pipeline_config,
                knowledge_base=knowledge_base,
                enable_judge=not args.disable_judge,  # Enabled by default
                judge_threshold=args.judge_threshold,
                judge_max_retries=args.judge_retries,
            )
            state = await orchestrator.run(raw_idea, strategy_template=strategy_template)

        if not args.no_save and state.status == "completed":
            await save_outputs(state, args.output)

        return 0 if state.status == "completed" else 1

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
