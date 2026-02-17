"""
Signal Generator

Generates trading signals by combining technical, news, and ML analysis.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, TYPE_CHECKING
import uuid

from AlgorithmImports import Symbol

from config import FeatureFlags
from models import SignalDirection
from models.candidate import Candidate
from models.indicator import Indicator
from models.news import NewsSummary
from models.prediction import MLPrediction
from models.signal import Signal
from models.scanner import ScannerType
from signals.confluence import ConfluenceScorer

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from indicators.technical import TechnicalIndicators
    from ml.predictor import MLPredictor
    from news.aggregator import NewsAggregator


class SignalGenerator:
    """
    Generates trading signals for HVLF candidates.

    Supports:
    - Long signals from gainer/gap-up scanners
    - Short signals from loser/gap-down scanners
    - Multi-factor confluence scoring
    - Feature flag toggles for news/ML
    """

    # ATR multipliers for stops and targets
    STOP_ATR_MULT_LONG = 2.0
    STOP_ATR_MULT_SHORT = 1.5  # Tighter stops for shorts
    TARGET_ATR_MULT = 3.0

    # Signal expiry duration
    SIGNAL_EXPIRY_MINUTES = 30

    def __init__(
        self,
        algorithm: "QCAlgorithm",
        flags: FeatureFlags,
        technical_indicators: Optional["TechnicalIndicators"] = None,
        ml_predictor: Optional["MLPredictor"] = None,
        news_aggregator: Optional["NewsAggregator"] = None,
    ):
        """
        Initialize the signal generator.

        Args:
            algorithm: The QCAlgorithm instance
            flags: Feature flags configuration
            technical_indicators: Technical indicators manager
            ml_predictor: ML predictor (optional)
            news_aggregator: News aggregator (optional)
        """
        self._algorithm = algorithm
        self._flags = flags
        self._technical = technical_indicators
        self._ml = ml_predictor
        self._news = news_aggregator

        # Confluence scorer with configurable weights
        self._confluence = ConfluenceScorer(
            technical_weight=0.4,
            news_weight=0.3 if flags.news_enabled else 0.0,
            ml_weight=0.3 if flags.ml_enabled else 0.0,
        )

        # Tracking
        self._signals_generated: List[Signal] = []
        self._signal_count = 0

    def set_news_enabled(self, enabled: bool) -> None:
        """Enable/disable news component."""
        self._flags.news_enabled = enabled
        self._update_confluence_weights()

    def set_ml_enabled(self, enabled: bool) -> None:
        """Enable/disable ML component."""
        self._flags.ml_enabled = enabled
        self._update_confluence_weights()

    def _update_confluence_weights(self) -> None:
        """Update confluence weights based on enabled features."""
        news_weight = 0.3 if self._flags.news_enabled else 0.0
        ml_weight = 0.3 if self._flags.ml_enabled else 0.0
        technical_weight = 1.0 - news_weight - ml_weight

        self._confluence = ConfluenceScorer(
            technical_weight=max(0.4, technical_weight),
            news_weight=news_weight,
            ml_weight=ml_weight,
        )

    def generate(self, candidate: Candidate) -> Optional[Signal]:
        """
        Generate trading signal for candidate.

        Args:
            candidate: HVLF candidate

        Returns:
            Signal if actionable, None otherwise
        """
        symbol = candidate.symbol

        # Get technical indicators
        indicators = None
        if self._technical and self._technical.is_ready(symbol):
            indicators = self._technical.get_indicators(symbol, candidate.price)

        # Get news summary
        news = None
        if self._news and self._flags.news_enabled:
            news = self._news.get_summary(symbol)

        # Get ML prediction
        ml_prediction = None
        if self._ml and self._flags.ml_enabled:
            ml_prediction = self._ml.predict(candidate, horizon=60, news=news, indicators=indicators)

        # Calculate confluence score
        direction, confidence, trigger_reasons = self._confluence.score(
            indicators, news, ml_prediction
        )

        # Check if signal is actionable
        if direction == SignalDirection.HOLD:
            return None

        if confidence < 0.5:
            return None

        # Validate direction against scanner type
        validated_direction = self._validate_direction(candidate, direction)
        if validated_direction == SignalDirection.HOLD:
            return None

        # Calculate entry, stop, and target prices
        entry_price = candidate.price
        stop_loss, take_profit = self._calculate_stops(
            entry_price, candidate.atr, validated_direction
        )

        # Build signal
        signal = Signal(
            symbol=symbol,
            direction=validated_direction,
            confidence=confidence,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            technical_score=self._get_technical_score(indicators),
            news_score=news.aggregate_sentiment if news else None,
            ml_probability=ml_prediction.probability if ml_prediction else None,
            ml_direction=ml_prediction.direction if ml_prediction else None,
            generated_at=self._algorithm.Time,
            expiry_at=self._algorithm.Time + timedelta(minutes=self.SIGNAL_EXPIRY_MINUTES),
            trigger_reasons=trigger_reasons,
            signal_id=str(uuid.uuid4())[:8],
        )

        self._log_signal(signal, candidate)
        self._signals_generated.append(signal)
        self._signal_count += 1

        return signal

    def _validate_direction(
        self, candidate: Candidate, proposed_direction: SignalDirection
    ) -> SignalDirection:
        """
        Validate signal direction against scanner type.

        Long signals should come from long scanners.
        Short signals should come from short scanners.
        """
        is_long_scanner = candidate.is_long_candidate
        is_short_scanner = candidate.is_short_candidate

        if proposed_direction == SignalDirection.BUY:
            if is_long_scanner:
                return SignalDirection.BUY
            # If only from short scanners, don't generate long signal
            if is_short_scanner and not is_long_scanner:
                return SignalDirection.HOLD

        elif proposed_direction == SignalDirection.SELL:
            if not self._flags.shorts_enabled:
                return SignalDirection.HOLD
            if is_short_scanner:
                return SignalDirection.SELL
            # If only from long scanners, don't generate short signal
            if is_long_scanner and not is_short_scanner:
                return SignalDirection.HOLD

        return proposed_direction

    def _calculate_stops(
        self,
        entry_price: float,
        atr: float,
        direction: SignalDirection,
    ) -> tuple[float, float]:
        """
        Calculate stop loss and take profit prices.

        Args:
            entry_price: Entry price
            atr: Average True Range
            direction: Signal direction

        Returns:
            Tuple of (stop_loss, take_profit)
        """
        if direction == SignalDirection.BUY:
            stop_loss = entry_price - (atr * self.STOP_ATR_MULT_LONG)
            take_profit = entry_price + (atr * self.TARGET_ATR_MULT)
        else:  # SELL (short)
            stop_loss = entry_price + (atr * self.STOP_ATR_MULT_SHORT)
            take_profit = entry_price - (atr * self.TARGET_ATR_MULT)

        return stop_loss, take_profit

    def _get_technical_score(self, indicators: Optional[Indicator]) -> float:
        """Get technical score from indicators."""
        if not indicators:
            return 0.0

        # Simple composite score
        score = 0.0

        # RSI contribution
        if indicators.rsi_14 < 30:
            score += 0.3
        elif indicators.rsi_14 > 70:
            score -= 0.3

        # MACD contribution
        if indicators.macd_histogram > 0:
            score += 0.3
        else:
            score -= 0.3

        # EMA trend contribution
        if indicators.ema_9 > indicators.ema_21:
            score += 0.2
        else:
            score -= 0.2

        return max(-1.0, min(1.0, score))

    def _log_signal(self, signal: Signal, candidate: Candidate) -> None:
        """Log signal generation."""
        self._algorithm.Debug(
            f"Signal: {signal.direction.value.upper()} {signal.symbol} "
            f"@ {signal.entry_price:.2f} "
            f"(conf: {signal.confidence:.0%}, "
            f"stop: {signal.stop_loss:.2f}, target: {signal.take_profit:.2f}) "
            f"[{', '.join(signal.trigger_reasons[:3])}]"
        )

    def generate_for_candidates(
        self, long_candidates: List[Candidate], short_candidates: List[Candidate]
    ) -> tuple[List[Signal], List[Signal]]:
        """
        Generate signals for all candidates.

        Args:
            long_candidates: Long candidate list
            short_candidates: Short candidate list

        Returns:
            Tuple of (long_signals, short_signals)
        """
        long_signals = []
        short_signals = []

        # Process long candidates
        for candidate in long_candidates:
            signal = self.generate(candidate)
            if signal and signal.is_long:
                long_signals.append(signal)

        # Process short candidates
        if self._flags.shorts_enabled:
            for candidate in short_candidates:
                signal = self.generate(candidate)
                if signal and signal.is_short:
                    short_signals.append(signal)

        # Sort by confidence
        long_signals.sort(key=lambda s: s.confidence, reverse=True)
        short_signals.sort(key=lambda s: s.confidence, reverse=True)

        return long_signals, short_signals

    def get_active_signals(self) -> List[Signal]:
        """Get non-expired signals."""
        current_time = self._algorithm.Time
        return [s for s in self._signals_generated if not s.is_expired(current_time)]

    def check_ml_reversal(
        self,
        symbol: Symbol,
        is_long: bool,
        price: float,
        threshold: float = 0.70,
    ) -> tuple[bool, Optional[MLPrediction]]:
        """
        Check if ML predicts reversal with high confidence.

        Used for proactive exit decisions. Returns True if:
        - Long position and ML predicts down with >= threshold probability
        - Short position and ML predicts up with >= threshold probability

        Args:
            symbol: Symbol to check
            is_long: True if checking for long position
            price: Current price
            threshold: Probability threshold (default 70%)

        Returns:
            Tuple of (should_exit, ml_prediction)
        """
        if not self._ml or not self._flags.ml_enabled:
            return False, None

        # Create minimal candidate for prediction
        from models.candidate import Candidate
        candidate = Candidate(
            symbol=symbol,
            price=price,
            volume=0,
            percent_change=0.0,
            relative_volume=1.0,
            float_shares=0,
            atr=0.0,
            atr_percent=0.0,
        )

        # Get indicators if available
        indicators = None
        if self._technical and self._technical.is_ready(symbol):
            indicators = self._technical.get_indicators(symbol, price)

        # Get news if available
        news = None
        if self._news and self._flags.news_enabled:
            news = self._news.get_summary(symbol)

        # Get ML prediction
        prediction = self._ml.predict(candidate, horizon=60, news=news, indicators=indicators)

        if prediction is None:
            return False, None

        # Check for reversal
        if is_long:
            # Long position - check for bearish prediction
            if prediction.direction == "down" and prediction.probability >= threshold:
                return True, prediction
        else:
            # Short position - check for bullish prediction
            if prediction.direction == "up" and prediction.probability >= threshold:
                return True, prediction

        return False, prediction


__all__ = ["SignalGenerator"]
