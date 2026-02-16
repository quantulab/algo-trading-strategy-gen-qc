"""Strategy Synthesis Agent - Stage 6."""

import json
from typing import Any
from datetime import datetime

from src.agents.base import BaseAgent
from src.models.schemas import (
    StrategyDocument,
    StrategicPillar,
    Initiative,
    Metric,
)


class StrategySynthesisAgent(BaseAgent[StrategyDocument]):
    """Synthesizes recommended option into a coherent strategy document."""

    @property
    def name(self) -> str:
        return "strategy-synthesis"

    @property
    def stage(self) -> int:
        return 6

    def _build_prompt(self, **inputs: Any) -> str:
        evaluation = inputs.get("evaluation_results", {})
        if hasattr(evaluation, "model_dump"):
            evaluation = evaluation.model_dump()

        options = inputs.get("strategic_options", {})
        if hasattr(options, "model_dump"):
            options = options.model_dump()

        research = inputs.get("research_synthesis", {})
        if hasattr(research, "model_dump"):
            research = research.model_dump()

        requirements = inputs.get("requirements_context", {})
        if hasattr(requirements, "model_dump"):
            requirements = requirements.model_dump()

        return f"""Synthesize the recommended strategy into a comprehensive document.

## Evaluation Results
{json.dumps(evaluation, indent=2, default=str)}

## Strategic Options
{json.dumps(options, indent=2, default=str)}

## Research Synthesis
{json.dumps(research, indent=2, default=str)}

## Requirements Context
{json.dumps(requirements, indent=2, default=str)}

## Instructions
1. Create a compelling executive summary
2. Frame the problem and opportunity clearly
3. Define target segments and positioning
4. Articulate 3-5 strategic pillars
5. Define key initiatives under each pillar
6. Establish success metrics with north star
7. Document risks and mitigations
8. Specify resource requirements
9. Ensure internal consistency throughout

## Output Format
```json
{{
    "title": "Strategy title",
    "version": "1.0",
    "date": "{datetime.now().isoformat()[:10]}",
    "status": "draft",
    "executive_summary": "2-3 paragraph summary of the strategy",
    "problem_statement": "Clear problem description",
    "opportunity_statement": "Clear opportunity description",
    "strategic_context": {{
        "market": "Key market context",
        "competitive": "Key competitive context",
        "customer": "Key customer context"
    }},
    "target_segment": "Primary target segment",
    "positioning_statement": "For [target] who [need], [product] is a [category] that [benefit]",
    "value_proposition": "Core value proposition",
    "pillars": [{{
        "pillar_id": "P1",
        "name": "Pillar name",
        "description": "What this pillar means",
        "rationale": "Why it's essential",
        "success_looks_like": "Outcome",
        "initiatives": ["I1", "I2"]
    }}],
    "initiatives": [{{
        "initiative_id": "I1",
        "name": "Initiative name",
        "description": "What it is",
        "pillar_id": "P1",
        "objective": "What it achieves",
        "scope_in": ["In scope"],
        "scope_out": ["Out of scope"],
        "owner": "Role/team",
        "timeline": "Duration",
        "resources": "Required resources",
        "dependencies": ["I0"],
        "success_criteria": [{{"name": "metric", "target": "value", "timeframe": "when"}}]
    }}],
    "success_metrics": [{{"name": "metric", "target": "value", "timeframe": "when", "measurement_method": "how"}}],
    "north_star_metric": {{"name": "Primary metric", "target": "Target value", "timeframe": "By when"}},
    "risks_and_mitigations": [{{"risk": "...", "likelihood": "...", "impact": "...", "mitigation": "..."}}],
    "resource_requirements": {{
        "budget": {{"total": "$X", "breakdown": []}},
        "team": {{"current": N, "needed": []}},
        "timeline": "Total duration"
    }},
    "consistency_verified": false,
    "synthesis_confidence": 0.0-1.0
}}
```
"""

    def _parse_response(self, response: str) -> StrategyDocument:
        data = self._extract_json(response)

        # Parse pillars
        pillars = []
        for p in data.get("pillars", []):
            pillars.append(
                StrategicPillar(
                    pillar_id=p.get("pillar_id", ""),
                    name=p.get("name", ""),
                    description=p.get("description", ""),
                    rationale=p.get("rationale", ""),
                    success_looks_like=p.get("success_looks_like", ""),
                    initiatives=p.get("initiatives", []),
                )
            )

        # Parse initiatives
        initiatives = []
        for i in data.get("initiatives", []):
            success_criteria = []
            for m in i.get("success_criteria", []):
                if isinstance(m, dict):
                    success_criteria.append(Metric(**m))

            initiatives.append(
                Initiative(
                    initiative_id=i.get("initiative_id", ""),
                    name=i.get("name", ""),
                    description=i.get("description", ""),
                    pillar_id=i.get("pillar_id", ""),
                    objective=i.get("objective", ""),
                    scope_in=i.get("scope_in", []),
                    scope_out=i.get("scope_out", []),
                    owner=i.get("owner"),
                    timeline=i.get("timeline"),
                    resources=i.get("resources"),
                    dependencies=i.get("dependencies", []),
                    success_criteria=success_criteria,
                )
            )

        # Parse metrics
        success_metrics = []
        for m in data.get("success_metrics", []):
            if isinstance(m, dict):
                success_metrics.append(Metric(**m))

        north_star = None
        if data.get("north_star_metric"):
            north_star = Metric(**data["north_star_metric"])

        return StrategyDocument(
            title=data.get("title", "Strategy Document"),
            version=data.get("version", "1.0"),
            date=data.get("date", datetime.now().isoformat()[:10]),
            status=data.get("status", "draft"),
            executive_summary=data.get("executive_summary", ""),
            problem_statement=data.get("problem_statement", ""),
            opportunity_statement=data.get("opportunity_statement", ""),
            strategic_context=data.get("strategic_context"),
            target_segment=data.get("target_segment", ""),
            positioning_statement=data.get("positioning_statement", ""),
            value_proposition=data.get("value_proposition", ""),
            pillars=pillars,
            initiatives=initiatives,
            success_metrics=success_metrics,
            north_star_metric=north_star,
            risks_and_mitigations=data.get("risks_and_mitigations", []),
            resource_requirements=data.get("resource_requirements"),
            consistency_verified=data.get("consistency_verified", False),
            synthesis_confidence=data.get("synthesis_confidence", 0.7),
        )
