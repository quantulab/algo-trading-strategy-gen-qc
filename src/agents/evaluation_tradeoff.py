"""Evaluation & Trade-off Agent - Stage 5."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import (
    EvaluationResults,
    EvaluationCriterion,
    OptionScore,
    Recommendation,
)


class EvaluationTradeoffAgent(BaseAgent[EvaluationResults]):
    """Scores, ranks, and recommends strategic options."""

    @property
    def name(self) -> str:
        return "evaluation-tradeoff"

    @property
    def stage(self) -> int:
        return 5

    def _build_prompt(self, **inputs: Any) -> str:
        options = inputs.get("strategic_options", {})
        if hasattr(options, "model_dump"):
            options = options.model_dump()

        requirements = inputs.get("requirements_context", {})
        if hasattr(requirements, "model_dump"):
            requirements = requirements.model_dump()

        return f"""Evaluate and rank the strategic options.

## Strategic Options
{json.dumps(options, indent=2, default=str)}

## Requirements Context
{json.dumps(requirements, indent=2, default=str)}

## Instructions
1. Define evaluation criteria with weights (must sum to 1.0)
2. Score each option on each criterion (1-5, use full range)
3. JUSTIFY every score with specific evidence
4. Calculate weighted totals and rank
5. Analyze trade-offs between top options
6. Run scenario analysis (bull/base/bear cases)
7. Make a CLEAR recommendation with rationale
8. Define specific pivot criteria

Be RUTHLESS. Not everything is a 4-5.

## Output Format
```json
{{
    "criteria": [{{
        "criterion": "Strategic Fit",
        "weight": 0.20,
        "definition": "What it measures",
        "scoring_guide": {{"5": "Exceptional", "3": "Average", "1": "Poor"}}
    }}],
    "option_scores": [{{
        "option_id": "O1",
        "criterion_scores": [{{
            "criterion": "Strategic Fit",
            "score": 4,
            "justification": "Why this score",
            "evidence": "Specific evidence",
            "confidence": 0.8
        }}],
        "total_weighted_score": 3.8,
        "strengths": ["Key strengths"],
        "weaknesses": ["Key weaknesses"],
        "score_confidence": 0.8
    }}],
    "ranking": ["O1", "O3", "O2"],
    "trade_off_analysis": [{{
        "comparison": "O1 vs O2",
        "o1_advantages": ["..."],
        "o2_advantages": ["..."],
        "key_differentiator": "What tips the balance"
    }}],
    "scenario_analysis": [{{
        "scenario": "Bull Case",
        "probability": 0.25,
        "option_performance": [{{"option": "O1", "outcome": "strong|moderate|weak"}}]
    }}],
    "recommendation": {{
        "primary_option_id": "O1",
        "primary_option_name": "Option Name",
        "confidence": 0.85,
        "rationale": "Clear explanation of why",
        "key_reasons": ["Reason 1", "Reason 2"],
        "acknowledged_weaknesses": [{{"weakness": "...", "why_acceptable": "...", "mitigation": "..."}}],
        "alternates": [{{"option_id": "O2", "when_to_choose": "If X happens"}}],
        "pivot_criteria": [{{
            "trigger": "What to watch",
            "threshold": "Specific value",
            "timeframe": "When to check",
            "action": "What to do"
        }}]
    }},
    "evaluation_confidence": 0.0-1.0
}}
```
"""

    def _parse_response(self, response: str) -> EvaluationResults:
        data = self._extract_json(response)

        # Parse criteria
        criteria = []
        for c in data.get("criteria", []):
            criteria.append(
                EvaluationCriterion(
                    criterion=c.get("criterion", ""),
                    weight=c.get("weight", 0.1),
                    definition=c.get("definition", ""),
                    scoring_guide=c.get("scoring_guide"),
                )
            )

        # Parse option scores
        option_scores = []
        for s in data.get("option_scores", []):
            option_scores.append(
                OptionScore(
                    option_id=s.get("option_id", ""),
                    criterion_scores=s.get("criterion_scores", []),
                    total_weighted_score=s.get("total_weighted_score", 0),
                    strengths=s.get("strengths", []),
                    weaknesses=s.get("weaknesses", []),
                    score_confidence=s.get("score_confidence", 0.7),
                )
            )

        # Parse recommendation
        recommendation = None
        if data.get("recommendation"):
            r = data["recommendation"]
            recommendation = Recommendation(
                primary_option_id=r.get("primary_option_id", ""),
                primary_option_name=r.get("primary_option_name", ""),
                confidence=r.get("confidence", 0.7),
                rationale=r.get("rationale", ""),
                key_reasons=r.get("key_reasons", []),
                acknowledged_weaknesses=r.get("acknowledged_weaknesses", []),
                alternates=r.get("alternates", []),
                pivot_criteria=r.get("pivot_criteria", []),
            )

        return EvaluationResults(
            criteria=criteria,
            option_scores=option_scores,
            ranking=data.get("ranking", []),
            trade_off_analysis=data.get("trade_off_analysis", []),
            scenario_analysis=data.get("scenario_analysis", []),
            recommendation=recommendation,
            evaluation_confidence=data.get("evaluation_confidence", 0.7),
        )
