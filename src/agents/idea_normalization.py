"""Idea Normalization Agent - Stage 1."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import NormalizedBrief, Intent, StrategyType, EntityExtraction


class IdeaNormalizationAgent(BaseAgent[NormalizedBrief]):
    """Transforms raw ideas into structured problem statements."""

    @property
    def name(self) -> str:
        return "idea-normalization"

    @property
    def stage(self) -> int:
        return 1

    def _build_prompt(self, **inputs: Any) -> str:
        raw_idea = inputs.get("raw_idea", {})
        idea_text = raw_idea.get("idea_text", "") if isinstance(raw_idea, dict) else str(raw_idea)

        return f"""Analyze the following idea and produce a normalized brief.

## Input Idea
{idea_text}

## Additional Context
{json.dumps(inputs.get("context", {}), indent=2) if inputs.get("context") else "None provided"}

## Instructions
1. Parse the idea to understand what the user wants to achieve
2. Detect the primary intent (launch_new_product, grow_existing_product, etc.)
3. Classify the strategy type (product, go-to-market, growth, etc.)
4. Extract key entities (domain, audience, value proposition, etc.)
5. Identify explicit vs. inferred constraints
6. Flag critical ambiguities that need clarification
7. Generate clarifying questions if needed
8. Assess overall confidence

## Output Format
Respond with a JSON object matching this structure:
```json
{{
    "idea_core": "One-sentence distillation of the core idea",
    "intent": "launch_new_product|grow_existing_product|enter_new_market|optimize_operations|increase_revenue|reduce_costs|build_audience|pivot_strategy|competitive_response",
    "intent_confidence": 0.0-1.0,
    "strategy_type": "product|go-to-market|growth|content|operational|business|competitive",
    "entities": {{
        "domain": {{"value": "...", "source": "explicit|inferred|unknown", "confidence": 0.0-1.0}},
        "sub_domain": {{"value": "...", "source": "...", "confidence": 0.0-1.0}},
        "target_audience": {{"value": "...", "source": "...", "confidence": 0.0-1.0}},
        "value_proposition": {{"value": "...", "source": "...", "confidence": 0.0-1.0}},
        "geography": {{"value": "...", "source": "...", "confidence": 0.0-1.0}},
        "business_model": {{"value": "...", "source": "...", "confidence": 0.0-1.0}}
    }},
    "explicit_constraints": [{{"name": "...", "value": "..."}}],
    "inferred_constraints": [{{"name": "...", "value": "...", "confidence": 0.0-1.0, "reasoning": "..."}}],
    "critical_ambiguities": [{{"gap": "...", "impact": "...", "question": "..."}}],
    "optional_ambiguities": [{{"gap": "...", "default": "..."}}],
    "clarifying_questions": ["Question 1", "Question 2"],
    "overall_confidence": 0.0-1.0,
    "can_proceed": true|false
}}
```
"""

    def _parse_response(self, response: str) -> NormalizedBrief:
        data = self._extract_json(response)

        # Convert entities
        entities = {}
        for key, value in data.get("entities", {}).items():
            if isinstance(value, dict):
                entities[key] = EntityExtraction(**value)
            else:
                entities[key] = EntityExtraction(value=str(value), source="inferred", confidence=0.5)

        return NormalizedBrief(
            idea_core=data.get("idea_core", ""),
            intent=Intent(data.get("intent", "launch_new_product")),
            intent_confidence=data.get("intent_confidence", 0.7),
            strategy_type=StrategyType(data.get("strategy_type", "product")),
            entities=entities,
            explicit_constraints=data.get("explicit_constraints", []),
            inferred_constraints=data.get("inferred_constraints", []),
            critical_ambiguities=data.get("critical_ambiguities", []),
            optional_ambiguities=data.get("optional_ambiguities", []),
            clarifying_questions=data.get("clarifying_questions", []),
            overall_confidence=data.get("overall_confidence", 0.7),
            can_proceed=data.get("can_proceed", True),
        )
