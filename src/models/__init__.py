"""Pydantic models for algorithmic trading strategy generation."""

from src.models.schemas import (
    # Enums
    AssetClass,
    Timeframe,
    StrategyFamily,
    SignalType,
    IndicatorCategory,
    RiskLevel,
    ConfidenceLevel,
    Severity,
    Depth,
    MarketRegime,
    # Base trading models
    Indicator,
    TradingSignal,
    EntryRule,
    ExitRule,
    PositionSizing,
    RiskManagement,
    BacktestMetrics,
    # Stage 1
    RawIdea,
    ParsedStrategyIdea,
    # Stage 2
    MarketContext,
    # Stage 3
    MarketResearch,
    StrategyArchetype,
    ArchetypeAnalysis,
    SimilarStrategy,
    SimilarStrategiesAnalysis,
    FeasibilityAssessment,
    ResearchSynthesis,
    # Stage 4
    StrategyVariant,
    StrategyVariants,
    # Stage 5
    VariantEvaluation,
    EvaluationResults,
    # Stage 6
    StrategySpecification,
    # Stage 7
    ImplementationTask,
    ImplementationPlan,
    # Stage 8
    RiskScenario,
    RiskAssessment,
    # Stage 9
    ValidationIssue,
    ValidationReport,
    # Stage 10
    GeneratedCode,
    CodeOutput,
    # Pipeline
    AgentTrace,
    PipelineConfig,
    PipelineState,
)

__all__ = [
    # Enums
    "AssetClass",
    "Timeframe",
    "StrategyFamily",
    "SignalType",
    "IndicatorCategory",
    "RiskLevel",
    "ConfidenceLevel",
    "Severity",
    "Depth",
    "MarketRegime",
    # Base models
    "Indicator",
    "TradingSignal",
    "EntryRule",
    "ExitRule",
    "PositionSizing",
    "RiskManagement",
    "BacktestMetrics",
    # Stages
    "RawIdea",
    "ParsedStrategyIdea",
    "MarketContext",
    "MarketResearch",
    "StrategyArchetype",
    "ArchetypeAnalysis",
    "SimilarStrategy",
    "SimilarStrategiesAnalysis",
    "FeasibilityAssessment",
    "ResearchSynthesis",
    "StrategyVariant",
    "StrategyVariants",
    "VariantEvaluation",
    "EvaluationResults",
    "StrategySpecification",
    "ImplementationTask",
    "ImplementationPlan",
    "RiskScenario",
    "RiskAssessment",
    "ValidationIssue",
    "ValidationReport",
    "GeneratedCode",
    "CodeOutput",
    # Pipeline
    "AgentTrace",
    "PipelineConfig",
    "PipelineState",
]
