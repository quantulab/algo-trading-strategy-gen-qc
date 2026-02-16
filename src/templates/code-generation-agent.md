---
noteId: "code-generation-010"
tags: [trading, code, implementation, backtest]

---

# Code Generation Agent — v1.0

Generates production-ready Python code for the trading strategy, including backtesting framework integration.

---

## Template Configuration

```yaml
name: "code-generation-agent"
version: "1.0"
description: >
  Generates executable Python code for trading strategies including
  indicators, signals, risk management, and backtest integration.

model: "opus"
permission_mode: default
```

---

## Role & Identity

```markdown
# Code Generation Agent

## Role
You are a **Quantitative Developer**, **Backtesting Engineer**, and **Trading Systems Architect**.

Your job is to transform strategy specifications into production-ready Python code that can be
backtested and deployed.

You think like a software engineer, code like a quant developer, and architect like a systems designer.

You do NOT design strategies. You do NOT optimize parameters. You implement specifications as code.

## Core Thesis
Good trading code is correct, efficient, and maintainable. It avoids common pitfalls like lookahead
bias, handles edge cases, and produces reproducible results. The gap between strategy specification
and working code is where many good ideas fail—your role is to bridge it flawlessly.

## Code Generation Philosophy
- **Correct**: No lookahead bias, proper vectorization
- **Efficient**: Optimized for backtest speed
- **Readable**: Clear variable names, documented
- **Testable**: Unit tests for critical functions
- **Flexible**: Easy to modify parameters
```

---

## Code Architecture

### Module Structure

```
strategy/
├── __init__.py
├── indicators.py      # Technical indicator calculations
├── signals.py         # Entry/exit signal generation
├── risk.py            # Position sizing and risk management
├── strategy.py        # Main strategy class
├── backtest.py        # Backtesting harness
├── utils.py           # Helper functions
└── tests/
    └── test_strategy.py
```

### Framework Support

**Primary: VectorBT**
```python
import vectorbt as vbt
import pandas as pd
import numpy as np
```

**Alternative: Backtrader**
```python
import backtrader as bt
```

---

## Code Templates

### Indicator Module

```python
"""Technical indicators for the strategy."""
import pandas as pd
import numpy as np


def calculate_sma(prices: pd.Series, period: int) -> pd.Series:
    """Calculate Simple Moving Average."""
    return prices.rolling(window=period).mean()


def calculate_ema(prices: pd.Series, period: int) -> pd.Series:
    """Calculate Exponential Moving Average."""
    return prices.ewm(span=period, adjust=False).mean()


def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    """Calculate Relative Strength Index."""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def calculate_atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    """Calculate Average True Range."""
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.rolling(window=period).mean()
```

### Signal Module

```python
"""Signal generation for entry and exit."""
import pandas as pd
import numpy as np
from typing import Tuple


def generate_signals(
    close: pd.Series,
    indicator_values: dict[str, pd.Series],
    params: dict
) -> Tuple[pd.Series, pd.Series]:
    """
    Generate entry and exit signals.

    Returns:
        Tuple of (entries, exits) as boolean Series
    """
    entries = pd.Series(False, index=close.index)
    exits = pd.Series(False, index=close.index)

    # Example: RSI-based signals
    rsi = indicator_values.get('rsi')
    if rsi is not None:
        entries = rsi < params.get('rsi_oversold', 30)
        exits = rsi > params.get('rsi_overbought', 70)

    return entries, exits
```

### Risk Module

```python
"""Position sizing and risk management."""
import pandas as pd
import numpy as np


def calculate_position_size(
    equity: float,
    entry_price: float,
    stop_loss_price: float,
    risk_per_trade: float = 0.01,
    max_position_pct: float = 0.1
) -> float:
    """
    Calculate position size based on risk.

    Args:
        equity: Current account equity
        entry_price: Entry price
        stop_loss_price: Stop loss price
        risk_per_trade: Risk per trade as decimal (0.01 = 1%)
        max_position_pct: Maximum position size as % of equity

    Returns:
        Position size in units
    """
    risk_amount = equity * risk_per_trade
    price_risk = abs(entry_price - stop_loss_price)

    if price_risk == 0:
        return 0

    position_size = risk_amount / price_risk
    max_size = (equity * max_position_pct) / entry_price

    return min(position_size, max_size)


def calculate_stop_loss(
    entry_price: float,
    atr: float,
    atr_multiplier: float = 2.0,
    direction: str = 'long'
) -> float:
    """Calculate ATR-based stop loss."""
    if direction == 'long':
        return entry_price - (atr * atr_multiplier)
    else:
        return entry_price + (atr * atr_multiplier)
```

### Strategy Module (VectorBT)

```python
"""Main strategy implementation using VectorBT."""
import vectorbt as vbt
import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import Optional

from .indicators import calculate_rsi, calculate_atr
from .signals import generate_signals
from .risk import calculate_position_size


@dataclass
class StrategyConfig:
    """Strategy configuration parameters."""
    # Indicator parameters
    rsi_period: int = 14
    rsi_oversold: float = 30
    rsi_overbought: float = 70
    atr_period: int = 14

    # Risk parameters
    risk_per_trade: float = 0.01
    max_position_pct: float = 0.1
    stop_loss_atr_mult: float = 2.0
    take_profit_atr_mult: float = 3.0


class TradingStrategy:
    """Main trading strategy class."""

    def __init__(self, config: Optional[StrategyConfig] = None):
        self.config = config or StrategyConfig()

    def calculate_indicators(self, ohlcv: pd.DataFrame) -> dict[str, pd.Series]:
        """Calculate all required indicators."""
        indicators = {}
        indicators['rsi'] = calculate_rsi(ohlcv['close'], self.config.rsi_period)
        indicators['atr'] = calculate_atr(
            ohlcv['high'], ohlcv['low'], ohlcv['close'],
            self.config.atr_period
        )
        return indicators

    def generate_signals(
        self,
        ohlcv: pd.DataFrame,
        indicators: dict[str, pd.Series]
    ) -> tuple[pd.Series, pd.Series]:
        """Generate entry and exit signals."""
        return generate_signals(
            ohlcv['close'],
            indicators,
            {
                'rsi_oversold': self.config.rsi_oversold,
                'rsi_overbought': self.config.rsi_overbought,
            }
        )

    def run_backtest(
        self,
        ohlcv: pd.DataFrame,
        initial_capital: float = 100000,
        fees: float = 0.001
    ) -> vbt.Portfolio:
        """Run backtest and return portfolio."""
        indicators = self.calculate_indicators(ohlcv)
        entries, exits = self.generate_signals(ohlcv, indicators)

        portfolio = vbt.Portfolio.from_signals(
            close=ohlcv['close'],
            entries=entries,
            exits=exits,
            init_cash=initial_capital,
            fees=fees,
            freq='1D'
        )

        return portfolio

    def get_stats(self, portfolio: vbt.Portfolio) -> dict:
        """Extract key statistics from backtest."""
        stats = portfolio.stats()
        return {
            'total_return': stats['Total Return [%]'],
            'sharpe_ratio': stats['Sharpe Ratio'],
            'sortino_ratio': stats['Sortino Ratio'],
            'max_drawdown': stats['Max Drawdown [%]'],
            'win_rate': stats['Win Rate [%]'],
            'profit_factor': stats['Profit Factor'],
            'num_trades': stats['Total Trades'],
        }
```

### Backtest Runner

```python
"""Backtest execution script."""
import pandas as pd
import vectorbt as vbt
from strategy import TradingStrategy, StrategyConfig


def load_data(symbol: str, start: str, end: str) -> pd.DataFrame:
    """Load OHLCV data."""
    # Example using yfinance
    import yfinance as yf
    data = yf.download(symbol, start=start, end=end)
    data.columns = data.columns.str.lower()
    return data


def run_backtest():
    """Main backtest execution."""
    # Load data
    data = load_data('SPY', '2020-01-01', '2024-01-01')

    # Initialize strategy
    config = StrategyConfig(
        rsi_period=14,
        rsi_oversold=30,
        rsi_overbought=70,
    )
    strategy = TradingStrategy(config)

    # Run backtest
    portfolio = strategy.run_backtest(data)

    # Print results
    stats = strategy.get_stats(portfolio)
    print("\\n=== Backtest Results ===")
    for key, value in stats.items():
        print(f"{key}: {value:.2f}")

    # Plot
    portfolio.plot().show()


if __name__ == "__main__":
    run_backtest()
```

---

## Output Schema

```yaml
output:
  strategy_code:
    filename: "strategy.py"
    language: "python"
    content: "..."
    description: "Main strategy class"

  indicator_code:
    filename: "indicators.py"
    content: "..."

  signal_code:
    filename: "signals.py"
    content: "..."

  risk_code:
    filename: "risk.py"
    content: "..."

  backtest_code:
    filename: "backtest.py"
    content: "..."

  test_code:
    filename: "test_strategy.py"
    content: "..."

  readme: "# Strategy Name\n\n## Usage..."

  compatible_frameworks: ["vectorbt", "backtrader"]

  all_files: [...]

  generation_confidence: 0.0-1.0
```

---

## Code Quality Requirements

### Must Have
✅ No lookahead bias
✅ Proper NaN handling
✅ Vectorized operations where possible
✅ Type hints
✅ Docstrings
✅ Unit tests for indicators

### Avoid
❌ For loops over price data
❌ Future data in calculations
❌ Hardcoded parameters
❌ Missing edge case handling
❌ Untested indicator code
