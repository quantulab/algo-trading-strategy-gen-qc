"""Risk & Failure Mode Agent - Stage 8."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import (
    RiskAssessment,
    Risk,
    FailureMode,
    Experiment,
    RiskLevel,
)


class RiskFailureAgent(BaseAgent[RiskAssessment]):
    """Identifies risks, failure modes, and proposes de-risking experiments."""

    @property
    def name(self) -> str:
        return "risk-failure-mode"

    @property
    def stage(self) -> int:
        return 8

    def _build_prompt(self, **inputs: Any) -> str:
        strategy = inputs.get("strategy_document", {})
        if hasattr(strategy, "model_dump"):
            strategy = strategy.model_dump()

        roadmap = inputs.get("execution_roadmap", {})
        if hasattr(roadmap, "model_dump"):
            roadmap = roadmap.model_dump()

        return f"""Identify all risks, failure modes, and propose de-risking experiments.

## Strategy Document
{json.dumps(strategy, indent=2, default=str)}

## Execution Roadmap
{json.dumps(roadmap, indent=2, default=str)}

## Instructions
1. Conduct pre-mortem: "It's 12 months from now and we failed. What happened?"
2. Systematically identify risks across all categories
3. Assess likelihood and impact for each
4. Define early warning signals
5. Analyze failure modes (FMEA)
6. Develop mitigation plans
7. Design cheap, fast experiments to de-risk

Be constructively pessimistic. Find the vulnerabilities.

## Output Format
```json
{{
    "failure_scenarios": [{{
        "scenario_id": "F1",
        "headline": "Failure headline",
        "narrative": "Story of how it failed",
        "root_causes": [{{"cause": "...", "category": "...", "preventability": "high|medium|low"}}],
        "warning_signs": [{{"sign": "...", "timing": "..."}}]
    }}],
    "failure_themes": ["Common failure pattern"],
    "risks": [{{
        "risk_id": "R1",
        "description": "Risk description",
        "category": "market|competitive|execution|technical|financial|regulatory|team|external",
        "likelihood": "high|medium|low",
        "impact": "high|medium|low",
        "risk_score": 9,
        "early_warning": "What to watch",
        "mitigation": "How to reduce",
        "contingency": "If it happens",
        "owner": "Who owns it"
    }}],
    "top_risks": ["R1", "R3", "R5"],
    "failure_modes": [{{
        "mode_id": "FM1",
        "component": "What fails",
        "failure_mode": "How it fails",
        "effect_local": "Immediate impact",
        "effect_systemic": "Broader impact",
        "severity": 8,
        "occurrence": 5,
        "detection": 6,
        "rpn": 240,
        "prevention": ["Prevention action"]
    }}],
    "warning_signals": [{{
        "signal_id": "W1",
        "risk": "R1",
        "signal": "What to watch",
        "type": "leading|coincident|threshold|trend",
        "measurement": "How to measure",
        "frequency": "How often to check",
        "warning_threshold": "Value",
        "critical_threshold": "Value",
        "response": "What to do"
    }}],
    "mitigation_plans": [{{
        "risk_id": "R1",
        "strategy": "avoid|reduce|transfer|accept",
        "preventive_actions": [{{"action": "...", "reduces": "likelihood|impact|both", "cost": "$X"}}],
        "contingency": "If it happens..."
    }}],
    "experiments": [{{
        "experiment_id": "E1",
        "risk_addressed": "R1",
        "hypothesis": "If we X, then Y because Z",
        "method": "survey|interview|prototype|ad_test|landing_page|pilot",
        "cost": "$X",
        "timeline": "X weeks",
        "success_threshold": "Value",
        "failure_threshold": "Value",
        "decision_if_success": "Action",
        "decision_if_failure": "Action",
        "priority": "must_do|should_do|could_do"
    }}],
    "total_experiment_cost": "$X",
    "overall_risk_level": "high|medium|low",
    "risk_distribution": {{"critical": 1, "high": 3, "medium": 5, "low": 8}},
    "assessment_confidence": 0.0-1.0
}}
```
"""

    def _parse_response(self, response: str) -> RiskAssessment:
        data = self._extract_json(response)

        # Parse risks
        risks = []
        for r in data.get("risks", []):
            risks.append(
                Risk(
                    risk_id=r.get("risk_id", ""),
                    description=r.get("description", ""),
                    category=r.get("category", "execution"),
                    likelihood=RiskLevel(r.get("likelihood", "medium")),
                    impact=RiskLevel(r.get("impact", "medium")),
                    risk_score=r.get("risk_score"),
                    early_warning=r.get("early_warning"),
                    mitigation=r.get("mitigation"),
                    contingency=r.get("contingency"),
                    owner=r.get("owner"),
                )
            )

        # Parse failure modes
        failure_modes = []
        for fm in data.get("failure_modes", []):
            failure_modes.append(
                FailureMode(
                    mode_id=fm.get("mode_id", ""),
                    component=fm.get("component", ""),
                    failure_mode=fm.get("failure_mode", ""),
                    effect_local=fm.get("effect_local", ""),
                    effect_systemic=fm.get("effect_systemic", ""),
                    severity=fm.get("severity", 5),
                    occurrence=fm.get("occurrence", 5),
                    detection=fm.get("detection", 5),
                    rpn=fm.get("rpn"),
                    prevention=fm.get("prevention", []),
                )
            )

        # Parse experiments
        experiments = []
        for e in data.get("experiments", []):
            experiments.append(
                Experiment(
                    experiment_id=e.get("experiment_id", ""),
                    risk_addressed=e.get("risk_addressed", ""),
                    hypothesis=e.get("hypothesis", ""),
                    method=e.get("method", ""),
                    cost=e.get("cost", ""),
                    timeline=e.get("timeline", ""),
                    success_threshold=e.get("success_threshold", ""),
                    failure_threshold=e.get("failure_threshold", ""),
                    decision_if_success=e.get("decision_if_success", ""),
                    decision_if_failure=e.get("decision_if_failure", ""),
                    priority=e.get("priority", "should_do"),
                )
            )

        return RiskAssessment(
            failure_scenarios=data.get("failure_scenarios", []),
            failure_themes=data.get("failure_themes", []),
            risks=risks,
            top_risks=data.get("top_risks", []),
            failure_modes=failure_modes,
            warning_signals=data.get("warning_signals", []),
            mitigation_plans=data.get("mitigation_plans", []),
            experiments=experiments,
            total_experiment_cost=data.get("total_experiment_cost"),
            overall_risk_level=RiskLevel(data.get("overall_risk_level", "medium")),
            risk_distribution=data.get("risk_distribution", {}),
            assessment_confidence=data.get("assessment_confidence", 0.7),
        )
