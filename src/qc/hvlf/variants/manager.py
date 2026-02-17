"""
Variant Manager

Manages multiple strategy variants running in parallel.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, TYPE_CHECKING
import yaml

from AlgorithmImports import Symbol

from config import FeatureFlags
from models.variant import VariantConfig, VariantState, VARIANT_PRESETS
from models.signal import Signal
from models.candidate import Candidate

if TYPE_CHECKING:
    from AlgorithmImports import QCAlgorithm
    from signals.generator import SignalGenerator
    from screening.screener import HVLFScreener


class VariantManager:
    """
    Manages multiple strategy variants for parallel execution.

    Responsibilities:
    - Load variant configurations from YAML
    - Maintain isolated state per variant
    - Execute variants with variant-specific settings
    - Track per-variant performance
    """

    def __init__(
        self,
        algorithm: "QCAlgorithm",
        base_flags: FeatureFlags,
    ):
        """
        Initialize variant manager.

        Args:
            algorithm: The QCAlgorithm instance
            base_flags: Base feature flags (can be overridden per variant)
        """
        self._algorithm = algorithm
        self._base_flags = base_flags

        # Variant storage
        self._configs: Dict[str, VariantConfig] = {}
        self._states: Dict[str, VariantState] = {}

        # Execution tracking
        self._active_variants: List[str] = []
        self._total_exposure: float = 0.0

    def load_variants(self, config_path: Optional[str] = None) -> int:
        """
        Load variant configurations.

        Args:
            config_path: Path to YAML config (uses presets if None)

        Returns:
            Number of variants loaded
        """
        if config_path:
            return self._load_from_yaml(config_path)
        else:
            return self._load_default_variants()

    def _load_from_yaml(self, config_path: str) -> int:
        """Load variants from YAML file."""
        try:
            # In QC environment, read from ObjectStore
            if self._algorithm.ObjectStore.ContainsKey(config_path):
                yaml_content = self._algorithm.ObjectStore.Read(config_path)
                config = yaml.safe_load(yaml_content)
            else:
                self._algorithm.Debug(f"Variant config not found: {config_path}")
                return self._load_default_variants()

            variants_config = config.get("variants", [])

            for v in variants_config:
                variant = VariantConfig(
                    variant_id=v.get("id", f"variant_{len(self._configs)}"),
                    name=v.get("name", "Unnamed"),
                    description=v.get("description", ""),
                    ml_enabled=v.get("ml_enabled", True),
                    news_enabled=v.get("news_enabled", True),
                    shorts_enabled=v.get("shorts_enabled", True),
                    technical_weight=v.get("technical_weight", 0.4),
                    news_weight=v.get("news_weight", 0.3),
                    ml_weight=v.get("ml_weight", 0.3),
                    scanner_types=v.get("scanner_types", []),
                    long_bias=v.get("long_bias", 0.0),
                    max_risk_per_trade=v.get("max_risk_per_trade", 0.02),
                    max_position_pct=v.get("max_position_pct", 0.10),
                    max_exposure_pct=v.get("max_exposure_pct", 0.50),
                )

                self.add_variant(variant)

            return len(self._configs)

        except Exception as e:
            self._algorithm.Debug(f"Error loading variant config: {e}")
            return self._load_default_variants()

    def _load_default_variants(self) -> int:
        """Load default preset variants."""
        # Add three default variants for comparison
        self.add_variant(VariantConfig.technical_only("v1_technical"))
        self.add_variant(VariantConfig.ml_enhanced("v2_ml"))
        self.add_variant(VariantConfig.full_ensemble("v3_full"))

        return len(self._configs)

    def add_variant(self, config: VariantConfig) -> None:
        """
        Add a variant to management.

        Args:
            config: Variant configuration
        """
        self._configs[config.variant_id] = config
        self._states[config.variant_id] = VariantState(
            config=config,
            start_time=self._algorithm.Time,
        )
        self._active_variants.append(config.variant_id)

        self._algorithm.Debug(f"Added variant: {config.variant_id} ({config.name})")

    def add_preset(self, preset_name: str) -> Optional[VariantConfig]:
        """
        Add a variant from presets.

        Args:
            preset_name: Name of preset (e.g., "technical-only")

        Returns:
            VariantConfig if found, None otherwise
        """
        if preset_name in VARIANT_PRESETS:
            config = VARIANT_PRESETS[preset_name]
            self.add_variant(config)
            return config
        return None

    def get_variant_config(self, variant_id: str) -> Optional[VariantConfig]:
        """Get variant configuration."""
        return self._configs.get(variant_id)

    def get_variant_state(self, variant_id: str) -> Optional[VariantState]:
        """Get variant state."""
        return self._states.get(variant_id)

    def get_all_variants(self) -> List[str]:
        """Get all variant IDs."""
        return list(self._configs.keys())

    def get_active_variants(self) -> List[str]:
        """Get active variant IDs."""
        return self._active_variants.copy()

    def execute_all_variants(
        self,
        long_candidates: List[Candidate],
        short_candidates: List[Candidate],
        signal_generator: "SignalGenerator",
    ) -> Dict[str, List[Signal]]:
        """
        Execute signal generation for all variants.

        Each variant generates signals based on its configuration.

        Args:
            long_candidates: Long candidate list
            short_candidates: Short candidate list
            signal_generator: Signal generator instance

        Returns:
            Dict of variant_id -> signals
        """
        results: Dict[str, List[Signal]] = {}

        for variant_id in self._active_variants:
            config = self._configs[variant_id]
            state = self._states[variant_id]

            # Apply variant-specific settings to signal generator
            self._apply_variant_settings(signal_generator, config)

            # Filter candidates by variant's long bias
            filtered_long = long_candidates.copy()
            filtered_short = short_candidates.copy()

            if config.long_bias > 0.5:
                # Strong long bias - reduce shorts
                filtered_short = short_candidates[:max(1, len(short_candidates) // 3)]
            elif config.long_bias < -0.5:
                # Strong short bias - reduce longs
                filtered_long = long_candidates[:max(1, len(long_candidates) // 3)]

            if not config.shorts_enabled:
                filtered_short = []

            # Generate signals
            long_signals, short_signals = signal_generator.generate_for_candidates(
                filtered_long, filtered_short
            )

            # Tag signals with variant ID
            all_signals = long_signals + short_signals
            for signal in all_signals:
                signal.signal_id = f"{variant_id}_{signal.signal_id}"

            results[variant_id] = all_signals

        return results

    def _apply_variant_settings(
        self,
        signal_generator: "SignalGenerator",
        config: VariantConfig,
    ) -> None:
        """Apply variant-specific settings to signal generator."""
        signal_generator.set_ml_enabled(config.ml_enabled)
        signal_generator.set_news_enabled(config.news_enabled)

    def record_trade(
        self,
        variant_id: str,
        symbol: Symbol,
        entry_price: float,
        quantity: int,
        stop_price: float,
        signal_id: str,
    ) -> None:
        """Record a trade entry for a variant."""
        if variant_id not in self._states:
            return

        from models.position import Position

        state = self._states[variant_id]
        position = Position(
            symbol=symbol,
            quantity=quantity,
            entry_price=entry_price,
            entry_time=self._algorithm.Time,
            current_price=entry_price,
            stop_price=stop_price,
            signal_id=signal_id,
            variant_id=variant_id,
        )

        state.add_position(position)
        self._update_total_exposure()

    def record_exit(
        self,
        variant_id: str,
        symbol: str,
        exit_price: float,
        reason: str,
    ) -> None:
        """Record a trade exit for a variant."""
        if variant_id not in self._states:
            return

        state = self._states[variant_id]
        state.close_position(symbol, exit_price, self._algorithm.Time, reason)
        self._update_total_exposure()

    def _update_total_exposure(self) -> None:
        """Update total exposure across all variants."""
        self._total_exposure = sum(
            state.current_exposure for state in self._states.values()
        )

    def get_total_exposure(self) -> float:
        """Get total exposure across all variants."""
        return self._total_exposure

    def can_add_exposure(self, max_exposure: float = 0.50) -> bool:
        """Check if more exposure can be added."""
        portfolio_value = self._algorithm.Portfolio.TotalPortfolioValue
        if portfolio_value <= 0:
            return False

        exposure_pct = self._total_exposure / portfolio_value
        return exposure_pct < max_exposure

    def get_variant_summary(self) -> Dict[str, Dict]:
        """Get summary stats for all variants."""
        summary = {}

        for variant_id, state in self._states.items():
            config = self._configs[variant_id]
            summary[variant_id] = {
                "name": config.name,
                "trades": state.trade_count,
                "wins": state.win_count,
                "win_rate": f"{state.win_rate:.1%}",
                "pnl": f"${state.total_pnl:,.2f}",
                "open_positions": state.open_position_count,
                "exposure": f"${state.current_exposure:,.2f}",
            }

        return summary


__all__ = ["VariantManager"]
