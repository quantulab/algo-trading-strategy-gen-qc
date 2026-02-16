"""Pipeline configuration models for modular, plug-and-play architecture.

Supports YAML-driven pipeline configuration with:
- Multiple execution modes (sequential, parallel, conditional, ensemble)
- Pluggable aggregation strategies (merge, synthesis, voting, weighted_voting, select_first)
- Up to 10 nodes per stage
- Runtime condition evaluation for conditional node execution
"""

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class ExecutionMode(str, Enum):
    """How nodes within a stage are executed."""

    SEQUENTIAL = "sequential"  # Nodes run one after another, outputs chained
    PARALLEL = "parallel"  # All nodes run concurrently, outputs collected
    CONDITIONAL = "conditional"  # Nodes run based on runtime conditions
    ENSEMBLE = "ensemble"  # All nodes run, outputs aggregated by voting/synthesis


class AggregationStrategy(str, Enum):
    """How outputs from multiple nodes are combined."""

    MERGE = "merge"  # Combine parallel outputs into dict
    SYNTHESIS = "synthesis"  # Use a synthesis agent to combine
    VOTING = "voting"  # Ensemble decision on a field
    WEIGHTED_VOTING = "weighted_voting"  # Weighted ensemble decision
    SELECT_FIRST = "select_first"  # First matching condition wins


class ConditionOperator(str, Enum):
    """Operators for condition evaluation."""

    EQ = "=="
    NE = "!="
    GT = ">"
    GE = ">="
    LT = "<"
    LE = "<="
    IN = "in"
    NOT_IN = "not_in"
    EXISTS = "exists"
    NOT_EXISTS = "not_exists"
    CONTAINS = "contains"
    MATCHES = "matches"  # Regex match


class NodeCondition(BaseModel):
    """Condition for conditional node execution.

    Example:
        field: "config.check_dilution"
        operator: "=="
        value: true
    """

    field: str = Field(description="Dot-notation path to field (e.g., 'config.check_dilution')")
    operator: ConditionOperator
    value: Any = Field(default=None, description="Value to compare against")


class NodeConfig(BaseModel):
    """Configuration for a single node within a stage.

    Each node represents an agent that processes input and produces output.
    Nodes can be conditionally enabled and have weights for voting.
    """

    node_id: str = Field(description="Unique identifier for this node")
    template: str = Field(description="Name of the agent template file (without .md)")
    enabled: bool = Field(default=True, description="Whether this node is active")
    condition: NodeCondition | None = Field(
        default=None, description="Runtime condition for conditional execution"
    )
    weight: float = Field(
        default=1.0, ge=0.0, le=10.0, description="Weight for voting aggregation"
    )
    timeout_seconds: int = Field(default=300, ge=1, le=3600, description="Node execution timeout")
    model: str | None = Field(default=None, description="Override model for this node")
    max_tokens: int | None = Field(default=None, description="Override max tokens for this node")
    output_field: str | None = Field(
        default=None,
        description="Field name for this node's output in merged results",
    )
    fallback_node: str | None = Field(
        default=None, description="Node ID to use if this node fails"
    )


class AggregationConfig(BaseModel):
    """Configuration for how stage outputs are aggregated."""

    strategy: AggregationStrategy = Field(
        default=AggregationStrategy.MERGE, description="Aggregation strategy to use"
    )
    synthesizer: str | None = Field(
        default=None,
        description="Agent template for synthesis (required if strategy is 'synthesis')",
    )
    voting_field: str | None = Field(
        default=None,
        description="Field to vote on (required if strategy is 'voting' or 'weighted_voting')",
    )
    voting_threshold: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Minimum vote percentage to accept result",
    )
    select_first_priority: list[str] | None = Field(
        default=None,
        description="Node IDs in priority order for select_first strategy",
    )


class JudgeConfig(BaseModel):
    """Configuration for judge-based evaluation of stage outputs."""

    enabled: bool = Field(default=True, description="Enable judge evaluation (default: True)")
    threshold: int = Field(default=75, ge=0, le=100, description="Score threshold to pass (0-100)")
    max_retries: int = Field(default=3, ge=1, le=5, description="Max retry attempts")
    expected_schema: dict[str, Any] | None = Field(
        default=None, description="Expected output schema for validation"
    )


class StageConfig(BaseModel):
    """Configuration for a pipeline stage.

    A stage can contain multiple nodes that execute according to the execution mode.
    """

    stage_id: int = Field(ge=1, le=20, description="Stage number (1-20)")
    name: str = Field(description="Human-readable stage name")
    description: str | None = Field(default=None, description="Stage description")
    execution_mode: ExecutionMode = Field(
        default=ExecutionMode.SEQUENTIAL, description="How nodes are executed"
    )
    aggregation: AggregationConfig = Field(
        default_factory=AggregationConfig, description="Output aggregation configuration"
    )
    nodes: list[NodeConfig] = Field(
        default_factory=list,
        max_length=10,
        description="Nodes in this stage (max 10)",
    )
    output_schema: str | None = Field(
        default=None, description="Pydantic model name for stage output validation"
    )
    required: bool = Field(default=True, description="Whether this stage must succeed")
    skip_condition: NodeCondition | None = Field(
        default=None, description="Condition to skip entire stage"
    )
    retry_count: int = Field(default=0, ge=0, le=3, description="Number of retries on failure")

    # Judge configuration
    judge: JudgeConfig = Field(
        default_factory=JudgeConfig,
        description="Judge evaluation configuration"
    )


class PipelineDefinition(BaseModel):
    """Complete pipeline definition loaded from YAML.

    Defines all stages, their nodes, execution modes, and aggregation strategies.
    """

    name: str = Field(description="Pipeline name")
    version: str = Field(default="1.0", description="Pipeline version")
    description: str | None = Field(default=None, description="Pipeline description")
    stages: list[StageConfig] = Field(
        default_factory=list, description="Pipeline stages in execution order"
    )

    # Global defaults
    default_model: str = Field(
        default="claude-sonnet-4-20250514", description="Default model for all nodes"
    )
    default_max_tokens: int = Field(default=8192, description="Default max tokens for all nodes")
    default_timeout_seconds: int = Field(
        default=300, description="Default timeout for all nodes"
    )

    # Pipeline-level settings
    parallelization: Literal["aggressive", "conservative", "sequential"] = Field(
        default="aggressive", description="Cross-stage parallelization strategy"
    )
    fail_fast: bool = Field(
        default=False, description="Stop pipeline on first stage failure"
    )
    total_timeout_seconds: int = Field(
        default=3600, ge=60, le=7200, description="Total pipeline timeout"
    )

    # Knowledge base integration
    knowledge_base: str | None = Field(
        default=None, description="Path to knowledge base directory"
    )
    enable_tt2_strategies: bool = Field(
        default=True, description="Enable TT2 strategy matching"
    )

    def get_stage(self, stage_id: int) -> StageConfig | None:
        """Get a stage by its ID."""
        for stage in self.stages:
            if stage.stage_id == stage_id:
                return stage
        return None

    def get_enabled_nodes(self, stage_id: int) -> list[NodeConfig]:
        """Get all enabled nodes for a stage."""
        stage = self.get_stage(stage_id)
        if not stage:
            return []
        return [node for node in stage.nodes if node.enabled]


class StageResult(BaseModel):
    """Result from executing a stage."""

    stage_id: int
    stage_name: str
    success: bool
    execution_mode: ExecutionMode
    node_results: dict[str, Any] = Field(
        default_factory=dict, description="Results keyed by node_id"
    )
    aggregated_output: Any = Field(default=None, description="Final aggregated output")
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    duration_seconds: float = 0.0
    nodes_executed: list[str] = Field(default_factory=list)
    nodes_skipped: list[str] = Field(default_factory=list)

    # Judge evaluation fields
    judge_score: int | None = Field(default=None, description="Score from judge evaluation (0-100)")
    judge_passed: bool | None = Field(default=None, description="Whether output passed judge evaluation")
    judge_attempts: int | None = Field(default=None, description="Number of attempts before passing/max")


class NodeResult(BaseModel):
    """Result from executing a single node."""

    node_id: str
    success: bool
    output: Any = None
    error: str | None = None
    duration_seconds: float = 0.0
    model_used: str | None = None
    tokens_used: int | None = None
