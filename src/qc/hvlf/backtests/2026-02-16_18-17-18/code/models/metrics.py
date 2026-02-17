"""
Performance Metrics

Calculates and tracks strategy performance metrics.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from models.position import Position


@dataclass
class TradeRecord:
    """Record of a completed trade."""

    symbol: str
    direction: str  # "long" or "short"
    entry_time: datetime
    exit_time: datetime
    entry_price: float
    exit_price: float
    quantity: int
    pnl: float
    pnl_percent: float
    exit_reason: str
    signal_source: str  # "ml", "news", "technical", "combined"
    holding_period_minutes: int

    @property
    def is_winner(self) -> bool:
        """True if trade was profitable."""
        return self.pnl > 0


@dataclass
class PerformanceMetrics:
    """Comprehensive strategy performance metrics."""

    # Basic metrics
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    total_pnl: float = 0.0
    total_pnl_percent: float = 0.0

    # Long/short breakdown
    long_trades: int = 0
    long_pnl: float = 0.0
    long_win_rate: float = 0.0
    short_trades: int = 0
    short_pnl: float = 0.0
    short_win_rate: float = 0.0

    # Risk-adjusted metrics
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    max_drawdown: float = 0.0
    max_drawdown_duration_days: int = 0
    calmar_ratio: float = 0.0

    # Trade quality metrics
    win_rate: float = 0.0
    profit_factor: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    avg_win_loss_ratio: float = 0.0
    largest_win: float = 0.0
    largest_loss: float = 0.0

    # Holding period metrics
    avg_holding_minutes: float = 0.0
    avg_winner_holding_minutes: float = 0.0
    avg_loser_holding_minutes: float = 0.0

    # Feature attribution
    ml_contribution_pct: float = 0.0
    news_contribution_pct: float = 0.0
    technical_contribution_pct: float = 0.0

    # Feature importance ranking
    feature_importance: Dict[str, float] = field(default_factory=dict)

    # Trade records
    trades: List[TradeRecord] = field(default_factory=list)


class MetricsCalculator:
    """Calculates performance metrics from trade history."""

    # Risk-free rate for Sharpe calculation (annualized)
    RISK_FREE_RATE = 0.05  # 5%

    def __init__(self, initial_equity: float = 100000.0):
        """
        Initialize metrics calculator.

        Args:
            initial_equity: Starting portfolio value
        """
        self._initial_equity = initial_equity
        self._equity_curve: List[float] = [initial_equity]
        self._daily_returns: List[float] = []
        self._trade_records: List[TradeRecord] = []

        # Attribution tracking
        self._ml_triggered_pnl = 0.0
        self._news_triggered_pnl = 0.0
        self._technical_triggered_pnl = 0.0

    def add_trade(self, position: Position, signal_source: str = "combined") -> TradeRecord:
        """
        Add completed trade to tracking.

        Args:
            position: Closed position
            signal_source: Source that triggered the trade

        Returns:
            TradeRecord for the trade
        """
        holding_minutes = 0
        if position.entry_time and position.exit_time:
            holding_minutes = int(
                (position.exit_time - position.entry_time).total_seconds() / 60
            )

        record = TradeRecord(
            symbol=str(position.symbol),
            direction="long" if position.is_long else "short",
            entry_time=position.entry_time,
            exit_time=position.exit_time or datetime.now(),
            entry_price=position.entry_price,
            exit_price=position.exit_price or position.current_price,
            quantity=abs(position.quantity),
            pnl=position.realized_pnl,
            pnl_percent=position.realized_pnl_percent,
            exit_reason=position.exit_reason or "unknown",
            signal_source=signal_source,
            holding_period_minutes=holding_minutes,
        )

        self._trade_records.append(record)

        # Track attribution
        if "ml" in signal_source.lower():
            self._ml_triggered_pnl += position.realized_pnl
        elif "news" in signal_source.lower():
            self._news_triggered_pnl += position.realized_pnl
        else:
            self._technical_triggered_pnl += position.realized_pnl

        return record

    def update_equity(self, current_equity: float) -> None:
        """
        Update equity curve for drawdown calculation.

        Args:
            current_equity: Current portfolio value
        """
        if self._equity_curve:
            prev_equity = self._equity_curve[-1]
            if prev_equity > 0:
                daily_return = (current_equity - prev_equity) / prev_equity
                self._daily_returns.append(daily_return)

        self._equity_curve.append(current_equity)

    def calculate(self) -> PerformanceMetrics:
        """
        Calculate all performance metrics.

        Returns:
            PerformanceMetrics with all calculated values
        """
        metrics = PerformanceMetrics()
        metrics.trades = self._trade_records

        if not self._trade_records:
            return metrics

        # Basic metrics
        metrics.total_trades = len(self._trade_records)
        metrics.winning_trades = sum(1 for t in self._trade_records if t.is_winner)
        metrics.losing_trades = metrics.total_trades - metrics.winning_trades
        metrics.total_pnl = sum(t.pnl for t in self._trade_records)

        if self._initial_equity > 0:
            metrics.total_pnl_percent = metrics.total_pnl / self._initial_equity

        # Win rate
        if metrics.total_trades > 0:
            metrics.win_rate = metrics.winning_trades / metrics.total_trades

        # Long/short breakdown
        long_trades = [t for t in self._trade_records if t.direction == "long"]
        short_trades = [t for t in self._trade_records if t.direction == "short"]

        metrics.long_trades = len(long_trades)
        metrics.long_pnl = sum(t.pnl for t in long_trades)
        if long_trades:
            long_wins = sum(1 for t in long_trades if t.is_winner)
            metrics.long_win_rate = long_wins / len(long_trades)

        metrics.short_trades = len(short_trades)
        metrics.short_pnl = sum(t.pnl for t in short_trades)
        if short_trades:
            short_wins = sum(1 for t in short_trades if t.is_winner)
            metrics.short_win_rate = short_wins / len(short_trades)

        # Win/loss metrics
        winners = [t for t in self._trade_records if t.is_winner]
        losers = [t for t in self._trade_records if not t.is_winner]

        if winners:
            metrics.avg_win = sum(t.pnl for t in winners) / len(winners)
            metrics.largest_win = max(t.pnl for t in winners)
            metrics.avg_winner_holding_minutes = (
                sum(t.holding_period_minutes for t in winners) / len(winners)
            )

        if losers:
            metrics.avg_loss = sum(t.pnl for t in losers) / len(losers)
            metrics.largest_loss = min(t.pnl for t in losers)
            metrics.avg_loser_holding_minutes = (
                sum(t.holding_period_minutes for t in losers) / len(losers)
            )

        # Win/loss ratio
        if metrics.avg_loss != 0:
            metrics.avg_win_loss_ratio = abs(metrics.avg_win / metrics.avg_loss)

        # Profit factor
        gross_profit = sum(t.pnl for t in winners) if winners else 0
        gross_loss = abs(sum(t.pnl for t in losers)) if losers else 0
        if gross_loss > 0:
            metrics.profit_factor = gross_profit / gross_loss

        # Holding period
        if self._trade_records:
            metrics.avg_holding_minutes = (
                sum(t.holding_period_minutes for t in self._trade_records)
                / len(self._trade_records)
            )

        # Risk-adjusted metrics
        metrics.sharpe_ratio = self._calculate_sharpe()
        metrics.sortino_ratio = self._calculate_sortino()
        metrics.max_drawdown, metrics.max_drawdown_duration_days = self._calculate_drawdown()

        # Calmar ratio
        if metrics.max_drawdown > 0:
            annualized_return = metrics.total_pnl_percent * 252  # Approx trading days
            metrics.calmar_ratio = annualized_return / metrics.max_drawdown

        # Feature attribution
        total_attr_pnl = abs(self._ml_triggered_pnl) + abs(self._news_triggered_pnl) + abs(self._technical_triggered_pnl)
        if total_attr_pnl > 0:
            metrics.ml_contribution_pct = abs(self._ml_triggered_pnl) / total_attr_pnl
            metrics.news_contribution_pct = abs(self._news_triggered_pnl) / total_attr_pnl
            metrics.technical_contribution_pct = abs(self._technical_triggered_pnl) / total_attr_pnl

        # Feature importance ranking
        metrics.feature_importance = {
            "ml_signals": metrics.ml_contribution_pct,
            "news_sentiment": metrics.news_contribution_pct,
            "technical_indicators": metrics.technical_contribution_pct,
        }

        return metrics

    def _calculate_sharpe(self) -> float:
        """Calculate annualized Sharpe ratio."""
        if len(self._daily_returns) < 2:
            return 0.0

        import statistics

        avg_return = statistics.mean(self._daily_returns)
        std_return = statistics.stdev(self._daily_returns)

        if std_return == 0:
            return 0.0

        # Annualize
        daily_risk_free = self.RISK_FREE_RATE / 252
        excess_return = avg_return - daily_risk_free
        sharpe = (excess_return / std_return) * (252 ** 0.5)

        return sharpe

    def _calculate_sortino(self) -> float:
        """Calculate annualized Sortino ratio."""
        if len(self._daily_returns) < 2:
            return 0.0

        import statistics

        avg_return = statistics.mean(self._daily_returns)
        negative_returns = [r for r in self._daily_returns if r < 0]

        if not negative_returns:
            return float('inf') if avg_return > 0 else 0.0

        downside_std = statistics.stdev(negative_returns) if len(negative_returns) > 1 else abs(negative_returns[0])

        if downside_std == 0:
            return 0.0

        # Annualize
        daily_risk_free = self.RISK_FREE_RATE / 252
        excess_return = avg_return - daily_risk_free
        sortino = (excess_return / downside_std) * (252 ** 0.5)

        return sortino

    def _calculate_drawdown(self) -> tuple[float, int]:
        """
        Calculate maximum drawdown and duration.

        Returns:
            Tuple of (max_drawdown_percent, max_duration_days)
        """
        if len(self._equity_curve) < 2:
            return 0.0, 0

        peak = self._equity_curve[0]
        max_dd = 0.0
        max_dd_duration = 0
        current_dd_start = 0

        for i, equity in enumerate(self._equity_curve):
            if equity > peak:
                peak = equity
                current_dd_start = i
            else:
                dd = (peak - equity) / peak
                if dd > max_dd:
                    max_dd = dd
                    max_dd_duration = i - current_dd_start

        return max_dd, max_dd_duration

    def generate_report(self) -> str:
        """
        Generate human-readable performance report.

        Returns:
            Formatted report string
        """
        metrics = self.calculate()

        report = []
        report.append("=" * 60)
        report.append("HVLF STRATEGY PERFORMANCE REPORT")
        report.append("=" * 60)
        report.append("")

        report.append("SUMMARY")
        report.append("-" * 40)
        report.append(f"Total Trades: {metrics.total_trades}")
        report.append(f"Win Rate: {metrics.win_rate:.1%}")
        report.append(f"Total P&L: ${metrics.total_pnl:,.2f} ({metrics.total_pnl_percent:.1%})")
        report.append(f"Profit Factor: {metrics.profit_factor:.2f}")
        report.append("")

        report.append("RISK-ADJUSTED METRICS")
        report.append("-" * 40)
        report.append(f"Sharpe Ratio: {metrics.sharpe_ratio:.2f}")
        report.append(f"Sortino Ratio: {metrics.sortino_ratio:.2f}")
        report.append(f"Max Drawdown: {metrics.max_drawdown:.1%}")
        report.append(f"Calmar Ratio: {metrics.calmar_ratio:.2f}")
        report.append("")

        report.append("LONG/SHORT BREAKDOWN")
        report.append("-" * 40)
        report.append(f"Long Trades: {metrics.long_trades} (P&L: ${metrics.long_pnl:,.2f}, WR: {metrics.long_win_rate:.1%})")
        report.append(f"Short Trades: {metrics.short_trades} (P&L: ${metrics.short_pnl:,.2f}, WR: {metrics.short_win_rate:.1%})")
        report.append("")

        report.append("TRADE QUALITY")
        report.append("-" * 40)
        report.append(f"Avg Win: ${metrics.avg_win:,.2f}")
        report.append(f"Avg Loss: ${metrics.avg_loss:,.2f}")
        report.append(f"Win/Loss Ratio: {metrics.avg_win_loss_ratio:.2f}")
        report.append(f"Largest Win: ${metrics.largest_win:,.2f}")
        report.append(f"Largest Loss: ${metrics.largest_loss:,.2f}")
        report.append("")

        report.append("FEATURE ATTRIBUTION")
        report.append("-" * 40)
        report.append(f"ML Signals: {metrics.ml_contribution_pct:.1%}")
        report.append(f"News Sentiment: {metrics.news_contribution_pct:.1%}")
        report.append(f"Technical Indicators: {metrics.technical_contribution_pct:.1%}")
        report.append("")

        report.append("=" * 60)

        return "\n".join(report)


__all__ = ["PerformanceMetrics", "MetricsCalculator", "TradeRecord"]
