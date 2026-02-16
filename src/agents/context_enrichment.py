"""Context Enrichment Agent - Stage 2."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import (
    RequirementsContext,
    Goal,
    Constraint,
    Assumption,
    Metric,
    Depth,
    Severity,
)


class ContextEnrichmentAgent(BaseAgent[RequirementsContext]):
    """Fills gaps in strategic context by inferring defaults and generating requirements."""

    @property
    def name(self) -> str:
        return "context-enrichment"

    @property
    def stage(self) -> int:
        return 2

    def _build_prompt(self, **inputs: Any) -> str:
        normalized_brief = inputs.get("normalized_brief", {})
        if hasattr(normalized_brief, "model_dump"):
            normalized_brief = normalized_brief.model_dump()

        return f"""Enrich the following normalized brief with complete requirements context.

## Normalized Brief
{json.dumps(normalized_brief, indent=2, default=str)}

## Instructions
1. Review all gaps and ambiguities from the normalized brief
2. Apply domain knowledge to infer reasonable defaults
3. Define clear, measurable goals (primary and secondary)
4. Quantify constraints where possible
5. Define success criteria with specific metrics
6. Document all assumptions with criticality and risk
7. Generate clarifying questions for remaining unknowns

## Output Format
Respond with a JSON object:
```json
{{
    "primary_goal": {{
        "statement": "Clear goal statement",
        "metric": "How to measure",
        "target": "Specific target value",
        "source": "explicit|inferred",
        "confidence": 0.0-1.0
    }},
    "secondary_goals": [{{...same structure...}}],
    "anti_goals": ["What we're explicitly NOT trying to do"],
    "budget": {{
        "name": "budget",
        "value": "$X-$Y",
        "hard_limit": true|false,
        "flexibility": "none|some|significant",
        "source": "explicit|inferred",
        "confidence": 0.0-1.0
    }},
    "timeline": {{...same structure as budget...}},
    "team": {{
        "current_size": 0,
        "max_size": 0,
        "capabilities": [],
        "gaps": []
    }},
    "technical": {{
        "required_stack": [],
        "constraints": []
    }},
    "market": {{
        "geography": "...",
        "regulatory": [],
        "constraints": []
    }},
    "success_criteria": [{{
        "name": "metric name",
        "target": "target value",
        "timeframe": "when",
        "measurement_method": "how to measure"
    }}],
    "assumptions": [{{
        "assumption_id": "A1",
        "statement": "...",
        "category": "market|technical|team|financial|competitive|customer",
        "criticality": "critical|significant|minor",
        "justification": "...",
        "confidence": 0.0-1.0,
        "risk_if_wrong": "..."
    }}],
    "high_risk_assumptions": ["A1", "A3"],
    "blocking_questions": [{{"question": "...", "why_blocking": "...", "default_if_skipped": "..."}}],
    "non_blocking_questions": [{{"question": "...", "impact": "...", "default_if_skipped": "..."}}],
    "enrichment_confidence": 0.0-1.0,
    "recommended_depth": "quick|standard|deep"
}}
```
"""

    def _parse_response(self, response: str) -> RequirementsContext:
        data = self._extract_json(response)

        # Parse primary goal
        pg_data = data.get("primary_goal", {})
        primary_goal = Goal(
            statement=pg_data.get("statement", ""),
            metric=pg_data.get("metric"),
            target=pg_data.get("target"),
            source=pg_data.get("source", "inferred"),
            confidence=pg_data.get("confidence", 0.7),
        )

        # Parse secondary goals
        secondary_goals = [
            Goal(**g) if isinstance(g, dict) else Goal(statement=str(g))
            for g in data.get("secondary_goals", [])
        ]

        # Parse constraints
        budget = None
        if data.get("budget"):
            budget = Constraint(**data["budget"])

        timeline = None
        if data.get("timeline"):
            timeline = Constraint(**data["timeline"])

        # Parse assumptions
        assumptions = []
        for a in data.get("assumptions", []):
            assumptions.append(
                Assumption(
                    assumption_id=a.get("assumption_id", ""),
                    statement=a.get("statement", ""),
                    category=a.get("category", "market"),
                    criticality=Severity(a.get("criticality", "significant")),
                    justification=a.get("justification", ""),
                    confidence=a.get("confidence", 0.7),
                    risk_if_wrong=a.get("risk_if_wrong", ""),
                )
            )

        # Parse success criteria
        success_criteria = [
            Metric(**m) if isinstance(m, dict) else Metric(name=str(m), target="TBD")
            for m in data.get("success_criteria", [])
        ]

        return RequirementsContext(
            primary_goal=primary_goal,
            secondary_goals=secondary_goals,
            anti_goals=data.get("anti_goals", []),
            budget=budget,
            timeline=timeline,
            team=data.get("team"),
            technical=data.get("technical"),
            market=data.get("market"),
            success_criteria=success_criteria,
            assumptions=assumptions,
            high_risk_assumptions=data.get("high_risk_assumptions", []),
            blocking_questions=data.get("blocking_questions", []),
            non_blocking_questions=data.get("non_blocking_questions", []),
            enrichment_confidence=data.get("enrichment_confidence", 0.7),
            recommended_depth=Depth(data.get("recommended_depth", "standard")),
        )
