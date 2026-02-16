"""Constraints Reality Check Agent - Stage 3 (Parallel)."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import FeasibilityAssessment, Risk, RiskLevel


class ConstraintsRealityAgent(BaseAgent[FeasibilityAssessment]):
    """Validates ideas against constraints and provides feasibility assessment."""

    @property
    def name(self) -> str:
        return "constraints-reality-check"

    @property
    def stage(self) -> int:
        return 3

    def _build_prompt(self, **inputs: Any) -> str:
        requirements = inputs.get("requirements_context", {})
        if hasattr(requirements, "model_dump"):
            requirements = requirements.model_dump()

        normalized = inputs.get("normalized_brief", {})
        if hasattr(normalized, "model_dump"):
            normalized = normalized.model_dump()

        return f"""Perform a reality check on the feasibility of this strategic idea.

## Requirements Context
{json.dumps(requirements, indent=2, default=str)}

## Normalized Brief
{json.dumps(normalized, indent=2, default=str)}

## Instructions
1. Quantify all constraints (budget, timeline, team, technical)
2. Estimate actual requirements for this idea
3. Identify gaps between requirements and constraints
4. Define necessary trade-offs to close gaps
5. Recommend scope adjustments (keep, cut, defer)
6. Assess risks with likelihood and impact
7. Benchmark against similar efforts
8. Provide clear go/no-go recommendation

Be BRUTALLY HONEST. No false optimism.

## Output Format
```json
{{
    "overall_verdict": "feasible|feasible_with_adjustments|not_feasible",
    "confidence": 0.0-1.0,
    "budget_gap": {{
        "required": "$X",
        "available": "$Y",
        "gap": "$Z",
        "gap_percentage": "X%",
        "severity": "none|minor|significant|fatal"
    }},
    "timeline_gap": {{
        "required": "X months",
        "available": "Y months",
        "gap": "Z months",
        "severity": "none|minor|significant|fatal"
    }},
    "team_gap": {{
        "roles_missing": ["role 1"],
        "capabilities_missing": ["capability 1"],
        "fillable_in_time": true|false,
        "severity": "none|minor|significant|fatal"
    }},
    "technical_gap": {{
        "unproven_elements": ["element 1"],
        "integration_challenges": ["challenge 1"],
        "severity": "none|minor|significant|fatal"
    }},
    "must_trade_offs": [{{
        "trade_off": "Name",
        "give_up": "What we sacrifice",
        "to_get": "What we gain",
        "severity": "painful|manageable|minor",
        "recommendation": "accept|avoid|negotiate"
    }}],
    "optional_trade_offs": [{{...same structure...}}],
    "scope_keep": ["Essential items"],
    "scope_cut": ["Items to remove"],
    "scope_defer": ["Items for later phases"],
    "risk_factors": [{{
        "risk_id": "R1",
        "description": "...",
        "category": "execution|market|technical|financial",
        "likelihood": "high|medium|low",
        "impact": "high|medium|low",
        "mitigation": "...",
        "owner": "..."
    }}],
    "go_no_go": "go|conditional_go|no_go",
    "conditions_for_go": ["Condition 1", "Condition 2"],
    "benchmarks": [{{
        "comparable": "Similar project/company",
        "their_resources": "...",
        "their_outcome": "...",
        "lesson": "..."
    }}]
}}
```
"""

    def _parse_response(self, response: str) -> FeasibilityAssessment:
        data = self._extract_json(response)

        # Parse risks
        risks = []
        for r in data.get("risk_factors", []):
            risks.append(
                Risk(
                    risk_id=r.get("risk_id", ""),
                    description=r.get("description", ""),
                    category=r.get("category", "execution"),
                    likelihood=RiskLevel(r.get("likelihood", "medium")),
                    impact=RiskLevel(r.get("impact", "medium")),
                    mitigation=r.get("mitigation"),
                    owner=r.get("owner"),
                )
            )

        return FeasibilityAssessment(
            overall_verdict=data.get("overall_verdict", "feasible_with_adjustments"),
            confidence=data.get("confidence", 0.7),
            budget_gap=data.get("budget_gap"),
            timeline_gap=data.get("timeline_gap"),
            team_gap=data.get("team_gap"),
            technical_gap=data.get("technical_gap"),
            must_trade_offs=data.get("must_trade_offs", []),
            optional_trade_offs=data.get("optional_trade_offs", []),
            scope_keep=data.get("scope_keep", []),
            scope_cut=data.get("scope_cut", []),
            scope_defer=data.get("scope_defer", []),
            risk_factors=risks,
            go_no_go=data.get("go_no_go", "conditional_go"),
            conditions_for_go=data.get("conditions_for_go", []),
            benchmarks=data.get("benchmarks", []),
        )
