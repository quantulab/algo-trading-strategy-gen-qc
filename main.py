#!/usr/bin/env python3
"""Trading Strategy Generator - Multi-agent pipeline for algorithmic trading strategies.

Usage:
    uv run python main.py "Your strategy idea"
    uv run python main.py --interactive
    uv run python main.py "RSI mean reversion on crypto" --framework vectorbt

Examples:
    uv run python main.py "Momentum strategy on crypto using RSI and MACD"
    uv run python main.py "Mean reversion pairs trading on forex majors"
    uv run python main.py "Breakout strategy on equities with volume confirmation"
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

from src.models.schemas import RawIdea, PipelineConfig, AssetClass, Timeframe, StrategyFamily, Depth
from src.pipeline.orchestrator import TradingStrategyOrchestrator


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

    # Strategy options
    parser.add_argument(
        "--asset", "-a",
        choices=["equities", "crypto", "forex", "futures"],
        help="Asset class",
    )
    parser.add_argument(
        "--timeframe", "-t",
        choices=["1m", "5m", "15m", "1h", "4h", "1d"],
        help="Primary timeframe",
    )
    parser.add_argument(
        "--family",
        choices=["momentum", "mean_reversion", "trend_following", "breakout", "stat_arb"],
        help="Strategy family",
    )

    # Framework
    parser.add_argument(
        "--framework",
        choices=["vectorbt", "backtrader", "zipline", "custom"],
        default="vectorbt",
        help="Target backtesting framework (default: vectorbt)",
    )

    # Output
    parser.add_argument("--output", "-o", type=Path, default=Path("./output"), help="Output directory")
    parser.add_argument("--no-save", action="store_true", help="Don't save outputs")

    # Model
    parser.add_argument("--model", "-m", default="claude-sonnet-4-20250514", help="Model to use")
    parser.add_argument("--depth", choices=["quick", "standard", "deep"], default="standard")

    return parser.parse_args()


def get_idea_interactive() -> RawIdea:
    """Get strategy idea interactively."""
    console.print(Panel(
        "[bold]Trading Strategy Generator[/bold]\n\n"
        "I'll help you design and implement an algorithmic trading strategy.\n"
        "Describe your strategy idea - include any indicators, assets, or conditions.",
        title="📈 Welcome",
    ))

    idea_text = Prompt.ask("\n[bold cyan]Your strategy idea[/bold cyan]")

    console.print("\n[dim]Asset classes: equities, crypto, forex, futures[/dim]")
    asset = Prompt.ask("[cyan]Asset class[/cyan]", default="auto")

    console.print("\n[dim]Timeframes: 1m, 5m, 15m, 1h, 4h, 1d[/dim]")
    timeframe = Prompt.ask("[cyan]Primary timeframe[/cyan]", default="auto")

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

    return RawIdea(
        idea_text=idea_text,
        asset_class=asset_class,
        timeframe=tf,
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
        console.print(f"  [green]✓[/green] strategy_spec.json")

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
            console.print(f"  [green]✓[/green] code/README.md")

    console.print(f"\n[bold green]Outputs saved to:[/bold green] {run_dir}")


async def main() -> int:
    """Main entry point."""
    args = parse_args()

    # Get idea
    if args.interactive:
        raw_idea = get_idea_interactive()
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

    # Run pipeline
    try:
        orchestrator = TradingStrategyOrchestrator(config=config)
        state = await orchestrator.run(raw_idea)

        if not args.no_save and state.status == "completed":
            await save_outputs(state, args.output)

        return 0 if state.status == "completed" else 1

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
