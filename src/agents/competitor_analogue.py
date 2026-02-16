"""Competitor & Analogue Agent - Stage 3 (Parallel)."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import CompetitiveIntelligence, Competitor, Analogue, RiskLevel


class CompetitorAnalogueAgent(BaseAgent[CompetitiveIntelligence]):
    """Conducts competitive analysis and identifies strategic analogues."""

    @property
    def name(self) -> str:
        return "competitor-analogue"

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

        return f"""Analyze the competitive landscape and identify strategic analogues.

## Requirements Context
{json.dumps(requirements, indent=2, default=str)}

## Normalized Brief
{json.dumps(normalized, indent=2, default=str)}

## Instructions
1. Identify top 5 direct competitors
2. Analyze their positioning, strategy, strengths, and weaknesses
3. Track recent competitive moves
4. Identify indirect competitors and potential entrants
5. Find 2-3 instructive analogues from other markets
6. Extract patterns to steal and patterns to avoid
7. Map positioning and identify white spaces
8. Recommend differentiation opportunities

## Output Format
```json
{{
    "direct_competitors": [{{
        "competitor_id": "C1",
        "name": "Competitor Name",
        "competitor_type": "incumbent|challenger|disruptor|niche",
        "positioning": {{
            "tagline": "...",
            "target_customer": "...",
            "value_proposition": "..."
        }},
        "strategy": {{
            "go_to_market": "...",
            "growth_strategy": "...",
            "recent_moves": ["..."]
        }},
        "strengths": [{{"strength": "...", "evidence": "...", "defensibility": "high|medium|low"}}],
        "weaknesses": [{{"weakness": "...", "evidence": "...", "exploitability": "high|medium|low"}}],
        "recent_moves": [{{"move": "...", "date": "...", "significance": "major|moderate|minor"}}],
        "threat_level": "critical|high|medium|low"
    }}],
    "indirect_competitors": [{{
        "competitor_id": "IC1",
        "name": "...",
        "competitor_type": "...",
        "overlap": "Where they compete with us",
        "threat_level": "high|medium|low"
    }}],
    "potential_entrants": [{{"name": "...", "entry_barrier": "...", "likelihood": "high|medium|low"}}],
    "analogues": [{{
        "analogue_id": "A1",
        "name": "Company or Movement",
        "source_market": "Where it happened",
        "pattern": "What strategy they used",
        "applicability": "Why it's relevant to us",
        "lessons_to_steal": ["..."],
        "lessons_to_avoid": ["..."],
        "confidence": 0.0-1.0
    }}],
    "competitive_patterns": {{
        "winning_patterns": [{{"pattern": "...", "used_by": ["..."], "applicability": "high|medium|low"}}],
        "failing_patterns": [{{"pattern": "...", "failed_by": ["..."], "lesson": "..."}}]
    }},
    "positioning_map": {{
        "x_axis": "Dimension 1",
        "y_axis": "Dimension 2",
        "placements": [{{"competitor": "...", "x": "low|mid|high", "y": "low|mid|high"}}]
    }},
    "white_spaces": ["Unoccupied positioning opportunity"],
    "differentiation_opportunities": [{{"opportunity": "...", "basis": "...", "defensibility": "high|medium|low"}}],
    "competitive_threats": [{{"threat": "...", "likelihood": "high|medium|low", "response": "..."}}],
    "key_findings": [{{"finding": "...", "implication": "...", "confidence": 0.0-1.0}}],
    "research_confidence": 0.0-1.0
}}
```
"""

    def _parse_response(self, response: str) -> CompetitiveIntelligence:
        data = self._extract_json(response)

        # Parse direct competitors
        direct_competitors = []
        for c in data.get("direct_competitors", []):
            direct_competitors.append(
                Competitor(
                    competitor_id=c.get("competitor_id", ""),
                    name=c.get("name", ""),
                    competitor_type=c.get("competitor_type", "incumbent"),
                    positioning=c.get("positioning"),
                    strategy=c.get("strategy"),
                    strengths=c.get("strengths", []),
                    weaknesses=c.get("weaknesses", []),
                    recent_moves=c.get("recent_moves", []),
                    threat_level=RiskLevel(c.get("threat_level", "medium")),
                )
            )

        # Parse indirect competitors
        indirect_competitors = []
        for c in data.get("indirect_competitors", []):
            indirect_competitors.append(
                Competitor(
                    competitor_id=c.get("competitor_id", ""),
                    name=c.get("name", ""),
                    competitor_type=c.get("competitor_type", "indirect"),
                    threat_level=RiskLevel(c.get("threat_level", "medium")),
                )
            )

        # Parse analogues
        analogues = []
        for a in data.get("analogues", []):
            analogues.append(
                Analogue(
                    analogue_id=a.get("analogue_id", ""),
                    name=a.get("name", ""),
                    source_market=a.get("source_market", ""),
                    pattern=a.get("pattern", ""),
                    applicability=a.get("applicability", ""),
                    lessons_to_steal=a.get("lessons_to_steal", []),
                    lessons_to_avoid=a.get("lessons_to_avoid", []),
                    confidence=a.get("confidence", 0.7),
                )
            )

        return CompetitiveIntelligence(
            direct_competitors=direct_competitors,
            indirect_competitors=indirect_competitors,
            potential_entrants=data.get("potential_entrants", []),
            analogues=analogues,
            competitive_patterns=data.get("competitive_patterns", {}),
            positioning_map=data.get("positioning_map"),
            white_spaces=data.get("white_spaces", []),
            differentiation_opportunities=data.get("differentiation_opportunities", []),
            competitive_threats=data.get("competitive_threats", []),
            key_findings=data.get("key_findings", []),
            research_confidence=data.get("research_confidence", 0.7),
        )
