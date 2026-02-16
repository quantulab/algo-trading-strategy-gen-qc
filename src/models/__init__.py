"""Pydantic models for agent I/O contracts."""

from src.models.schemas import (
    # Core types
    StrategyType,
    ConfidenceLevel,
    RiskLevel,
    Severity,
    # Stage 1
    RawIdea,
    NormalizedBrief,
    # Stage 2
    RequirementsContext,
    # Stage 3
    DomainIntelligence,
    AudienceIntelligence,
    CompetitiveIntelligence,
    FeasibilityAssessment,
    ResearchSynthesis,
    # Stage 4
    StrategicOption,
    StrategicOptions,
    # Stage 5
    EvaluationResults,
    Recommendation,
    # Stage 6
    StrategyDocument,
    # Stage 7
    ExecutionRoadmap,
    # Stage 8
    RiskAssessment,
    # Stage 9
    ValidationReport,
    # Stage 10
    PackagedOutputs,
    # Pipeline
    PipelineConfig,
    PipelineState,
    AgentTrace,
)

__all__ = [
    "StrategyType",
    "ConfidenceLevel",
    "RiskLevel",
    "Severity",
    "RawIdea",
    "NormalizedBrief",
    "RequirementsContext",
    "DomainIntelligence",
    "AudienceIntelligence",
    "CompetitiveIntelligence",
    "FeasibilityAssessment",
    "ResearchSynthesis",
    "StrategicOption",
    "StrategicOptions",
    "EvaluationResults",
    "Recommendation",
    "StrategyDocument",
    "ExecutionRoadmap",
    "RiskAssessment",
    "ValidationReport",
    "PackagedOutputs",
    "PipelineConfig",
    "PipelineState",
    "AgentTrace",
]
