"""Strategic Options Generator Agent - Stage 4."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import StrategicOptions, StrategicOption, Metric, RiskLevel


class StrategicOptionsAgent(BaseAgent[StrategicOptions]):
    """Generates 3-5 distinct strategic options/theses."""

    @property
    def name(self) -> str:
        return "strategic-options-generator"

    @property
    def stage(self) -> int:
        return 4

    def _build_prompt(self, **inputs: Any) -> str:
        requirements = inputs.get("requirements_context", {})
        if hasattr(requirements, "model_dump"):
            requirements = requirements.model_dump()

        research = inputs.get("research_synthesis", {})
        if hasattr(research, "model_dump"):
            research = research.model_dump()

        return f"""Generate 3-5 distinct strategic options based on the research.

## Requirements Context
{json.dumps(requirements, indent=2, default=str)}

## Research Synthesis
{json.dumps(research, indent=2, default=str)}

## Instructions
1. Generate genuinely DIFFERENT strategic approaches (not variations)
2. Each option should have a distinct hypothesis about how to win
3. Include different risk/reward profiles across options
4. Ensure all options fit within stated constraints
5. Make trade-offs explicit for each option
6. Define success metrics and kill criteria

## Output Format
```json
{{
    "options": [{{
        "option_id": "O1",
        "name": "Memorable archetype name",
        "thesis": "2-3 sentence strategy thesis",
        "one_liner": "Strategy in one sentence",
        "hypothesis": "We believe that X because Y, which will result in Z",
        "if_true": "What success looks like",
        "if_false": "What failure looks like",
        "how_to_test": "How to validate",
        "target_segment": "Primary target",
        "target_persona": "Primary persona",
        "value_proposition": "Core value prop",
        "differentiation": "Why us vs alternatives",
        "positioning_statement": "For [target] who [need], [product] is a [category] that [benefit]",
        "key_levers": [{{"lever": "...", "mechanism": "...", "impact": "high|medium|low"}}],
        "gtm_motion": "PLG|sales-led|channel|hybrid",
        "primary_channel": "Main acquisition channel",
        "revenue_model": "Pricing model",
        "price_point": "Target price",
        "required_capabilities": [{{"capability": "...", "current_status": "have|can_build|need_to_acquire", "criticality": "essential|important|helpful"}}],
        "resource_requirements": {{"team": "...", "budget": "$X", "timeline_to_mvp": "X months"}},
        "timeline_to_mvp": "X months",
        "timeline_to_revenue": "X months",
        "primary_risk": "Biggest risk",
        "risk_level": "high|medium|low",
        "risk_mitigation": "How to reduce risk",
        "gives_up": ["What this option sacrifices"],
        "in_favor_of": ["What it optimizes for"],
        "success_metrics": [{{"name": "...", "target": "...", "timeframe": "..."}}],
        "kill_criteria": [{{"signal": "...", "threshold": "...", "timeframe": "..."}}]
    }}],
    "comparison_dimensions": ["Speed", "Capital Efficiency", "Defensibility", "Upside", "Risk"],
    "comparison_matrix": [{{
        "option_id": "O1",
        "speed": 4,
        "capital_efficiency": 3,
        "defensibility": 5,
        "upside": 4,
        "risk": 2
    }}],
    "options_coverage": "Description of strategic coverage",
    "generation_confidence": 0.0-1.0
}}
```
"""

    def _parse_response(self, response: str) -> StrategicOptions:
        data = self._extract_json(response)

        # Parse options
        options = []
        for o in data.get("options", []):
            # Parse success metrics
            success_metrics = []
            for m in o.get("success_metrics", []):
                if isinstance(m, dict):
                    success_metrics.append(Metric(**m))

            options.append(
                StrategicOption(
                    option_id=o.get("option_id", ""),
                    name=o.get("name", ""),
                    thesis=o.get("thesis", ""),
                    one_liner=o.get("one_liner", ""),
                    hypothesis=o.get("hypothesis", ""),
                    if_true=o.get("if_true", ""),
                    if_false=o.get("if_false", ""),
                    how_to_test=o.get("how_to_test", ""),
                    target_segment=o.get("target_segment", ""),
                    target_persona=o.get("target_persona"),
                    value_proposition=o.get("value_proposition", ""),
                    differentiation=o.get("differentiation", ""),
                    positioning_statement=o.get("positioning_statement"),
                    key_levers=o.get("key_levers", []),
                    gtm_motion=o.get("gtm_motion", "PLG"),
                    primary_channel=o.get("primary_channel"),
                    revenue_model=o.get("revenue_model", ""),
                    price_point=o.get("price_point"),
                    required_capabilities=o.get("required_capabilities", []),
                    resource_requirements=o.get("resource_requirements"),
                    timeline_to_mvp=o.get("timeline_to_mvp"),
                    timeline_to_revenue=o.get("timeline_to_revenue"),
                    primary_risk=o.get("primary_risk", ""),
                    risk_level=RiskLevel(o.get("risk_level", "medium")),
                    risk_mitigation=o.get("risk_mitigation"),
                    gives_up=o.get("gives_up", []),
                    in_favor_of=o.get("in_favor_of", []),
                    success_metrics=success_metrics,
                    kill_criteria=o.get("kill_criteria", []),
                )
            )

        return StrategicOptions(
            options=options,
            comparison_dimensions=data.get("comparison_dimensions", []),
            comparison_matrix=data.get("comparison_matrix", []),
            options_coverage=data.get("options_coverage"),
            generation_confidence=data.get("generation_confidence", 0.7),
        )
