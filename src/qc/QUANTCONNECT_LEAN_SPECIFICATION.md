---
noteId: "74f4b6b00ae111f19e648d993c6d17ab"
tags: []

---

# QuantConnect Lean Framework Specification

## Code Generation Guide for Successful Trading Strategies

This document provides the complete specification for generating QuantConnect Lean algorithms, including all element details and implementation syntax.

---

## Table of Contents

1. [Algorithm Structure](#1-algorithm-structure)
2. [Universe Selection](#2-universe-selection)
3. [Indicators](#3-indicators)
4. [Alpha Models (Signal Generation)](#4-alpha-models-signal-generation)
5. [Portfolio Construction](#5-portfolio-construction)
6. [Risk Management](#6-risk-management)
7. [Execution Models](#7-execution-models)
8. [Order Management](#8-order-management)
9. [Data Types & Resolution](#9-data-types--resolution)
10. [Scheduled Events](#10-scheduled-events)
11. [Complete Code Templates](#11-complete-code-templates)

---

## 1. Algorithm Structure

### Basic Algorithm Template

```python
from AlgorithmImports import *

class MyAlgorithm(QCAlgorithm):

    def initialize(self):
        """Called once at the start. Setup algorithm parameters."""
        # Required: Set time period
        self.set_start_date(2020, 1, 1)
        self.set_end_date(2023, 12, 31)

        # Required: Set starting capital
        self.set_cash(100000)

        # Optional: Set brokerage model
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)

        # Add securities
        self.add_equity("SPY", Resolution.DAILY)

    def on_data(self, data: Slice):
        """Called on each data update."""
        pass
```

### Framework-Based Algorithm Template

```python
from AlgorithmImports import *

class FrameworkAlgorithm(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2020, 1, 1)
        self.set_end_date(2023, 12, 31)
        self.set_cash(100000)

        # 1. Universe Selection - What to trade
        self.set_universe_selection(ManualUniverseSelectionModel(
            [Symbol.create("SPY", SecurityType.EQUITY, Market.USA)]
        ))

        # 2. Alpha Model - When to trade (signals)
        self.set_alpha(EmaCrossAlphaModel(12, 26, Resolution.DAILY))

        # 3. Portfolio Construction - How much to trade
        self.set_portfolio_construction(EqualWeightingPortfolioConstructionModel())

        # 4. Execution - How to execute orders
        self.set_execution(ImmediateExecutionModel())

        # 5. Risk Management - How to protect capital
        self.set_risk_management(MaximumDrawdownPercentPortfolio(0.05))
```

---

## 2. Universe Selection

### Manual Universe Selection

```python
# Single security
self.add_equity("SPY", Resolution.DAILY)

# Multiple securities
symbols = ["SPY", "QQQ", "IWM", "TLT", "GLD"]
for ticker in symbols:
    self.add_equity(ticker, Resolution.HOUR)

# Framework approach
self.set_universe_selection(ManualUniverseSelectionModel(
    [Symbol.create(t, SecurityType.EQUITY, Market.USA) for t in symbols]
))
```

### Fundamental Universe Selection

```python
class FundamentalUniverseAlgorithm(QCAlgorithm):

    def initialize(self):
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self.coarse_selection, self.fine_selection)

    def coarse_selection(self, coarse):
        """First pass: filter by price and volume."""
        return [x.symbol for x in coarse
                if x.has_fundamental_data
                and x.price > 10
                and x.dollar_volume > 1000000][:100]

    def fine_selection(self, fine):
        """Second pass: filter by fundamentals."""
        return [x.symbol for x in fine
                if x.market_cap > 1e9  # $1B+ market cap
                and x.valuation_ratios.pe_ratio > 0
                and x.valuation_ratios.pe_ratio < 25][:20]
```

### ETF Constituent Universe

```python
def initialize(self):
    spy = self.add_equity("SPY", Resolution.HOUR).symbol

    # Trade SPY constituents
    self.add_universe(self.universe.etf(
        spy,
        self.universe_settings,
        self.filter_constituents
    ))

def filter_constituents(self, constituents):
    """Filter ETF constituents by weight."""
    return [c.symbol for c in constituents if c.weight >= 0.001]
```

### Security Types

```python
# Equities
self.add_equity("SPY", Resolution.MINUTE)

# Crypto
self.add_crypto("BTCUSD", Resolution.HOUR)

# Forex
self.add_forex("EURUSD", Resolution.MINUTE)

# Futures
future = self.add_future(Futures.Indices.SP_500_E_MINI)
future.set_filter(timedelta(0), timedelta(182))

# Options
option = self.add_option("SPY")
option.set_filter(-5, 5, timedelta(30), timedelta(60))
```

---

## 3. Indicators

### Built-in Indicator Helper Methods

```python
# Moving Averages
self.sma(symbol, period, resolution)          # Simple Moving Average
self.ema(symbol, period, resolution)          # Exponential Moving Average
self.dema(symbol, period, resolution)         # Double EMA
self.tema(symbol, period, resolution)         # Triple EMA
self.kama(symbol, period, resolution)         # Kaufman Adaptive MA

# Momentum Indicators
self.rsi(symbol, period, ma_type, resolution) # Relative Strength Index
self.macd(symbol, fast, slow, signal, res)    # MACD
self.stoch(symbol, period, k, d, resolution)  # Stochastic
self.mom(symbol, period, resolution)          # Momentum
self.roc(symbol, period, resolution)          # Rate of Change
self.cci(symbol, period, resolution)          # Commodity Channel Index

# Volatility Indicators
self.atr(symbol, period, ma_type, resolution) # Average True Range
self.bb(symbol, period, k, ma_type, res)      # Bollinger Bands
self.std(symbol, period, resolution)          # Standard Deviation

# Trend Indicators
self.adx(symbol, period, resolution)          # ADX
self.aroon(symbol, period, resolution)        # Aroon
self.psar(symbol, af_start, af_inc, af_max)   # Parabolic SAR

# Volume Indicators
self.obv(symbol, resolution)                  # On-Balance Volume
self.ad(symbol, resolution)                   # Accumulation/Distribution
self.vwap(symbol, resolution)                 # Volume Weighted Average Price
```

### Indicator Usage Example

```python
def initialize(self):
    self.spy = self.add_equity("SPY", Resolution.HOUR).symbol

    # Create indicators
    self.fast_ema = self.ema(self.spy, 12, Resolution.HOUR)
    self.slow_ema = self.ema(self.spy, 26, Resolution.HOUR)
    self.rsi = self.rsi(self.spy, 14, MovingAverageType.WILDERS, Resolution.HOUR)
    self.atr = self.atr(self.spy, 14, MovingAverageType.SIMPLE, Resolution.HOUR)
    self.bb = self.bb(self.spy, 20, 2, MovingAverageType.SIMPLE, Resolution.HOUR)

    # Warmup indicators
    self.set_warm_up(26, Resolution.HOUR)

def on_data(self, data):
    if self.is_warming_up:
        return

    if not self.fast_ema.is_ready:
        return

    # Access indicator values
    fast_val = self.fast_ema.current.value
    slow_val = self.slow_ema.current.value
    rsi_val = self.rsi.current.value
    atr_val = self.atr.current.value

    # Bollinger Band components
    upper_band = self.bb.upper_band.current.value
    middle_band = self.bb.middle_band.current.value
    lower_band = self.bb.lower_band.current.value
```

### Custom Indicator Registration

```python
# Create custom indicator
class MyCustomIndicator(PythonIndicator):
    def __init__(self, name, period):
        self.name = name
        self.period = period
        self.value = 0
        self.queue = deque(maxlen=period)

    def update(self, input):
        self.queue.append(input.close)
        if len(self.queue) == self.period:
            self.value = sum(self.queue) / self.period
            return True
        return False

# Register in algorithm
def initialize(self):
    self.custom = MyCustomIndicator("MyInd", 20)
    self.register_indicator(self.spy, self.custom, Resolution.DAILY)
```

---

## 4. Alpha Models (Signal Generation)

### Built-in Alpha Models

```python
# EMA Crossover
self.set_alpha(EmaCrossAlphaModel(
    fast_period=12,
    slow_period=26,
    resolution=Resolution.DAILY
))

# RSI
self.set_alpha(RsiAlphaModel(
    period=14,
    resolution=Resolution.DAILY
))

# MACD
self.set_alpha(MacdAlphaModel(
    fast_period=12,
    slow_period=26,
    signal_period=9,
    resolution=Resolution.DAILY
))

# Historical Returns (Mean Reversion)
self.set_alpha(HistoricalReturnsAlphaModel(
    lookback=14,
    resolution=Resolution.DAILY
))

# Pairs Trading
self.set_alpha(PearsonCorrelationPairsTradingAlphaModel(
    lookback=21,
    resolution=Resolution.DAILY
))
```

### Custom Alpha Model

```python
class MyAlphaModel(AlphaModel):
    """Custom alpha model with multiple signal confirmations."""

    def __init__(self, fast=12, slow=26, rsi_period=14):
        self.fast = fast
        self.slow = slow
        self.rsi_period = rsi_period
        self.symbol_data = {}

    def update(self, algorithm, data):
        """Generate insights based on signals."""
        insights = []

        for symbol, sd in self.symbol_data.items():
            if not sd.is_ready:
                continue

            # Signal logic
            if sd.fast_ema > sd.slow_ema and sd.rsi < 70:
                # Bullish signal
                insights.append(Insight.price(
                    symbol,
                    timedelta(days=1),    # Prediction horizon
                    InsightDirection.UP,
                    magnitude=0.01,       # Expected 1% move
                    confidence=0.6,       # 60% confidence
                    source_model=self.name
                ))
            elif sd.fast_ema < sd.slow_ema and sd.rsi > 30:
                # Bearish signal
                insights.append(Insight.price(
                    symbol,
                    timedelta(days=1),
                    InsightDirection.DOWN,
                    magnitude=0.01,
                    confidence=0.6
                ))

        return insights

    def on_securities_changed(self, algorithm, changes):
        """Handle universe changes."""
        for security in changes.added_securities:
            symbol = security.symbol
            self.symbol_data[symbol] = SymbolData(algorithm, symbol)

        for security in changes.removed_securities:
            self.symbol_data.pop(security.symbol, None)
```

### Insight Object

```python
# Create price insight
insight = Insight.price(
    symbol,                          # Symbol object
    timedelta(days=1),               # Prediction period
    InsightDirection.UP,             # UP, DOWN, or FLAT
    magnitude=0.02,                  # Expected magnitude (optional)
    confidence=0.75,                 # Confidence level (optional)
    source_model="MyModel",          # Model name (optional)
    weight=1.0                       # Weight for portfolio (optional)
)

# Insight directions
InsightDirection.UP      # Long signal
InsightDirection.DOWN    # Short signal
InsightDirection.FLAT    # Close position
```

---

## 5. Portfolio Construction

### Built-in Portfolio Construction Models

```python
# Equal weighting
self.set_portfolio_construction(EqualWeightingPortfolioConstructionModel())

# Weight by insight magnitude
self.set_portfolio_construction(InsightWeightingPortfolioConstructionModel())

# Weight by confidence
self.set_portfolio_construction(ConfidenceWeightedPortfolioConstructionModel())

# Mean-variance optimization
self.set_portfolio_construction(MeanVarianceOptimizationPortfolioConstructionModel())

# Risk parity
self.set_portfolio_construction(RiskParityPortfolioConstructionModel())

# Mean reversion (OLMAR)
self.set_portfolio_construction(MeanReversionPortfolioConstructionModel())
```

### Custom Portfolio Construction

```python
class VolatilityWeightedPortfolio(PortfolioConstructionModel):
    """Weight positions inversely by volatility."""

    def __init__(self, lookback=20):
        self.lookback = lookback
        self.symbol_volatility = {}

    def determine_target_percent(self, algorithm, insights):
        """Calculate target weights."""
        targets = {}

        # Get active insights
        active = [i for i in insights if i.direction != InsightDirection.FLAT]

        if not active:
            return targets

        # Calculate inverse volatility weights
        total_inv_vol = 0
        for insight in active:
            vol = self.get_volatility(algorithm, insight.symbol)
            if vol > 0:
                self.symbol_volatility[insight.symbol] = 1 / vol
                total_inv_vol += 1 / vol

        # Assign weights
        for insight in active:
            if insight.symbol in self.symbol_volatility:
                weight = self.symbol_volatility[insight.symbol] / total_inv_vol
                direction = 1 if insight.direction == InsightDirection.UP else -1
                targets[insight] = direction * weight

        return targets

    def create_targets(self, algorithm, insights):
        """Create portfolio targets."""
        targets = []
        percents = self.determine_target_percent(algorithm, insights)

        for insight, percent in percents.items():
            targets.append(PortfolioTarget(insight.symbol, percent))

        return targets
```

---

## 6. Risk Management

### Built-in Risk Management Models

```python
# Maximum portfolio drawdown
self.set_risk_management(MaximumDrawdownPercentPortfolio(
    maximum_drawdown_percent=0.05  # 5% max drawdown
))

# Per-security drawdown
self.set_risk_management(MaximumDrawdownPercentPerSecurity(
    maximum_drawdown_percent=0.10
))

# Take profit
self.set_risk_management(MaximumUnrealizedProfitPercentPerSecurity(
    maximum_unrealized_profit_percent=0.10
))

# Trailing stop
self.set_risk_management(TrailingStopRiskManagementModel(
    maximum_drawdown_percent=0.05
))

# Sector exposure limits
self.set_risk_management(MaximumSectorExposureRiskManagementModel(
    maximum_sector_exposure=0.30
))

# Combine multiple risk models
self.set_risk_management(CompositeRiskManagementModel(
    MaximumDrawdownPercentPortfolio(0.10),
    MaximumUnrealizedProfitPercentPerSecurity(0.15),
    TrailingStopRiskManagementModel(0.05)
))
```

### Custom Risk Management

```python
class ATRStopRiskManagement(RiskManagementModel):
    """Dynamic stop-loss based on ATR."""

    def __init__(self, atr_multiplier=2.0):
        self.atr_multiplier = atr_multiplier
        self.atr_indicators = {}
        self.entry_prices = {}
        self.stop_prices = {}

    def manage_risk(self, algorithm, targets):
        """Evaluate risk and generate exit targets."""
        risk_targets = []

        for kvp in algorithm.securities:
            symbol = kvp.key
            security = kvp.value

            if not security.invested:
                self.entry_prices.pop(symbol, None)
                self.stop_prices.pop(symbol, None)
                continue

            holding = algorithm.portfolio[symbol]
            price = security.price

            # Initialize entry tracking
            if symbol not in self.entry_prices:
                self.entry_prices[symbol] = holding.average_price
                atr = self.get_atr(algorithm, symbol)
                if holding.quantity > 0:
                    self.stop_prices[symbol] = price - (atr * self.atr_multiplier)
                else:
                    self.stop_prices[symbol] = price + (atr * self.atr_multiplier)

            # Check stop
            stop = self.stop_prices[symbol]
            if holding.quantity > 0 and price <= stop:
                risk_targets.append(PortfolioTarget(symbol, 0))
            elif holding.quantity < 0 and price >= stop:
                risk_targets.append(PortfolioTarget(symbol, 0))

            # Update trailing stop
            atr = self.get_atr(algorithm, symbol)
            if holding.quantity > 0:
                new_stop = price - (atr * self.atr_multiplier)
                if new_stop > self.stop_prices[symbol]:
                    self.stop_prices[symbol] = new_stop
            else:
                new_stop = price + (atr * self.atr_multiplier)
                if new_stop < self.stop_prices[symbol]:
                    self.stop_prices[symbol] = new_stop

        return risk_targets

    def get_atr(self, algorithm, symbol):
        if symbol not in self.atr_indicators:
            self.atr_indicators[symbol] = algorithm.atr(symbol, 14)
        return self.atr_indicators[symbol].current.value
```

---

## 7. Execution Models

### Built-in Execution Models

```python
# Immediate market orders
self.set_execution(ImmediateExecutionModel())

# VWAP-based execution
self.set_execution(VolumeWeightedAveragePriceExecutionModel())

# Standard deviation targeting
self.set_execution(StandardDeviationExecutionModel(
    period=60,
    deviations=2
))
```

### Custom Execution Model

```python
class SmartExecutionModel(ExecutionModel):
    """Execute orders based on price conditions."""

    def __init__(self, price_impact_pct=0.001):
        self.price_impact = price_impact_pct
        self.targets_collection = PortfolioTargetCollection()

    def execute(self, algorithm, targets):
        """Execute when price is favorable."""
        self.targets_collection.add_range(targets)

        for target in self.targets_collection.order_by_margin_impact(algorithm):
            symbol = target.symbol
            security = algorithm.securities[symbol]

            if not security.has_data:
                continue

            # Calculate order quantity
            quantity = OrderSizing.get_unordered_quantity(algorithm, target)

            if quantity == 0:
                continue

            # Check if price is favorable
            price = security.price
            bid = security.bid_price
            ask = security.ask_price

            if quantity > 0:  # Buying
                # Buy if price is near bid (favorable)
                if price <= bid * (1 + self.price_impact):
                    algorithm.market_order(symbol, quantity)
            else:  # Selling
                # Sell if price is near ask (favorable)
                if price >= ask * (1 - self.price_impact):
                    algorithm.market_order(symbol, quantity)

            self.targets_collection.clear_fulfilled(algorithm)
```

---

## 8. Order Management

### Order Types

```python
# Market orders
self.market_order(symbol, quantity)
self.market_order(symbol, quantity, tag="ENTRY")

# Limit orders
self.limit_order(symbol, quantity, limit_price)

# Stop orders
self.stop_market_order(symbol, quantity, stop_price)

# Stop-limit orders
self.stop_limit_order(symbol, quantity, stop_price, limit_price)

# Bracket orders (entry + stop + take profit)
self.market_order(symbol, 100)
self.stop_market_order(symbol, -100, stop_price)
self.limit_order(symbol, -100, take_profit_price)
```

### Position Sizing

```python
# Set holdings as percentage of portfolio
self.set_holdings(symbol, 0.5)   # 50% of portfolio
self.set_holdings(symbol, -0.3)  # 30% short

# Calculate shares from risk
def calculate_position_size(self, symbol, risk_pct, stop_distance):
    portfolio_value = self.portfolio.total_portfolio_value
    risk_amount = portfolio_value * risk_pct
    shares = int(risk_amount / stop_distance)

    # Apply position limit
    price = self.securities[symbol].price
    max_shares = int(portfolio_value * 0.25 / price)  # 25% max position

    return min(shares, max_shares)
```

### Order Events

```python
def on_order_event(self, order_event):
    """Handle order status changes."""
    if order_event.status == OrderStatus.FILLED:
        self.debug(f"Filled: {order_event.symbol} @ {order_event.fill_price}")
    elif order_event.status == OrderStatus.CANCELED:
        self.debug(f"Canceled: {order_event.symbol}")
    elif order_event.status == OrderStatus.INVALID:
        self.debug(f"Invalid: {order_event.message}")
```

### Portfolio Access

```python
# Portfolio info
self.portfolio.invested                      # Any positions?
self.portfolio.total_portfolio_value         # Total value
self.portfolio.cash                          # Available cash
self.portfolio.total_unrealized_profit       # Unrealized P&L
self.portfolio.total_profit                  # Realized P&L

# Position info
holding = self.portfolio[symbol]
holding.quantity                             # Position size
holding.average_price                        # Entry price
holding.unrealized_profit                    # Position P&L
holding.unrealized_profit_percent            # Position P&L %
holding.absolute_holdings_value              # Position value

# Security info
security = self.securities[symbol]
security.price                               # Last price
security.bid_price                           # Current bid
security.ask_price                           # Current ask
security.volume                              # Current volume
```

---

## 9. Data Types & Resolution

### Resolution Options

```python
Resolution.TICK       # Every trade
Resolution.SECOND     # Second bars
Resolution.MINUTE     # Minute bars
Resolution.HOUR       # Hourly bars
Resolution.DAILY      # Daily bars
```

### Data Normalization

```python
security = self.add_equity("SPY", Resolution.DAILY)
security.set_data_normalization_mode(DataNormalizationMode.ADJUSTED)  # Default
security.set_data_normalization_mode(DataNormalizationMode.RAW)
security.set_data_normalization_mode(DataNormalizationMode.SPLIT_ADJUSTED)
```

### Accessing Data

```python
def on_data(self, data):
    # Check if data exists
    if not data.contains_key(self.spy):
        return

    if not data.bars.contains_key(self.spy):
        return

    # Access bar data
    bar = data.bars[self.spy]
    open_price = bar.open
    high = bar.high
    low = bar.low
    close = bar.close
    volume = bar.volume

    # Alternative access
    if data[self.spy] is not None:
        price = data[self.spy].close
```

### History Requests

```python
# Get historical data
history = self.history(self.spy, 100, Resolution.DAILY)

# Get DataFrame
df = self.history([self.spy], 100, Resolution.DAILY)
closes = df['close'].unstack(level=0)

# Get specific fields
prices = self.history(self.spy, 100, Resolution.DAILY)['close']
```

---

## 10. Scheduled Events

### Time-Based Scheduling

```python
def initialize(self):
    # Daily at market open
    self.schedule.on(
        self.date_rules.every_day(),
        self.time_rules.after_market_open("SPY", 30),  # 30 min after open
        self.rebalance
    )

    # Daily before market close
    self.schedule.on(
        self.date_rules.every_day(),
        self.time_rules.before_market_close("SPY", 30),  # 30 min before close
        self.end_of_day
    )

    # Weekly
    self.schedule.on(
        self.date_rules.every(DayOfWeek.MONDAY),
        self.time_rules.at(10, 0),  # 10:00 AM
        self.weekly_review
    )

    # Monthly
    self.schedule.on(
        self.date_rules.month_start(),
        self.time_rules.after_market_open("SPY"),
        self.monthly_rebalance
    )
```

### Date Rules

```python
self.date_rules.every_day()
self.date_rules.every(DayOfWeek.MONDAY)
self.date_rules.week_start()
self.date_rules.week_end()
self.date_rules.month_start()
self.date_rules.month_end()
self.date_rules.on(year, month, day)
```

### Time Rules

```python
self.time_rules.at(hour, minute)
self.time_rules.after_market_open(symbol, minutes_after)
self.time_rules.before_market_close(symbol, minutes_before)
self.time_rules.every(timedelta(hours=1))
```

---

## 11. Complete Code Templates

### Momentum Strategy Template

```python
from AlgorithmImports import *

class MomentumStrategy(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2020, 1, 1)
        self.set_end_date(2023, 12, 31)
        self.set_cash(100000)

        # Parameters
        self.lookback = 252
        self.num_stocks = 10
        self.rebalance_period = 21  # Monthly

        # Universe
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self.coarse_selection)

        # Track rebalance
        self.last_rebalance = self.start_date
        self.selected_stocks = []

    def coarse_selection(self, coarse):
        if (self.time - self.last_rebalance).days < self.rebalance_period:
            return Universe.UNCHANGED

        # Filter liquid stocks
        filtered = [x for x in coarse
                   if x.has_fundamental_data
                   and x.price > 5
                   and x.dollar_volume > 5000000]

        # Sort by momentum
        sorted_by_momentum = sorted(
            filtered,
            key=lambda x: x.price / x.adjusted_price if x.adjusted_price > 0 else 0,
            reverse=True
        )

        return [x.symbol for x in sorted_by_momentum[:self.num_stocks]]

    def on_securities_changed(self, changes):
        # Liquidate removed
        for security in changes.removed_securities:
            self.liquidate(security.symbol)

        # Equal weight added
        for security in changes.added_securities:
            self.set_holdings(security.symbol, 1.0 / self.num_stocks)

        self.last_rebalance = self.time
```

### Mean Reversion Strategy Template

```python
from AlgorithmImports import *

class MeanReversionStrategy(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2020, 1, 1)
        self.set_end_date(2023, 12, 31)
        self.set_cash(100000)

        self.spy = self.add_equity("SPY", Resolution.HOUR).symbol

        # Bollinger Bands
        self.bb = self.bb(self.spy, 20, 2, MovingAverageType.SIMPLE, Resolution.HOUR)
        self.rsi = self.rsi(self.spy, 14, MovingAverageType.WILDERS, Resolution.HOUR)

        self.set_warm_up(20, Resolution.HOUR)

    def on_data(self, data):
        if self.is_warming_up or not self.bb.is_ready:
            return

        price = self.securities[self.spy].price
        upper = self.bb.upper_band.current.value
        lower = self.bb.lower_band.current.value
        middle = self.bb.middle_band.current.value
        rsi = self.rsi.current.value

        # Long signal: price below lower band + RSI oversold
        if price < lower and rsi < 30 and not self.portfolio[self.spy].is_long:
            self.set_holdings(self.spy, 1.0)

        # Exit: price returns to middle band
        elif self.portfolio[self.spy].is_long and price >= middle:
            self.liquidate(self.spy)

        # Short signal: price above upper band + RSI overbought
        elif price > upper and rsi > 70 and not self.portfolio[self.spy].is_short:
            self.set_holdings(self.spy, -0.5)

        # Exit short: price returns to middle
        elif self.portfolio[self.spy].is_short and price <= middle:
            self.liquidate(self.spy)
```

### Pairs Trading Strategy Template

```python
from AlgorithmImports import *
import numpy as np

class PairsTradingStrategy(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2020, 1, 1)
        self.set_end_date(2023, 12, 31)
        self.set_cash(100000)

        # Cointegrated pair
        self.stock_a = self.add_equity("KO", Resolution.HOUR).symbol
        self.stock_b = self.add_equity("PEP", Resolution.HOUR).symbol

        # Parameters
        self.lookback = 60
        self.entry_z = 2.0
        self.exit_z = 0.5

        # Track spread
        self.spread_history = []
        self.hedge_ratio = 1.0

        self.schedule.on(
            self.date_rules.every_day(),
            self.time_rules.after_market_open("KO", 30),
            self.check_pair
        )

    def check_pair(self):
        history = self.history([self.stock_a, self.stock_b], self.lookback, Resolution.DAILY)

        if history.empty:
            return

        prices_a = history.loc[self.stock_a]['close'].values
        prices_b = history.loc[self.stock_b]['close'].values

        # Calculate hedge ratio via OLS
        self.hedge_ratio = np.cov(prices_a, prices_b)[0, 1] / np.var(prices_b)

        # Calculate spread
        spread = prices_a - self.hedge_ratio * prices_b
        spread_mean = np.mean(spread)
        spread_std = np.std(spread)

        current_spread = self.securities[self.stock_a].price - \
                        self.hedge_ratio * self.securities[self.stock_b].price

        z_score = (current_spread - spread_mean) / spread_std

        # Trading logic
        if z_score > self.entry_z and not self.portfolio.invested:
            # Spread too high: short A, long B
            self.set_holdings(self.stock_a, -0.5)
            self.set_holdings(self.stock_b, 0.5 * self.hedge_ratio)

        elif z_score < -self.entry_z and not self.portfolio.invested:
            # Spread too low: long A, short B
            self.set_holdings(self.stock_a, 0.5)
            self.set_holdings(self.stock_b, -0.5 * self.hedge_ratio)

        elif abs(z_score) < self.exit_z and self.portfolio.invested:
            # Mean reversion complete
            self.liquidate()
```

---

## Key Success Factors

1. **Always use warmup** - Ensure indicators are ready before trading
2. **Check data availability** - Verify data exists before accessing
3. **Use proper position sizing** - Risk-based, not arbitrary amounts
4. **Implement multiple exit rules** - Stop-loss, trailing, time-based, signal reversal
5. **Log important events** - Track entries, exits, and risk events
6. **Handle universe changes** - Clean up when securities are removed
7. **Test with realistic costs** - Include slippage and commissions
8. **Avoid lookahead bias** - Only use data available at decision time

---

## File Locations Reference

```
/Users/nvega/Documents/src/algo/quantconnect/Lean/
├── Algorithm.Python/           # Python examples (435 files)
├── Algorithm.Framework/        # Framework components
│   ├── Alphas/                # Signal generators
│   ├── Portfolio/             # Portfolio construction
│   ├── Risk/                  # Risk management
│   ├── Selection/             # Universe selection
│   └── Execution/             # Order execution
├── Common/                    # Core types and indicators
└── Algorithm.CSharp/          # C# examples (795 files)
```
