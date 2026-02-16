"""Pydantic schemas for algorithmic trading strategy generation pipeline.

These schemas enforce strict typing and validation across the pipeline,
ensuring composability and debugging capability for trading strategies.
"""

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


# =============================================================================
# Trading Domain Enums
# =============================================================================


class AssetClass(str, Enum):
    """Supported asset classes."""
    EQUITIES = "equities"
    CRYPTO = "crypto"
    FOREX = "forex"
    FUTURES = "futures"
    OPTIONS = "options"


class Timeframe(str, Enum):
    """Trading timeframes."""
    TICK = "tick"
    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    M30 = "30m"
    H1 = "1h"
    H4 = "4h"
    D1 = "1d"
    W1 = "1w"
    MN1 = "1M"


class StrategyFamily(str, Enum):
    """Strategy archetype families."""
    MOMENTUM = "momentum"
    MEAN_REVERSION = "mean_reversion"
    TREND_FOLLOWING = "trend_following"
    BREAKOUT = "breakout"
    PAIRS_TRADING = "pairs_trading"
    STAT_ARB = "statistical_arbitrage"
    MARKET_MAKING = "market_making"
    VOLATILITY = "volatility"
    SENTIMENT = "sentiment"
    ML_BASED = "ml_based"
    HYBRID = "hybrid"


class SignalType(str, Enum):
    """Types of trading signals."""
    LONG_ENTRY = "long_entry"
    LONG_EXIT = "long_exit"
    SHORT_ENTRY = "short_entry"
    SHORT_EXIT = "short_exit"
    SCALE_IN = "scale_in"
    SCALE_OUT = "scale_out"


class IndicatorCategory(str, Enum):
    """Categories of technical indicators."""
    TREND = "trend"
    MOMENTUM = "momentum"
    VOLATILITY = "volatility"
    VOLUME = "volume"
    SUPPORT_RESISTANCE = "support_resistance"
    OSCILLATOR = "oscillator"
    CUSTOM = "custom"


class RiskLevel(str, Enum):
    """Risk level classifications."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ConfidenceLevel(str, Enum):
    """Confidence level classifications."""
    VERY_HIGH = "very_high"
    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    VERY_LOW = "very_low"


class Severity(str, Enum):
    """Issue severity levels."""
    CRITICAL = "critical"
    SIGNIFICANT = "significant"
    MINOR = "minor"


class Depth(str, Enum):
    """Analysis depth modes."""
    QUICK = "quick"
    STANDARD = "standard"
    DEEP = "deep"


class MarketRegime(str, Enum):
    """Market regime classifications."""
    TRENDING_UP = "trending_up"
    TRENDING_DOWN = "trending_down"
    RANGING = "ranging"
    HIGH_VOLATILITY = "high_volatility"
    LOW_VOLATILITY = "low_volatility"
    CRISIS = "crisis"


# =============================================================================
# Base Trading Models
# =============================================================================


class Indicator(BaseModel):
    """A technical indicator specification."""
    name: str
    category: IndicatorCategory
    parameters: dict[str, Any] = {}
    description: str | None = None


class TradingSignal(BaseModel):
    """A trading signal definition."""
    signal_id: str
    signal_type: SignalType
    conditions: list[str] = Field(description="List of conditions that must be true")
    indicators_used: list[str] = []
    priority: int = 1
    description: str | None = None


class EntryRule(BaseModel):
    """Entry rule specification."""
    rule_id: str
    direction: str = Field(description="long | short | both")
    conditions: list[str] = []
    indicators: list[str] = []
    confirmation_required: bool = False
    confirmation_timeframe: Timeframe | None = None
    description: str


class ExitRule(BaseModel):
    """Exit rule specification."""
    rule_id: str
    exit_type: str = Field(description="target | stop_loss | trailing | time | signal")
    conditions: list[str] = []
    parameters: dict[str, Any] = {}
    description: str


class PositionSizing(BaseModel):
    """Position sizing rules."""
    method: str = Field(description="fixed | percent_equity | volatility_adjusted | kelly")
    base_size: float | None = None
    max_position_pct: float = Field(default=0.1, description="Max position as % of equity")
    max_total_exposure: float = Field(default=1.0, description="Max total exposure as % of equity")
    parameters: dict[str, Any] = {}


class RiskManagement(BaseModel):
    """Risk management rules."""
    stop_loss_pct: float | None = None
    take_profit_pct: float | None = None
    trailing_stop: dict[str, Any] | None = None
    max_drawdown_pct: float = Field(default=0.2, description="Max allowed drawdown")
    max_daily_loss_pct: float | None = None
    max_correlation: float | None = None
    position_limits: dict[str, Any] = {}


class BacktestMetrics(BaseModel):
    """Backtest performance metrics."""
    total_return: float | None = None
    cagr: float | None = None
    sharpe_ratio: float | None = None
    sortino_ratio: float | None = None
    calmar_ratio: float | None = None
    max_drawdown: float | None = None
    max_drawdown_duration: str | None = None
    win_rate: float | None = None
    profit_factor: float | None = None
    avg_win: float | None = None
    avg_loss: float | None = None
    avg_trade_duration: str | None = None
    num_trades: int | None = None
    exposure_time: float | None = None


# =============================================================================
# TT2 Strategy Models
# =============================================================================


class TT2StrategyCategory(str, Enum):
    """TT2 strategy categories."""
    SHORT = "short"
    LONG = "long"
    FUNDAMENTALS = "fundamentals"


class DilutionRiskLevel(str, Enum):
    """Dilution risk classifications."""
    CRITICAL = "critical"
    VERY_HIGH = "very_high"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"


class TT2Prerequisite(BaseModel):
    """A prerequisite condition for a TT2 strategy."""
    condition: str = Field(description="Condition name (e.g., 'gain_pct_min')")
    value: Any = Field(description="Required value")
    met: bool | None = Field(default=None, description="Whether condition is met")
    notes: str | None = None


class TT2EntryRule(BaseModel):
    """An entry rule from a TT2 strategy."""
    trigger: str = Field(description="Entry trigger condition")
    confirmation: str | None = Field(default=None, description="Required confirmation")
    timing: str | None = Field(default=None, description="Timing guidance")


class TT2ExitRule(BaseModel):
    """An exit rule from a TT2 strategy."""
    exit_type: str = Field(description="stop_loss | profit_target | trailing | time")
    condition: str = Field(description="Exit condition")
    max_loss_pct: float | None = Field(default=None, description="Maximum loss percentage")
    description: str | None = None


class TT2RiskManagement(BaseModel):
    """TT2 risk management rules."""
    golden_rule: str = Field(default="Never add to losing position")
    max_loss_pct: float = Field(default=12.0, description="Maximum loss percentage per trade")
    position_sizing: str = Field(default="chart-point-based")
    stop_placement: str | None = None
    scaling_rules: str | None = None


class TT2StrategyTemplate(BaseModel):
    """A TT2 strategy template loaded from knowledge base."""
    strategy_id: str = Field(description="Unique strategy identifier (e.g., 'tt2-doji-day-one')")
    name: str = Field(description="Human-readable strategy name")
    source: str = Field(default="Trading Tickers 2")
    category: TT2StrategyCategory
    description: str | None = None

    # Strategy conditions
    prerequisites: list[TT2Prerequisite] = []
    entry_rules: list[TT2EntryRule] = []
    exit_rules: list[TT2ExitRule] = []

    # Risk management
    risk_management: TT2RiskManagement = Field(default_factory=TT2RiskManagement)

    # Statistics
    statistics: dict[str, Any] = Field(default_factory=dict)

    # Metadata
    keywords: list[str] = []
    timeframes: list[Timeframe] = []
    ideal_conditions: list[str] = []
    avoid_when: list[str] = []


class TT2StrategyMatch(BaseModel):
    """Result of matching user idea to TT2 strategy."""
    strategy_id: str
    strategy_name: str
    confidence: float = Field(ge=0, le=1)
    match_reasons: list[str] = []
    required_adaptations: list[str] = []
    prerequisite_check: dict[str, list[str]] = Field(
        default_factory=lambda: {"met": [], "not_met": [], "unknown": []}
    )


class DilutionSource(BaseModel):
    """A source of dilution in a company."""
    dilution_type: str = Field(description="ATM | convertible_note | warrant | direct_offering | toxic")
    amount: str | None = None
    status: str = Field(default="unknown", description="active | pending | unknown")
    terms: str | None = Field(default=None, description="Key terms if known")
    impact: str | None = None


class DilutionAnalysis(BaseModel):
    """Output from dilution analysis."""
    overall_risk: DilutionRiskLevel
    risk_score: int = Field(ge=0, le=100, description="Numeric risk score 0-100")
    summary: str = Field(description="One sentence summary")

    # Share count
    current_shares: int | None = None
    potential_dilution_shares: int | None = None
    dilution_percentage: float | None = None

    # Dilution sources
    active_dilution: list[DilutionSource] = []
    convertible_notes: list[DilutionSource] = []
    warrants: DilutionSource | None = None

    # Analysis
    red_flags: list[str] = []
    recent_filings: list[dict[str, str]] = []

    # Recommendations
    recommendation: str = Field(description="Trading recommendation based on dilution")
    long_safe: bool = Field(default=True, description="Safe to hold long positions")
    short_opportunity: bool = Field(default=False, description="Good shorting opportunity")

    analysis_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 1: Strategy Ideation (Input Parsing)
# =============================================================================


class RawIdea(BaseModel):
    """Input to the pipeline - raw trading strategy idea."""
    idea_text: str = Field(description="The raw strategy idea or description")
    asset_class: AssetClass | None = None
    timeframe: Timeframe | None = None
    strategy_family: StrategyFamily | None = None
    constraints: dict[str, Any] | None = None


class ParsedStrategyIdea(BaseModel):
    """Output from Strategy Ideation Agent."""
    idea_core: str = Field(description="Distilled strategy concept")
    strategy_family: StrategyFamily
    strategy_family_confidence: float = Field(ge=0, le=1)

    # Asset and timeframe
    asset_class: AssetClass
    suggested_assets: list[str] = []
    primary_timeframe: Timeframe
    secondary_timeframes: list[Timeframe] = []

    # Strategy characteristics
    trading_style: str = Field(description="intraday | swing | position | scalping")
    direction_bias: str = Field(description="long_only | short_only | long_short")
    expected_trade_frequency: str | None = None

    # Core concept
    core_hypothesis: str
    edge_source: str = Field(description="Where the alpha comes from")
    key_indicators: list[str] = []

    # Constraints
    explicit_constraints: list[dict[str, str]] = []
    inferred_constraints: list[dict[str, Any]] = []

    # Gaps
    clarifying_questions: list[str] = []
    overall_confidence: float = Field(ge=0, le=1)
    can_proceed: bool = True


# =============================================================================
# Stage 2: Market Context
# =============================================================================


class MarketContext(BaseModel):
    """Output from Market Context Agent."""
    # Market regime analysis
    current_regime: MarketRegime
    regime_confidence: float = Field(ge=0, le=1)
    regime_indicators: list[str] = []

    # Asset-specific context
    asset_characteristics: dict[str, Any] = {}
    typical_volatility: str | None = None
    liquidity_profile: str | None = None
    trading_hours: str | None = None
    typical_spreads: str | None = None

    # Historical context
    historical_patterns: list[dict[str, Any]] = []
    seasonality: list[dict[str, str]] = []
    correlation_notes: list[str] = []

    # Data requirements
    data_requirements: list[str] = []
    data_sources: list[str] = []
    lookback_period: str | None = None

    # Execution context
    execution_considerations: list[str] = []
    slippage_estimate: str | None = None
    commission_impact: str | None = None

    context_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 3: Research Agents
# =============================================================================


class MarketResearch(BaseModel):
    """Output from Market Research Agent."""
    # Academic research
    relevant_papers: list[dict[str, str]] = []
    known_anomalies: list[dict[str, str]] = []

    # Historical analysis
    historical_performance: dict[str, Any] | None = None
    regime_performance: list[dict[str, Any]] = []
    drawdown_analysis: dict[str, Any] | None = None

    # Market microstructure
    microstructure_notes: list[str] = []
    order_flow_patterns: list[str] = []

    # Statistical properties
    return_distribution: dict[str, Any] | None = None
    autocorrelation: dict[str, Any] | None = None
    volatility_clustering: dict[str, Any] | None = None

    key_findings: list[dict[str, str]] = []
    research_confidence: float = Field(ge=0, le=1)


class StrategyArchetype(BaseModel):
    """A known strategy archetype/template."""
    archetype_id: str
    name: str
    family: StrategyFamily
    description: str

    typical_indicators: list[str] = []
    typical_timeframes: list[Timeframe] = []
    typical_assets: list[str] = []

    historical_sharpe: str | None = None
    typical_drawdown: str | None = None
    typical_win_rate: str | None = None

    strengths: list[str] = []
    weaknesses: list[str] = []
    regime_suitability: dict[str, str] = {}

    variations: list[str] = []
    academic_references: list[str] = []


class ArchetypeAnalysis(BaseModel):
    """Output from Strategy Archetype Agent."""
    matched_archetypes: list[StrategyArchetype] = []
    primary_archetype: str | None = None
    archetype_confidence: float = Field(ge=0, le=1)

    recommended_variations: list[dict[str, str]] = []
    combination_opportunities: list[dict[str, str]] = []

    key_insights: list[dict[str, str]] = []
    analysis_confidence: float = Field(ge=0, le=1)


class SimilarStrategy(BaseModel):
    """A similar known strategy."""
    strategy_id: str
    name: str
    source: str = Field(description="academic | quantopian | retail | institutional")
    description: str

    reported_performance: dict[str, Any] | None = None
    key_parameters: dict[str, Any] = {}

    what_worked: list[str] = []
    what_failed: list[str] = []
    lessons: list[str] = []


class SimilarStrategiesAnalysis(BaseModel):
    """Output from Similar Strategies Agent."""
    similar_strategies: list[SimilarStrategy] = []

    common_patterns: list[str] = []
    common_pitfalls: list[str] = []
    differentiation_opportunities: list[str] = []

    parameter_ranges: dict[str, dict[str, Any]] = {}
    best_practices: list[str] = []

    analysis_confidence: float = Field(ge=0, le=1)


class FeasibilityAssessment(BaseModel):
    """Output from Feasibility/Risk Agent."""
    overall_feasibility: str = Field(description="feasible | challenging | not_feasible")
    confidence: float = Field(ge=0, le=1)

    # Capital requirements
    min_capital: str | None = None
    recommended_capital: str | None = None
    capital_rationale: str | None = None

    # Execution feasibility
    execution_feasibility: str | None = None
    latency_requirements: str | None = None
    infrastructure_needs: list[str] = []

    # Data requirements
    data_feasibility: str | None = None
    data_costs: str | None = None
    data_gaps: list[str] = []

    # Risk assessment
    estimated_max_drawdown: str | None = None
    estimated_sharpe: str | None = None
    tail_risk_notes: list[str] = []

    # Concerns
    major_concerns: list[str] = []
    minor_concerns: list[str] = []
    showstoppers: list[str] = []

    recommendations: list[str] = []


class ResearchSynthesis(BaseModel):
    """Combined research from all Stage 3 agents."""
    market_research: MarketResearch | None = None
    archetype_analysis: ArchetypeAnalysis | None = None
    similar_strategies: SimilarStrategiesAnalysis | None = None
    feasibility: FeasibilityAssessment | None = None

    key_insights: list[dict[str, str]] = []
    recommended_approach: str | None = None
    critical_success_factors: list[str] = []

    synthesis_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 4: Strategy Variants
# =============================================================================


class StrategyVariant(BaseModel):
    """A strategy variant/option."""
    variant_id: str
    name: str
    description: str

    # Core logic
    strategy_family: StrategyFamily
    core_hypothesis: str
    edge_source: str

    # Indicators and signals
    indicators: list[Indicator] = []
    entry_signals: list[TradingSignal] = []
    exit_signals: list[TradingSignal] = []

    # Rules
    entry_rules: list[EntryRule] = []
    exit_rules: list[ExitRule] = []
    filters: list[str] = []

    # Parameters
    key_parameters: dict[str, Any] = {}
    parameter_ranges: dict[str, dict[str, Any]] = {}

    # Characteristics
    expected_trade_frequency: str | None = None
    expected_holding_period: str | None = None
    estimated_sharpe: str | None = None
    estimated_max_drawdown: str | None = None

    # Risk profile
    risk_level: RiskLevel
    complexity: str = Field(description="simple | moderate | complex")

    # Trade-offs
    strengths: list[str] = []
    weaknesses: list[str] = []
    best_market_conditions: list[str] = []
    worst_market_conditions: list[str] = []


class StrategyVariants(BaseModel):
    """Output from Strategy Variants Generator Agent."""
    variants: list[StrategyVariant] = []

    comparison_dimensions: list[str] = []
    comparison_matrix: list[dict[str, Any]] = []

    generation_rationale: str | None = None
    generation_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 5: Evaluation
# =============================================================================


class VariantEvaluation(BaseModel):
    """Evaluation of a single variant."""
    variant_id: str

    # Expected performance
    expected_metrics: BacktestMetrics | None = None
    confidence_in_metrics: float = Field(ge=0, le=1)

    # Scoring
    scores: dict[str, float] = {}
    total_score: float
    score_rationale: str

    # Analysis
    strengths: list[str] = []
    weaknesses: list[str] = []
    risks: list[str] = []
    opportunities: list[str] = []


class EvaluationResults(BaseModel):
    """Output from Backtest Evaluation Agent."""
    variant_evaluations: list[VariantEvaluation] = []
    ranking: list[str] = []

    # Recommendation
    recommended_variant_id: str | None = None
    recommendation_confidence: float = Field(ge=0, le=1)
    recommendation_rationale: str | None = None

    # Alternatives
    alternative_variants: list[dict[str, str]] = []

    # Ensemble opportunity
    ensemble_recommendation: dict[str, Any] | None = None

    evaluation_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 6: Strategy Specification
# =============================================================================


class StrategySpecification(BaseModel):
    """Complete strategy specification document."""
    # Metadata
    strategy_id: str
    name: str
    version: str = "1.0"
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())

    # Overview
    description: str
    strategy_family: StrategyFamily
    asset_class: AssetClass
    tradeable_assets: list[str] = []
    primary_timeframe: Timeframe
    secondary_timeframes: list[Timeframe] = []

    # Core logic
    core_hypothesis: str
    edge_source: str
    theoretical_basis: str | None = None

    # Indicators
    indicators: list[Indicator] = []
    indicator_calculation_notes: str | None = None

    # Signals and rules
    entry_rules: list[EntryRule] = []
    exit_rules: list[ExitRule] = []
    filters: list[str] = []

    # Position management
    position_sizing: PositionSizing | None = None
    risk_management: RiskManagement | None = None

    # Parameters
    parameters: dict[str, Any] = {}
    parameter_descriptions: dict[str, str] = {}
    optimization_ranges: dict[str, dict[str, Any]] = {}

    # Expected performance
    expected_metrics: BacktestMetrics | None = None

    # Operational
    data_requirements: list[str] = []
    execution_requirements: list[str] = []
    monitoring_requirements: list[str] = []

    # Risk warnings
    known_risks: list[str] = []
    regime_warnings: dict[str, str] = {}

    synthesis_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 7: Implementation Plan
# =============================================================================


class ImplementationTask(BaseModel):
    """An implementation task."""
    task_id: str
    name: str
    description: str
    category: str = Field(description="data | indicator | signal | execution | risk | monitoring")

    dependencies: list[str] = []
    estimated_effort: str | None = None

    code_module: str | None = None
    test_requirements: list[str] = []


class ImplementationPlan(BaseModel):
    """Output from Implementation Plan Agent."""
    # Architecture
    code_architecture: dict[str, Any] = {}
    modules: list[str] = []
    class_structure: dict[str, Any] = {}

    # Tasks
    tasks: list[ImplementationTask] = []
    task_sequence: list[str] = []
    critical_path: list[str] = []

    # Data pipeline
    data_pipeline: dict[str, Any] = {}
    data_sources: list[dict[str, str]] = []

    # Dependencies
    python_dependencies: list[str] = []
    external_services: list[str] = []

    # Testing
    test_plan: dict[str, Any] = {}
    backtest_requirements: list[str] = []

    # Deployment
    deployment_notes: list[str] = []

    plan_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 8: Risk Management
# =============================================================================


class RiskScenario(BaseModel):
    """A risk scenario."""
    scenario_id: str
    name: str
    description: str
    trigger: str

    probability: RiskLevel
    impact: RiskLevel

    mitigation: str
    monitoring: str


class RiskAssessment(BaseModel):
    """Output from Risk Management Agent."""
    # Position-level risks
    position_risks: list[RiskScenario] = []

    # Portfolio-level risks
    portfolio_risks: list[RiskScenario] = []

    # Market risks
    market_risks: list[RiskScenario] = []

    # Operational risks
    operational_risks: list[RiskScenario] = []

    # Risk parameters
    recommended_position_sizing: PositionSizing | None = None
    recommended_risk_management: RiskManagement | None = None

    # Stress testing
    stress_scenarios: list[dict[str, Any]] = []
    stress_test_results: list[dict[str, Any]] = []

    # Kill switches
    kill_switch_conditions: list[str] = []

    # Summary
    overall_risk_rating: RiskLevel
    top_risks: list[str] = []
    critical_mitigations: list[str] = []

    assessment_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 9: Validation
# =============================================================================


class ValidationIssue(BaseModel):
    """A validation issue."""
    issue_id: str
    category: str = Field(description="overfitting | lookahead | survivorship | logic | consistency")
    severity: Severity
    description: str
    location: str
    recommendation: str


class ValidationReport(BaseModel):
    """Output from Strategy Validation Agent."""
    overall_status: str = Field(description="pass | pass_with_warnings | fail")
    validation_score: float = Field(ge=0, le=1)

    # Checks performed
    overfitting_check: dict[str, Any] | None = None
    lookahead_bias_check: dict[str, Any] | None = None
    survivorship_bias_check: dict[str, Any] | None = None
    data_snooping_check: dict[str, Any] | None = None
    logic_consistency_check: dict[str, Any] | None = None
    parameter_sensitivity_check: dict[str, Any] | None = None

    # Issues found
    issues: list[ValidationIssue] = []
    critical_issues: int = 0
    warnings: int = 0

    # Recommendations
    recommendations: list[str] = []
    required_fixes: list[str] = []

    # Walk-forward suggestions
    walk_forward_config: dict[str, Any] | None = None
    out_of_sample_recommendations: list[str] = []


# =============================================================================
# Stage 10: Code Generation
# =============================================================================


class GeneratedCode(BaseModel):
    """Generated code file."""
    filename: str
    language: str = "python"
    content: str
    description: str


class CodeOutput(BaseModel):
    """Output from Code Generation Agent."""
    # Main strategy code
    strategy_code: GeneratedCode | None = None

    # Supporting modules
    indicator_code: GeneratedCode | None = None
    signal_code: GeneratedCode | None = None
    risk_code: GeneratedCode | None = None
    utils_code: GeneratedCode | None = None

    # Backtest code
    backtest_code: GeneratedCode | None = None
    backtest_config: dict[str, Any] = {}

    # Tests
    test_code: GeneratedCode | None = None

    # Documentation
    readme: str | None = None

    # Framework compatibility
    compatible_frameworks: list[str] = []
    framework_notes: dict[str, str] = {}

    # All files
    all_files: list[GeneratedCode] = []

    generation_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Pipeline State
# =============================================================================


class AgentTrace(BaseModel):
    """Trace of an agent execution."""
    agent_name: str
    stage: int
    started_at: str
    completed_at: str | None = None
    duration_seconds: float | None = None
    status: str = "pending"
    error: str | None = None
    input_summary: str | None = None
    output_summary: str | None = None


class PipelineConfig(BaseModel):
    """Configuration for pipeline execution."""
    depth: Depth = Depth.STANDARD
    parallelization: str = "aggressive"

    # Target framework
    target_framework: str = "vectorbt"  # vectorbt | backtrader | zipline | custom
    include_ml: bool = True

    # Model selection
    model: str = "claude-sonnet-4-20250514"

    # Timeouts
    agent_timeout_seconds: int = 300
    total_timeout_seconds: int = 1800

    # Validation
    require_validation_pass: bool = True
    max_validation_retries: int = 2


class PipelineState(BaseModel):
    """Complete state of a pipeline execution."""
    # Identity
    run_id: str
    started_at: str
    completed_at: str | None = None
    status: str = "running"

    # Config
    config: PipelineConfig

    # Input
    raw_idea: RawIdea

    # Stage outputs
    parsed_idea: ParsedStrategyIdea | None = None
    market_context: MarketContext | None = None
    research_synthesis: ResearchSynthesis | None = None
    strategy_variants: StrategyVariants | None = None
    evaluation_results: EvaluationResults | None = None
    strategy_spec: StrategySpecification | None = None
    implementation_plan: ImplementationPlan | None = None
    risk_assessment: RiskAssessment | None = None
    validation_report: ValidationReport | None = None
    code_output: CodeOutput | None = None

    # Traces
    agent_traces: list[AgentTrace] = []

    # Errors
    errors: list[str] = []
    warnings: list[str] = []
