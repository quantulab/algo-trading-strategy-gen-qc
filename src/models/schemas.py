"""Pydantic schemas for all agent I/O contracts.

These schemas enforce strict typing and validation across the pipeline,
ensuring composability and debugging capability.
"""

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


# =============================================================================
# Enums
# =============================================================================


class StrategyType(str, Enum):
    """Types of strategies the pipeline can generate."""
    PRODUCT = "product"
    GO_TO_MARKET = "go-to-market"
    GROWTH = "growth"
    CONTENT = "content"
    OPERATIONAL = "operational"
    BUSINESS = "business"
    COMPETITIVE = "competitive"


class Intent(str, Enum):
    """User intent categories."""
    LAUNCH_NEW_PRODUCT = "launch_new_product"
    GROW_EXISTING_PRODUCT = "grow_existing_product"
    ENTER_NEW_MARKET = "enter_new_market"
    OPTIMIZE_OPERATIONS = "optimize_operations"
    INCREASE_REVENUE = "increase_revenue"
    REDUCE_COSTS = "reduce_costs"
    BUILD_AUDIENCE = "build_audience"
    PIVOT_STRATEGY = "pivot_strategy"
    COMPETITIVE_RESPONSE = "competitive_response"


class ConfidenceLevel(str, Enum):
    """Confidence level classifications."""
    VERY_HIGH = "very_high"  # 0.9-1.0
    HIGH = "high"            # 0.7-0.9
    MODERATE = "moderate"    # 0.5-0.7
    LOW = "low"              # 0.3-0.5
    VERY_LOW = "very_low"    # <0.3


class RiskLevel(str, Enum):
    """Risk level classifications."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Severity(str, Enum):
    """Issue severity levels."""
    CRITICAL = "critical"
    SIGNIFICANT = "significant"
    MINOR = "minor"


class Depth(str, Enum):
    """Analysis depth modes."""
    QUICK = "quick"      # ~2500 tokens
    STANDARD = "standard"  # ~6000 tokens
    DEEP = "deep"        # ~12000+ tokens


# =============================================================================
# Base Models
# =============================================================================


class ConfidenceScore(BaseModel):
    """A score with confidence rating."""
    value: float = Field(ge=0, le=1)
    level: ConfidenceLevel | None = None
    rationale: str | None = None


class EntityExtraction(BaseModel):
    """An extracted entity with source tracking."""
    value: str
    source: str = Field(description="explicit | inferred | unknown")
    confidence: float = Field(ge=0, le=1)


class Risk(BaseModel):
    """A risk with assessment."""
    risk_id: str
    description: str
    category: str
    likelihood: RiskLevel
    impact: RiskLevel
    risk_score: int | None = None
    early_warning: str | None = None
    mitigation: str | None = None
    contingency: str | None = None
    owner: str | None = None


class Metric(BaseModel):
    """A success metric."""
    name: str
    target: str
    timeframe: str | None = None
    measurement_method: str | None = None
    current_value: str | None = None


class Milestone(BaseModel):
    """A project milestone."""
    milestone_id: str
    name: str
    date: str
    deliverables: list[str] = []
    success_criteria: list[str] = []
    owner: str | None = None


# =============================================================================
# Stage 1: Idea Normalization
# =============================================================================


class RawIdea(BaseModel):
    """Input to the pipeline - raw idea from user."""
    idea_text: str = Field(description="The raw idea or strategy request")
    strategy_type: StrategyType | None = None
    constraints: dict[str, Any] | None = None
    context: dict[str, Any] | None = None


class NormalizedBrief(BaseModel):
    """Output from Idea Normalization Agent."""
    idea_core: str = Field(description="One-sentence distillation")
    intent: Intent
    intent_confidence: float = Field(ge=0, le=1)
    strategy_type: StrategyType

    # Extracted entities
    entities: dict[str, EntityExtraction] = Field(
        description="domain, sub_domain, target_audience, value_proposition, geography, business_model"
    )

    # Constraints
    explicit_constraints: list[dict[str, str]] = []
    inferred_constraints: list[dict[str, Any]] = []

    # Gaps and questions
    critical_ambiguities: list[dict[str, str]] = []
    optional_ambiguities: list[dict[str, str]] = []
    clarifying_questions: list[str] = []

    # Meta
    overall_confidence: float = Field(ge=0, le=1)
    can_proceed: bool = True


# =============================================================================
# Stage 2: Context Enrichment
# =============================================================================


class Goal(BaseModel):
    """A strategic goal."""
    statement: str
    metric: str | None = None
    target: str | None = None
    source: str = "inferred"
    confidence: float = Field(ge=0, le=1, default=0.7)


class Constraint(BaseModel):
    """A constraint with details."""
    name: str
    value: str
    hard_limit: bool = False
    flexibility: str = "some"
    source: str = "inferred"
    confidence: float = Field(ge=0, le=1, default=0.7)


class Assumption(BaseModel):
    """An assumption with risk assessment."""
    assumption_id: str
    statement: str
    category: str
    criticality: Severity
    justification: str
    confidence: float = Field(ge=0, le=1)
    risk_if_wrong: str


class RequirementsContext(BaseModel):
    """Output from Context Enrichment Agent."""
    # Goals
    primary_goal: Goal
    secondary_goals: list[Goal] = []
    anti_goals: list[str] = []

    # Constraints
    budget: Constraint | None = None
    timeline: Constraint | None = None
    team: dict[str, Any] | None = None
    technical: dict[str, Any] | None = None
    market: dict[str, Any] | None = None

    # Success criteria
    success_criteria: list[Metric] = []

    # Assumptions
    assumptions: list[Assumption] = []
    high_risk_assumptions: list[str] = []

    # Open questions
    blocking_questions: list[dict[str, str]] = []
    non_blocking_questions: list[dict[str, str]] = []

    # Meta
    enrichment_confidence: float = Field(ge=0, le=1)
    recommended_depth: Depth = Depth.STANDARD


# =============================================================================
# Stage 3: Research Agents
# =============================================================================


class MarketStructure(BaseModel):
    """Market structure analysis."""
    market_size: dict[str, str] | None = None  # TAM, SAM, SOM
    growth_rate: str | None = None
    structure_type: str | None = None  # fragmented, consolidated, oligopoly
    maturity_stage: str | None = None  # emerging, growth, mature, declining
    entry_barriers: list[str] = []


class Trend(BaseModel):
    """A market or domain trend."""
    trend: str
    category: str
    direction: str  # accelerating, stable, decelerating
    impact: RiskLevel
    timeframe: str
    evidence: str
    confidence: float = Field(ge=0, le=1)


class Playbook(BaseModel):
    """A strategic playbook."""
    name: str
    description: str
    when_to_use: list[str] = []
    when_to_avoid: list[str] = []
    success_examples: list[str] = []
    failure_examples: list[str] = []


class Pitfall(BaseModel):
    """A common pitfall."""
    pitfall: str
    description: str
    frequency: str  # common, occasional, rare
    severity: Severity
    avoidance: str
    warning_signs: list[str] = []


class DomainIntelligence(BaseModel):
    """Output from Domain Research Agent."""
    market_structure: MarketStructure | None = None
    key_players: list[dict[str, Any]] = []
    value_chain: dict[str, Any] | None = None
    trends: list[Trend] = []
    benchmarks: list[dict[str, Any]] = []
    playbooks: list[Playbook] = []
    pitfalls: list[Pitfall] = []

    key_findings: list[dict[str, str]] = []
    research_confidence: float = Field(ge=0, le=1)


class Persona(BaseModel):
    """A customer persona."""
    persona_id: str
    name: str  # Archetype name

    # JTBD
    functional_jobs: list[str] = []
    emotional_jobs: list[str] = []
    social_jobs: list[str] = []

    # Pains and gains
    pains: list[dict[str, Any]] = []
    gains: list[dict[str, Any]] = []

    # Triggers and objections
    triggers: list[dict[str, str]] = []
    objections: list[dict[str, str]] = []

    # Buying behavior
    decision_style: str | None = None
    research_depth: str | None = None
    decision_timeline: str | None = None

    # Engagement
    preferred_channels: list[str] = []
    content_preferences: list[str] = []


class AudienceIntelligence(BaseModel):
    """Output from Audience & Persona Agent."""
    personas: list[Persona] = []

    # Prioritization
    primary_persona: str | None = None
    secondary_personas: list[str] = []

    # Common patterns
    common_jobs: list[str] = []
    common_pains: list[str] = []
    common_objections: list[dict[str, str]] = []

    key_insights: list[dict[str, str]] = []
    research_confidence: float = Field(ge=0, le=1)


class Competitor(BaseModel):
    """A competitor analysis."""
    competitor_id: str
    name: str
    competitor_type: str  # incumbent, challenger, disruptor, niche

    positioning: dict[str, str] | None = None
    strategy: dict[str, str] | None = None
    strengths: list[dict[str, str]] = []
    weaknesses: list[dict[str, str]] = []
    recent_moves: list[dict[str, str]] = []

    threat_level: RiskLevel = RiskLevel.MEDIUM


class Analogue(BaseModel):
    """An analogue from another market."""
    analogue_id: str
    name: str
    source_market: str
    pattern: str
    applicability: str
    lessons_to_steal: list[str] = []
    lessons_to_avoid: list[str] = []
    confidence: float = Field(ge=0, le=1)


class CompetitiveIntelligence(BaseModel):
    """Output from Competitor & Analogue Agent."""
    direct_competitors: list[Competitor] = []
    indirect_competitors: list[Competitor] = []
    potential_entrants: list[dict[str, str]] = []

    analogues: list[Analogue] = []

    competitive_patterns: dict[str, list[dict[str, Any]]] = {}
    positioning_map: dict[str, Any] | None = None
    white_spaces: list[str] = []

    differentiation_opportunities: list[dict[str, str]] = []
    competitive_threats: list[dict[str, str]] = []

    key_findings: list[dict[str, str]] = []
    research_confidence: float = Field(ge=0, le=1)


class FeasibilityAssessment(BaseModel):
    """Output from Constraints Reality Check Agent."""
    overall_verdict: str  # feasible, feasible_with_adjustments, not_feasible
    confidence: float = Field(ge=0, le=1)

    # Gap analysis
    budget_gap: dict[str, Any] | None = None
    timeline_gap: dict[str, Any] | None = None
    team_gap: dict[str, Any] | None = None
    technical_gap: dict[str, Any] | None = None

    # Trade-offs
    must_trade_offs: list[dict[str, str]] = []
    optional_trade_offs: list[dict[str, str]] = []

    # Scope recommendations
    scope_keep: list[str] = []
    scope_cut: list[str] = []
    scope_defer: list[str] = []

    # Risks
    risk_factors: list[Risk] = []

    # Recommendation
    go_no_go: str  # go, conditional_go, no_go
    conditions_for_go: list[str] = []

    benchmarks: list[dict[str, Any]] = []


class ResearchSynthesis(BaseModel):
    """Combined research from all Stage 3 agents."""
    domain: DomainIntelligence | None = None
    audience: AudienceIntelligence | None = None
    competitive: CompetitiveIntelligence | None = None
    feasibility: FeasibilityAssessment | None = None

    # Synthesized insights
    key_insights: list[dict[str, str]] = []
    critical_success_factors: list[str] = []

    # Conflicts between agents
    conflicts: list[dict[str, str]] = []
    conflict_resolutions: list[dict[str, str]] = []

    synthesis_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 4: Strategic Options
# =============================================================================


class StrategicOption(BaseModel):
    """A strategic option/thesis."""
    option_id: str
    name: str

    # Core thesis
    thesis: str
    one_liner: str

    # Hypothesis
    hypothesis: str
    if_true: str
    if_false: str
    how_to_test: str

    # Target
    target_segment: str
    target_persona: str | None = None

    # Positioning
    value_proposition: str
    differentiation: str
    positioning_statement: str | None = None

    # Key levers
    key_levers: list[dict[str, str]] = []

    # GTM
    gtm_motion: str  # PLG, sales-led, channel, hybrid
    primary_channel: str | None = None

    # Revenue
    revenue_model: str
    price_point: str | None = None

    # Requirements
    required_capabilities: list[dict[str, str]] = []
    resource_requirements: dict[str, Any] | None = None

    # Timeline
    timeline_to_mvp: str | None = None
    timeline_to_revenue: str | None = None

    # Risk
    primary_risk: str
    risk_level: RiskLevel
    risk_mitigation: str | None = None

    # Trade-offs
    gives_up: list[str] = []
    in_favor_of: list[str] = []

    # Success metrics
    success_metrics: list[Metric] = []
    kill_criteria: list[dict[str, str]] = []


class StrategicOptions(BaseModel):
    """Output from Strategic Options Generator Agent."""
    options: list[StrategicOption] = []

    comparison_dimensions: list[str] = []
    comparison_matrix: list[dict[str, Any]] = []

    options_coverage: str | None = None
    generation_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 5: Evaluation
# =============================================================================


class EvaluationCriterion(BaseModel):
    """An evaluation criterion."""
    criterion: str
    weight: float = Field(ge=0, le=1)
    definition: str
    scoring_guide: dict[int, str] | None = None


class OptionScore(BaseModel):
    """Scores for a single option."""
    option_id: str
    criterion_scores: list[dict[str, Any]] = []
    total_weighted_score: float
    strengths: list[str] = []
    weaknesses: list[str] = []
    score_confidence: float = Field(ge=0, le=1)


class Recommendation(BaseModel):
    """Strategic recommendation."""
    primary_option_id: str
    primary_option_name: str
    confidence: float = Field(ge=0, le=1)

    rationale: str
    key_reasons: list[str] = []

    acknowledged_weaknesses: list[dict[str, str]] = []

    alternates: list[dict[str, str]] = []

    pivot_criteria: list[dict[str, str]] = []


class EvaluationResults(BaseModel):
    """Output from Evaluation & Trade-off Agent."""
    criteria: list[EvaluationCriterion] = []
    option_scores: list[OptionScore] = []

    ranking: list[str] = []  # Option IDs in rank order

    trade_off_analysis: list[dict[str, Any]] = []
    scenario_analysis: list[dict[str, Any]] = []

    recommendation: Recommendation | None = None

    evaluation_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 6: Strategy Synthesis
# =============================================================================


class StrategicPillar(BaseModel):
    """A strategic pillar."""
    pillar_id: str
    name: str
    description: str
    rationale: str
    success_looks_like: str
    initiatives: list[str] = []


class Initiative(BaseModel):
    """A strategic initiative."""
    initiative_id: str
    name: str
    description: str
    pillar_id: str

    objective: str
    scope_in: list[str] = []
    scope_out: list[str] = []

    owner: str | None = None
    timeline: str | None = None
    resources: str | None = None
    dependencies: list[str] = []

    success_criteria: list[Metric] = []


class StrategyDocument(BaseModel):
    """Output from Strategy Synthesis Agent."""
    # Metadata
    title: str
    version: str = "1.0"
    date: str = Field(default_factory=lambda: datetime.now().isoformat()[:10])
    status: str = "draft"

    # Content
    executive_summary: str

    problem_statement: str
    opportunity_statement: str

    strategic_context: dict[str, str] | None = None

    target_segment: str
    positioning_statement: str
    value_proposition: str

    pillars: list[StrategicPillar] = []
    initiatives: list[Initiative] = []

    success_metrics: list[Metric] = []
    north_star_metric: Metric | None = None

    risks_and_mitigations: list[dict[str, str]] = []

    resource_requirements: dict[str, Any] | None = None

    # Validation
    consistency_verified: bool = False
    synthesis_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 7: Execution Roadmap
# =============================================================================


class Activity(BaseModel):
    """A roadmap activity."""
    activity_id: str
    name: str
    description: str
    deliverable: str

    workstream_id: str | None = None
    initiative_id: str | None = None

    owner: str | None = None
    estimated_effort: str | None = None

    start_day: int | None = None
    end_day: int | None = None

    dependencies: list[str] = []


class Phase(BaseModel):
    """A roadmap phase."""
    phase_id: str
    name: str
    theme: str

    start_day: int
    end_day: int
    duration: str

    objectives: list[str] = []
    activities: list[Activity] = []
    milestones: list[Milestone] = []

    entry_criteria: list[str] = []
    exit_criteria: list[str] = []

    resources_required: dict[str, Any] | None = None
    key_risks: list[str] = []

    kpis: list[Metric] = []


class Dependency(BaseModel):
    """A dependency between activities."""
    dependency_id: str
    from_activity: str
    to_activity: str
    dependency_type: str = "finish-to-start"
    lag_days: int = 0


class ExecutionRoadmap(BaseModel):
    """Output from Execution Roadmap Agent."""
    # Summary
    total_duration_days: int
    total_phases: int
    total_milestones: int

    # Phases
    phases: list[Phase] = []

    # Dependencies
    dependencies: list[Dependency] = []
    critical_path: list[str] = []
    critical_path_duration: int | None = None

    # Checkpoints
    checkpoints: list[dict[str, Any]] = []

    # Resources
    total_budget: str | None = None
    team_requirements: list[dict[str, Any]] = []

    # Export
    tool_export_format: str | None = None

    roadmap_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 8: Risk Assessment
# =============================================================================


class FailureMode(BaseModel):
    """A failure mode analysis."""
    mode_id: str
    component: str
    failure_mode: str
    effect_local: str
    effect_systemic: str
    severity: int = Field(ge=1, le=10)
    occurrence: int = Field(ge=1, le=10)
    detection: int = Field(ge=1, le=10)
    rpn: int | None = None  # Risk Priority Number
    prevention: list[str] = []


class Experiment(BaseModel):
    """A de-risking experiment."""
    experiment_id: str
    risk_addressed: str
    hypothesis: str

    method: str
    cost: str
    timeline: str

    success_threshold: str
    failure_threshold: str

    decision_if_success: str
    decision_if_failure: str

    priority: str  # must_do, should_do, could_do


class RiskAssessment(BaseModel):
    """Output from Risk & Failure Mode Agent."""
    # Pre-mortem
    failure_scenarios: list[dict[str, Any]] = []
    failure_themes: list[str] = []

    # Risk register
    risks: list[Risk] = []
    top_risks: list[str] = []

    # Failure modes
    failure_modes: list[FailureMode] = []

    # Early warning
    warning_signals: list[dict[str, Any]] = []

    # Mitigations
    mitigation_plans: list[dict[str, Any]] = []

    # Experiments
    experiments: list[Experiment] = []
    total_experiment_cost: str | None = None

    # Summary
    overall_risk_level: RiskLevel
    risk_distribution: dict[str, int] = {}

    assessment_confidence: float = Field(ge=0, le=1)


# =============================================================================
# Stage 9: Validation
# =============================================================================


class ValidationIssue(BaseModel):
    """A validation issue."""
    issue_id: str
    category: str
    severity: Severity
    description: str
    location_artifact: str
    location_section: str
    evidence: str | None = None
    suggested_edit: str | None = None


class EditRecommendation(BaseModel):
    """An edit recommendation."""
    edit_id: str
    resolves_issues: list[str] = []
    priority: int
    artifact: str
    section: str
    current_text: str
    suggested_text: str
    rationale: str


class ValidationReport(BaseModel):
    """Output from Validation & Coherence Agent."""
    overall_status: str  # pass, pass_with_issues, fail
    consistency_score: float = Field(ge=0, le=1)

    # Checks
    goal_alignment: dict[str, Any] | None = None
    metrics_consistency: dict[str, Any] | None = None
    timeline_consistency: dict[str, Any] | None = None
    resource_consistency: dict[str, Any] | None = None
    logic_check: dict[str, Any] | None = None
    completeness_check: dict[str, Any] | None = None

    # Issues
    issues: list[ValidationIssue] = []
    critical_issues: int = 0
    significant_issues: int = 0
    minor_issues: int = 0

    # Edits
    edit_recommendations: list[EditRecommendation] = []

    # Summary
    required_actions: list[str] = []
    sign_off_checklist: list[dict[str, Any]] = []


# =============================================================================
# Stage 10: Packaging
# =============================================================================


class PackagedOutputs(BaseModel):
    """Output from Packaging & Export Agent."""
    # Files
    markdown_document: str | None = None
    json_spec: dict[str, Any] | None = None
    yaml_spec: str | None = None
    slide_outline: list[dict[str, Any]] | None = None
    executive_summary: str | None = None

    # Metadata
    generated_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    formats_produced: list[str] = []
    word_counts: dict[str, int] = {}

    # Validation
    content_consistency: str = "verified"
    format_compliance: str = "verified"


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
    status: str = "pending"  # pending, running, completed, failed
    error: str | None = None
    input_summary: str | None = None
    output_summary: str | None = None


class PipelineConfig(BaseModel):
    """Configuration for pipeline execution."""
    # Depth and parallelization
    depth: Depth = Depth.STANDARD
    parallelization: str = "aggressive"  # aggressive, conservative, sequential

    # Output formats
    output_formats: list[str] = ["markdown", "json"]

    # Model selection
    model: str = "claude-sonnet-4-20250514"
    orchestrator_model: str = "claude-sonnet-4-20250514"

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
    status: str = "running"  # running, completed, failed

    # Config
    config: PipelineConfig

    # Input
    raw_idea: RawIdea

    # Stage outputs
    normalized_brief: NormalizedBrief | None = None
    requirements_context: RequirementsContext | None = None
    research_synthesis: ResearchSynthesis | None = None
    strategic_options: StrategicOptions | None = None
    evaluation_results: EvaluationResults | None = None
    strategy_document: StrategyDocument | None = None
    execution_roadmap: ExecutionRoadmap | None = None
    risk_assessment: RiskAssessment | None = None
    validation_report: ValidationReport | None = None
    packaged_outputs: PackagedOutputs | None = None

    # Traces
    agent_traces: list[AgentTrace] = []

    # Errors
    errors: list[str] = []
    warnings: list[str] = []
