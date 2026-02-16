"""Audience & Persona Agent - Stage 3 (Parallel)."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import AudienceIntelligence, Persona


class AudiencePersonaAgent(BaseAgent[AudienceIntelligence]):
    """Develops customer personas, JTBD, pains, gains, and engagement triggers."""

    @property
    def name(self) -> str:
        return "audience-persona"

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

        return f"""Develop detailed customer personas and audience intelligence.

## Requirements Context
{json.dumps(requirements, indent=2, default=str)}

## Normalized Brief
{json.dumps(normalized, indent=2, default=str)}

## Instructions
1. Identify 2-4 distinct customer segments
2. Develop behavioral personas (not demographic stereotypes)
3. Apply JTBD framework (functional, emotional, social jobs)
4. Map pains with severity and frequency
5. Identify gains (required, expected, desired)
6. Document triggers that activate buying behavior
7. Capture objections and how to counter them
8. Prioritize which personas to target first

## Output Format
```json
{{
    "personas": [{{
        "persona_id": "P1",
        "name": "Archetype Name (e.g., The Overwhelmed Manager)",
        "functional_jobs": ["When X, I want to Y, so I can Z"],
        "emotional_jobs": ["Feel confident about..."],
        "social_jobs": ["Be seen as..."],
        "pains": [{{
            "pain": "Specific pain point",
            "category": "functional|financial|process|emotional|social|risk",
            "severity": "critical|significant|minor",
            "frequency": "constant|frequent|occasional"
        }}],
        "gains": [{{
            "gain": "Desired outcome",
            "importance": "must-have|nice-to-have|delight"
        }}],
        "triggers": [{{
            "trigger": "What activates them",
            "context": "When/where this happens",
            "urgency": "immediate|soon|eventual"
        }}],
        "objections": [{{
            "objection": "Common objection",
            "root_cause": "Why they object",
            "counter": "How to address",
            "evidence_needed": "What would convince"
        }}],
        "decision_style": "analytical|emotional|social|habitual",
        "research_depth": "extensive|moderate|minimal",
        "decision_timeline": "days|weeks|months",
        "preferred_channels": ["channel 1", "channel 2"],
        "content_preferences": ["type 1", "type 2"]
    }}],
    "primary_persona": "P1",
    "secondary_personas": ["P2", "P3"],
    "common_jobs": ["Job shared across personas"],
    "common_pains": ["Pain shared across personas"],
    "common_objections": [{{"objection": "...", "response": "..."}}],
    "key_insights": [{{
        "insight": "...",
        "implication": "...",
        "confidence": 0.0-1.0
    }}],
    "research_confidence": 0.0-1.0
}}
```
"""

    def _parse_response(self, response: str) -> AudienceIntelligence:
        data = self._extract_json(response)

        # Parse personas
        personas = []
        for p in data.get("personas", []):
            personas.append(
                Persona(
                    persona_id=p.get("persona_id", ""),
                    name=p.get("name", ""),
                    functional_jobs=p.get("functional_jobs", []),
                    emotional_jobs=p.get("emotional_jobs", []),
                    social_jobs=p.get("social_jobs", []),
                    pains=p.get("pains", []),
                    gains=p.get("gains", []),
                    triggers=p.get("triggers", []),
                    objections=p.get("objections", []),
                    decision_style=p.get("decision_style"),
                    research_depth=p.get("research_depth"),
                    decision_timeline=p.get("decision_timeline"),
                    preferred_channels=p.get("preferred_channels", []),
                    content_preferences=p.get("content_preferences", []),
                )
            )

        return AudienceIntelligence(
            personas=personas,
            primary_persona=data.get("primary_persona"),
            secondary_personas=data.get("secondary_personas", []),
            common_jobs=data.get("common_jobs", []),
            common_pains=data.get("common_pains", []),
            common_objections=data.get("common_objections", []),
            key_insights=data.get("key_insights", []),
            research_confidence=data.get("research_confidence", 0.7),
        )
