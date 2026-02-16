"""Strategy Knowledge Base loader.

Loads and manages trading strategy templates from YAML files,
with special support for TT2 (Trading Tickers 2) strategies.
"""

from pathlib import Path
from typing import Any

import yaml


class StrategyKnowledgeBase:
    """Loads and manages trading strategy templates from YAML files.

    The knowledge base supports:
    - TT2 strategies (shorts, longs, fundamentals)
    - Risk management rules
    - Strategy matching by category and prerequisites
    """

    def __init__(self, base_path: Path | str | None = None):
        """Initialize the knowledge base.

        Args:
            base_path: Path to the knowledge base directory.
                      Defaults to src/knowledge/strategies.
        """
        if base_path is None:
            base_path = Path(__file__).parent / "strategies"
        elif isinstance(base_path, str):
            base_path = Path(base_path)

        self.base_path = base_path
        self._strategies: dict[str, dict[str, Any]] = {}
        self._index: dict[str, Any] = {}
        self._risk_management: dict[str, Any] = {}
        self._loaded = False

    def load(self) -> None:
        """Load all strategies from the knowledge base."""
        if self._loaded:
            return

        # Load TT2 strategies
        tt2_path = self.base_path / "tt2"
        if tt2_path.exists():
            self._load_tt2_strategies(tt2_path)

        # Load market-cap-based strategies
        for cap_type in ["low-cap", "mid-cap", "large-cap"]:
            cap_path = self.base_path / cap_type
            if cap_path.exists():
                self._load_cap_strategies(cap_path, cap_type)

        # Load category-based strategies (options, systematic, ml-based)
        for category in ["options", "systematic", "ml-based"]:
            category_path = self.base_path / category
            if category_path.exists():
                self._load_category_strategies(category_path, category)

        self._loaded = True

    def _load_category_strategies(self, category_path: Path, category: str) -> None:
        """Load strategies from category-based directories."""
        if not category_path.exists():
            return

        # Load index
        index_path = category_path / "index.yaml"
        if index_path.exists():
            with open(index_path) as f:
                self._index[category] = yaml.safe_load(f) or {}

        # Load all strategy files in directory
        for yaml_file in category_path.glob("*.yaml"):
            if yaml_file.name != "index.yaml":
                self._load_strategy_file(yaml_file)

    def _load_tt2_strategies(self, tt2_path: Path) -> None:
        """Load TT2 strategies from the tt2 directory."""
        # Load index
        index_path = tt2_path / "index.yaml"
        if index_path.exists():
            with open(index_path) as f:
                self._index["tt2"] = yaml.safe_load(f) or {}

        # Load risk management
        risk_path = tt2_path / "risk-management.yaml"
        if risk_path.exists():
            with open(risk_path) as f:
                self._risk_management = yaml.safe_load(f) or {}

        # Load strategies from subdirectories
        for category_dir in ["shorts", "longs", "fundamentals"]:
            category_path = tt2_path / category_dir
            if category_path.exists():
                for yaml_file in category_path.glob("*.yaml"):
                    self._load_strategy_file(yaml_file)

    def _load_cap_strategies(self, cap_path: Path, cap_type: str) -> None:
        """Load strategies from market-cap-based directories."""
        if not cap_path.exists():
            return

        # Load index
        index_path = cap_path / "index.yaml"
        if index_path.exists():
            with open(index_path) as f:
                self._index[cap_type] = yaml.safe_load(f) or {}

        # Load all strategy files in directory
        for yaml_file in cap_path.glob("*.yaml"):
            if yaml_file.name != "index.yaml":
                self._load_strategy_file(yaml_file)

    def _load_strategy_file(self, file_path: Path) -> None:
        """Load a single strategy YAML file."""
        try:
            with open(file_path) as f:
                data = yaml.safe_load(f)
                if data and "strategy_id" in data:
                    self._strategies[data["strategy_id"]] = data
        except Exception as e:
            print(f"Warning: Failed to load strategy from {file_path}: {e}")

    def get_strategy(self, strategy_id: str) -> dict[str, Any] | None:
        """Get a strategy by its ID.

        Args:
            strategy_id: The strategy ID (e.g., 'tt2-doji-day-one')

        Returns:
            Strategy dictionary or None if not found
        """
        self.load()
        return self._strategies.get(strategy_id)

    def get_all_strategies(self) -> dict[str, dict[str, Any]]:
        """Get all loaded strategies.

        Returns:
            Dictionary of all strategies keyed by strategy_id
        """
        self.load()
        return self._strategies.copy()

    def get_strategies_by_category(self, category: str) -> list[dict[str, Any]]:
        """Get all strategies in a category.

        Args:
            category: Category name (e.g., 'short', 'long')

        Returns:
            List of strategies in the category
        """
        self.load()
        return [
            s for s in self._strategies.values()
            if s.get("category") == category
        ]

    def get_risk_management(self) -> dict[str, Any]:
        """Get TT2 risk management rules.

        Returns:
            Risk management rules dictionary
        """
        self.load()
        return self._risk_management.copy()

    def get_index(self) -> dict[str, Any]:
        """Get the strategy index.

        Returns:
            Index dictionary with metadata about available strategies
        """
        self.load()
        return self._index.copy()

    def match_strategy(
        self,
        description: str,
        category: str | None = None,
        prerequisites: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Find strategies matching a description and prerequisites.

        Args:
            description: Text description to match against strategy names/descriptions
            category: Optional category filter ('short', 'long')
            prerequisites: Optional dict of prerequisite conditions to check

        Returns:
            List of matching strategies sorted by relevance
        """
        self.load()
        matches = []
        description_lower = description.lower()

        for strategy in self._strategies.values():
            # Category filter
            if category and strategy.get("category") != category:
                continue

            # Text matching
            name = strategy.get("name", "").lower()
            desc = strategy.get("description", "").lower()
            keywords = [k.lower() for k in strategy.get("keywords", [])]

            score = 0
            if any(word in description_lower for word in name.split()):
                score += 10
            if any(word in description_lower for word in desc.split()):
                score += 5
            if any(kw in description_lower for kw in keywords):
                score += 8

            # Prerequisite matching
            if prerequisites and "prerequisites" in strategy:
                prereq_score = self._score_prerequisites(
                    strategy["prerequisites"], prerequisites
                )
                score += prereq_score

            if score > 0:
                matches.append({"strategy": strategy, "score": score})

        # Sort by score descending
        matches.sort(key=lambda x: x["score"], reverse=True)
        return [m["strategy"] for m in matches]

    def _score_prerequisites(
        self,
        strategy_prereqs: list[dict[str, Any]],
        actual_prereqs: dict[str, Any],
    ) -> int:
        """Score how well actual prerequisites match strategy prerequisites."""
        score = 0
        for prereq in strategy_prereqs:
            for key, expected in prereq.items():
                if key in actual_prereqs:
                    actual = actual_prereqs[key]
                    # Check min/max conditions
                    if key.endswith("_min") and actual >= expected:
                        score += 3
                    elif key.endswith("_max") and actual <= expected:
                        score += 3
                    elif actual == expected:
                        score += 5
        return score

    def get_strategy_summary(self, strategy_id: str) -> str | None:
        """Get a formatted summary of a strategy for prompts.

        Args:
            strategy_id: The strategy ID

        Returns:
            Formatted string summary or None if not found
        """
        strategy = self.get_strategy(strategy_id)
        if not strategy:
            return None

        lines = [
            f"# {strategy.get('name', 'Unknown Strategy')}",
            f"Source: {strategy.get('source', 'Unknown')}",
            f"Category: {strategy.get('category', 'Unknown')}",
            "",
            "## Prerequisites",
        ]

        for prereq in strategy.get("prerequisites", []):
            for key, value in prereq.items():
                lines.append(f"- {key}: {value}")

        lines.extend(["", "## Entry Rules"])
        for rule in strategy.get("entry_rules", []):
            if isinstance(rule, dict):
                lines.append(f"- {rule.get('trigger', str(rule))}")
            else:
                lines.append(f"- {rule}")

        lines.extend(["", "## Exit Rules"])
        for rule in strategy.get("exit_rules", []):
            if isinstance(rule, dict):
                lines.append(f"- {rule.get('type', 'exit')}: {rule.get('condition', str(rule))}")
            else:
                lines.append(f"- {rule}")

        lines.extend(["", "## Risk Management"])
        risk_mgmt = strategy.get("risk_management", {})
        for key, value in risk_mgmt.items():
            lines.append(f"- {key}: {value}")

        if "statistics" in strategy:
            lines.extend(["", "## Historical Statistics"])
            for key, value in strategy["statistics"].items():
                lines.append(f"- {key}: {value}")

        return "\n".join(lines)

    def list_strategy_ids(self) -> list[str]:
        """Get list of all available strategy IDs.

        Returns:
            List of strategy IDs
        """
        self.load()
        return list(self._strategies.keys())
