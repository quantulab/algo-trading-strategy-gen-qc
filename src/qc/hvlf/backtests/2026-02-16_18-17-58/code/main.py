"""
HVLF Strategy - Main Entry Point

High Volatility Low Float trading strategy with ML-enhanced signals,
news intelligence, and leading indicator exits.
"""

from AlgorithmImports import *
from datetime import timedelta
from typing import Dict, List, Optional

from config import FeatureFlags
from models.candidate import Candidate
from models.signal import Signal
from models.metrics import MetricsCalculator
from indicators.technical import TechnicalIndicators
from indicators.leading import LeadingIndicators
from screening.screener import HVLFScreener
from signals.generator import SignalGenerator
from risk.manager import RiskManager
from risk.stops import StopManager
from risk.regime import RegimeDetector
from execution.sizing import PositionSizer
from execution.executor import OrderExecutor
from variants.manager import VariantManager
from variants.comparator import VariantComparator


class HVLFStrategy(QCAlgorithm):
    """
    HVLF (High Volatility Low Float) Trading Strategy.

    Features:
    - Multi-scanner candidate screening (11 scanner types)
    - News sentiment analysis and catalyst classification
    - ML-enhanced price direction prediction
    - Leading indicator exits (volume/RSI divergence)
    - Dynamic stop management
    - Multi-variant parallel execution
    """

    def Initialize(self) -> None:
        """Initialize the algorithm with settings and components."""
        # Basic settings
        self.SetStartDate(2020, 1, 1)
        self.SetEndDate(2023, 12, 31)
        self.SetCash(100000)

        # Load feature flags from parameters
        self.flags = FeatureFlags.from_parameters(self)

        # Set brokerage model for realistic simulation
        self.SetBrokerageModel(BrokerageName.InteractiveBrokersBrokerage, AccountType.Margin)

        # Warmup for indicators (30 days)
        self.SetWarmUp(timedelta(days=30))

        # Universe settings
        self.UniverseSettings.Resolution = Resolution.Minute
        self.UniverseSettings.ExtendedMarketHours = False

        # Add universe selection
        self.AddUniverse(self.CoarseSelectionFunction, self.FineSelectionFunction)

        # Add SPY for market hours reference
        self.AddEquity("SPY", Resolution.Minute)

        # Schedule screening every 15 minutes during market hours
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.Every(timedelta(minutes=self.flags.screening_interval_minutes)),
            self.OnScreeningInterval
        )

        # Schedule market open and close handlers
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.AfterMarketOpen("SPY", 30),
            self.OnMarketOpen
        )

        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.BeforeMarketClose("SPY", 10),
            self.OnMarketClose
        )

        # Initialize components
        self._init_components()

        # Tracking
        self._long_candidates: List[Candidate] = []
        self._short_candidates: List[Candidate] = []
        self._pending_signals: List[Signal] = []
        self._daily_halted = False

        self.Debug(
            f"HVLF Strategy initialized: "
            f"news={self.flags.news_enabled}, ml={self.flags.ml_enabled}, "
            f"shorts={self.flags.shorts_enabled}"
        )

    def _init_components(self) -> None:
        """Initialize strategy components."""
        # Technical indicators
        self._technical = TechnicalIndicators(self)

        # Risk manager
        self._risk = RiskManager(self, self.flags)

        # Position sizer
        self._sizer = PositionSizer(self, self.flags, self._risk)

        # Order executor
        self._executor = OrderExecutor(self, self.flags, self._risk, self._sizer)

        # Screener
        self._screener = HVLFScreener(self, self.flags, self._technical)

        # News aggregator (optional)
        self._news = None
        if self.flags.news_enabled:
            try:
                from news.aggregator import NewsAggregator
                self._news = NewsAggregator(self)
            except ImportError:
                self.Debug("News aggregator not available")

        # ML predictor (optional)
        self._ml = None
        if self.flags.ml_enabled:
            try:
                from ml.predictor import MLPredictor
                self._ml = MLPredictor(self, self._technical)
            except ImportError:
                self.Debug("ML predictor not available")

        # Signal generator
        self._signal_gen = SignalGenerator(
            self, self.flags, self._technical, self._ml, self._news
        )

        # Leading indicators (for proactive exits)
        self._leading = None
        if self.flags.leading_indicators_enabled:
            self._leading = LeadingIndicators(self)

        # Stop manager (for dynamic stop/target management)
        self._stops = StopManager(self, self.flags, self._leading)

        # Regime detector (for market adaptation)
        self._regime = RegimeDetector(self)

        # Metrics calculator for performance tracking
        self._metrics = MetricsCalculator(initial_equity=100000.0)

        # Variant manager for multi-variant execution (optional)
        self._variant_manager: Optional[VariantManager] = None
        self._variant_comparator: Optional[VariantComparator] = None

        # Initialize variants if enabled via parameter
        if self.GetParameter("enable_variants", "false").lower() == "true":
            self._init_variants()

    def _init_variants(self) -> None:
        """Initialize variant manager for multi-variant execution."""
        self._variant_manager = VariantManager(self, self.flags)

        # Load variants from config or use defaults
        config_path = self.GetParameter("variant_config", "")
        if config_path:
            count = self._variant_manager.load_variants(config_path)
        else:
            count = self._variant_manager.load_variants()

        self.Debug(f"Loaded {count} strategy variants")

        # Initialize comparator
        self._variant_comparator = VariantComparator(
            self,
            self._variant_manager,
            initial_equity=100000.0,
        )

    def CoarseSelectionFunction(self, coarse: List[CoarseFundamental]) -> List[Symbol]:
        """
        Coarse universe filter for price and volume.

        Filters:
        - Price between $1 and $20
        - Volume > 500K
        - Has fundamental data
        """
        if self.IsWarmingUp:
            return []

        filtered = [
            x.Symbol for x in coarse
            if x.HasFundamentalData
            and 1.0 <= x.Price <= 20.0
            and x.DollarVolume > 500000
        ]

        # Limit to top 500 by dollar volume for efficiency
        filtered = sorted(filtered, key=lambda x: x.ID.ToString())[:500]

        return filtered

    def FineSelectionFunction(self, fine: List[FineFundamental]) -> List[Symbol]:
        """
        Fine universe filter for float estimation.

        Filters:
        - Float < 20M shares (approximated from shares outstanding - institutional holdings)
        """
        if self.IsWarmingUp:
            return []

        candidates = []
        for stock in fine:
            try:
                shares_out = stock.CompanyProfile.SharesOutstanding
                inst_pct = stock.SecurityReference.InstitutionalOwnedSharesPercent or 0
                float_shares = shares_out * (1 - inst_pct)

                if float_shares < 20_000_000:
                    candidates.append(stock.Symbol)
            except Exception:
                continue

        return candidates[:self.flags.max_candidates]

    def OnData(self, data: Slice) -> None:
        """Process incoming data and manage positions."""
        if self.IsWarmingUp:
            return

        if self._daily_halted:
            return

        # Edge case: Check for market halt or no data
        if data is None or len(data.Keys) == 0:
            return

        # Update all open positions with current prices
        self._executor.update_positions()

        # Check stops and targets
        exits_needed = self._executor.check_stops_and_targets()
        for symbol in exits_needed:
            position = self._executor.get_position(symbol)
            if position:
                reason = "Stop hit" if position.is_at_stop else "Target hit"
                self._executor.execute_exit(symbol, reason)

        # Check leading indicators and other exit conditions for open positions
        self._check_exit_conditions(data)

        # Process pending signals
        self._process_pending_signals()

    def _check_exit_conditions(self, data: Slice) -> None:
        """Check leading indicators, ML reversal, and news-based exits."""
        positions = self._executor.get_all_positions()

        for symbol, position in positions.items():
            if not position.is_open:
                continue

            security = self.Securities.get(symbol)
            if security is None:
                continue

            current_price = security.Price

            # Update leading indicators
            if self._leading and self._technical:
                indicators = self._technical.get_indicators(symbol, current_price)
                if indicators:
                    bid = security.BidPrice if security.BidPrice > 0 else current_price
                    ask = security.AskPrice if security.AskPrice > 0 else current_price

                    self._leading.update(
                        symbol,
                        price=current_price,
                        volume=security.Volume,
                        rsi=indicators.rsi_14,
                        bid=bid,
                        ask=ask,
                    )

                    # Check for leading indicator exit warning
                    if self._leading.has_exit_warning(symbol, position.is_long):
                        self._executor.execute_partial_exit(
                            symbol,
                            "Leading indicator warning",
                            fraction=0.5,
                        )
                        continue

            # Check ML reversal prediction
            if self._signal_gen:
                should_exit, prediction = self._signal_gen.check_ml_reversal(
                    symbol,
                    is_long=position.is_long,
                    price=current_price,
                    threshold=self.flags.ml_confidence_threshold,
                )

                if should_exit and prediction:
                    self._executor.exit_on_ml_reversal(
                        symbol,
                        ml_direction=prediction.direction,
                        ml_probability=prediction.probability,
                        threshold=self.flags.ml_confidence_threshold,
                    )
                    continue

            # Check news catalyst exits
            news_summary = None
            if self._news:
                news_summary = self._news.get_summary(symbol)
                if news_summary:
                    result = self._executor.exit_on_news_catalyst(
                        symbol,
                        has_positive_catalyst=news_summary.has_positive_catalyst,
                        has_negative_catalyst=news_summary.has_negative_catalyst,
                    )
                    if result and result.success:
                        continue

            # Dynamic stop management
            if self._stops:
                # Get leading indicator for stop tightening
                leading_ind = None
                if self._leading:
                    leading_ind = self._leading.get_leading_indicators(symbol)

                # Calculate stop update
                stop_update = self._stops.calculate_stop_update(
                    position,
                    current_price,
                    leading=leading_ind,
                    has_positive_catalyst=news_summary.has_positive_catalyst if news_summary else False,
                    has_negative_catalyst=news_summary.has_negative_catalyst if news_summary else False,
                )

                # Apply stop update if needed
                if stop_update.should_update:
                    self._executor.update_stop(symbol, stop_update.new_stop)
                    if stop_update.new_target and stop_update.new_target != position.take_profit_price:
                        position.take_profit_price = stop_update.new_target
                        self.Debug(f"Target updated: {symbol} -> ${stop_update.new_target:.2f}")

    def OnMarketOpen(self) -> None:
        """Handle market open event."""
        self.Debug(f"Market open: {self.Time}")

        # Reset daily tracking
        self._risk.reset_daily_tracking()
        self._daily_halted = False

        # Clear overnight signals
        self._pending_signals.clear()

    def OnScreeningInterval(self) -> None:
        """Run screening cycle every 15 minutes."""
        if self.IsWarmingUp:
            return

        if self._daily_halted:
            return

        # Check daily loss limit
        if self._risk.check_daily_loss_limit():
            self.Debug("Daily loss limit reached - halting trading")
            self._daily_halted = True
            return

        self.Debug(f"Screening cycle: {self.Time}")

        # Detect market regime
        regime_state = self._regime.detect() if self._regime else None
        if regime_state:
            self.Debug(
                f"Market regime: {regime_state.regime.value} "
                f"(VIX: {regime_state.vix_level:.1f}, ADX: {regime_state.adx_strength:.1f})"
            )

            # Check if we should reduce exposure
            if self._regime.should_reduce_exposure():
                self.Debug("High volatility - reducing exposure")

        # Run screening with edge case handling
        try:
            self._long_candidates, self._short_candidates = self._screener.screen()
        except Exception as e:
            self.Debug(f"Screening error: {e}")
            self._long_candidates = []
            self._short_candidates = []
            return

        # Edge case: No candidates found
        if not self._long_candidates and not self._short_candidates:
            self.Debug("No candidates found this cycle")
            return

        # Log screening results
        self.Debug(
            f"Screened: {len(self._long_candidates)} long, "
            f"{len(self._short_candidates)} short candidates"
        )

        # Apply regime-based filtering
        if regime_state and self._regime:
            # Favor longs in uptrend
            if self._regime.should_favor_longs():
                self._short_candidates = self._short_candidates[:2]  # Limit shorts
            # Favor shorts in downtrend
            elif self._regime.should_favor_shorts():
                self._long_candidates = self._long_candidates[:2]  # Limit longs

        # Generate signals for candidates
        long_signals, short_signals = self._signal_gen.generate_for_candidates(
            self._long_candidates, self._short_candidates
        )

        # Queue signals for execution
        self._pending_signals = long_signals + short_signals

        self.Debug(
            f"Generated: {len(long_signals)} long, {len(short_signals)} short signals"
        )

    def _process_pending_signals(self) -> None:
        """Process and execute pending signals."""
        if not self._pending_signals:
            return

        # Sort by confidence (highest first)
        signals = sorted(self._pending_signals, key=lambda s: s.confidence, reverse=True)

        executed = []
        for signal in signals:
            # Check if signal is still valid (not expired)
            if signal.is_expired(self.Time):
                continue

            # Get news catalyst flags
            news_negative = False
            news_positive = False
            if self._news:
                summary = self._news.get_summary(signal.symbol)
                if summary:
                    news_negative = summary.has_negative_catalyst
                    news_positive = summary.has_positive_catalyst

            # Execute entry
            result = self._executor.execute_entry(
                signal,
                news_has_negative_catalyst=news_negative,
                news_has_positive_catalyst=news_positive,
            )

            if result.success:
                executed.append(signal)

                # Stop if we've hit exposure limit
                if not self._risk.can_add_position():
                    break

        # Remove executed signals
        for signal in executed:
            if signal in self._pending_signals:
                self._pending_signals.remove(signal)

    def OnMarketClose(self) -> None:
        """Handle market close event."""
        self.Debug(f"Market close: {self.Time}")

        # Log daily summary
        positions = self._executor.get_all_positions()
        self.Debug(f"End of day: {len(positions)} open positions")

    def OnEndOfAlgorithm(self) -> None:
        """Generate final performance report."""
        self.Debug("HVLF Strategy completed")

        # Add all closed positions to metrics
        closed = self._executor.get_closed_positions()
        for position in closed:
            # Determine signal source based on available components
            signal_source = "technical"
            if self._ml and self.flags.ml_enabled:
                signal_source = "ml_enhanced"
            elif self._news and self.flags.news_enabled:
                signal_source = "news_enhanced"

            self._metrics.add_trade(position, signal_source)

        # Update final equity
        self._metrics.update_equity(self.Portfolio.TotalPortfolioValue)

        # Generate and log comprehensive report
        report = self._metrics.generate_report()
        for line in report.split("\n"):
            self.Debug(line)

        # Log configuration used
        self.Debug("")
        self.Debug("CONFIGURATION")
        self.Debug("-" * 40)
        self.Debug(f"ML Enabled: {self.flags.ml_enabled}")
        self.Debug(f"News Enabled: {self.flags.news_enabled}")
        self.Debug(f"Shorts Enabled: {self.flags.shorts_enabled}")
        self.Debug(f"Max Risk Per Trade: {self.flags.max_risk_per_trade:.1%}")
        self.Debug(f"Max Position Size: {self.flags.max_position_pct:.1%}")
        self.Debug(f"Max Aggregate Exposure: {self.flags.max_aggregate_pct:.1%}")

        # Generate variant comparison report if variants were used
        if self._variant_comparator:
            self.Debug("")
            comparison_report = self._variant_comparator.generate_comparison_report()
            for line in comparison_report.split("\n"):
                self.Debug(line)
