"""Domain Research Agent - Stage 3 (Parallel)."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import (
    DomainIntelligence,
    MarketStructure,
    Trend,
    Playbook,
    Pitfall,
    RiskLevel,
    Severity,
)


class DomainResearchAgent(BaseAgent[DomainIntelligence]):
    """Gathers domain knowledge, market landscape, trends, and benchmarks."""

    @property
    def name(self) -> str:
        return "domain-research"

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

        return f"""Research the domain and market landscape for this strategic context.

## Requirements Context
{json.dumps(requirements, indent=2, default=str)}

## Normalized Brief
{json.dumps(normalized, indent=2, default=str)}

## Instructions
1. Analyze the market structure (size, growth, concentration)
2. Identify key players and their positioning
3. Map the value chain and margin distribution
4. Identify macro and domain-specific trends
5. Compile relevant benchmarks
6. Document proven playbooks for this domain
7. Catalog common pitfalls and failure modes

## Output Format
```json
{{
    "market_structure": {{
        "market_size": {{"tam": "...", "sam": "...", "som": "..."}},
        "growth_rate": "X% CAGR",
        "structure_type": "fragmented|consolidated|oligopoly",
        "maturity_stage": "emerging|growth|mature|declining",
        "entry_barriers": ["barrier 1", "barrier 2"]
    }},
    "key_players": [{{
        "name": "Company",
        "type": "incumbent|challenger|disruptor|niche",
        "market_share": "X%",
        "key_strength": "...",
        "key_weakness": "..."
    }}],
    "value_chain": {{
        "stages": ["stage1", "stage2"],
        "highest_margin_stage": "...",
        "disruption_points": ["..."]
    }},
    "trends": [{{
        "trend": "Trend name",
        "category": "technology|economic|regulatory|social|competitive",
        "direction": "accelerating|stable|decelerating",
        "impact": "high|medium|low",
        "timeframe": "1-2 years",
        "evidence": "...",
        "confidence": 0.0-1.0
    }}],
    "benchmarks": [{{
        "metric": "metric name",
        "median": "value",
        "top_quartile": "value",
        "source": "..."
    }}],
    "playbooks": [{{
        "name": "Playbook name",
        "description": "...",
        "when_to_use": ["condition 1"],
        "when_to_avoid": ["condition 1"],
        "success_examples": ["example 1"],
        "failure_examples": ["example 1"]
    }}],
    "pitfalls": [{{
        "pitfall": "Pitfall name",
        "description": "...",
        "frequency": "common|occasional|rare",
        "severity": "critical|significant|minor",
        "avoidance": "...",
        "warning_signs": ["sign 1"]
    }}],
    "key_findings": [{{
        "finding": "...",
        "implication": "...",
        "confidence": 0.0-1.0
    }}],
    "research_confidence": 0.0-1.0
}}
```
"""

    def _parse_response(self, response: str) -> DomainIntelligence:
        data = self._extract_json(response)

        # Parse market structure
        market_structure = None
        if data.get("market_structure"):
            ms = data["market_structure"]
            market_structure = MarketStructure(
                market_size=ms.get("market_size"),
                growth_rate=ms.get("growth_rate"),
                structure_type=ms.get("structure_type"),
                maturity_stage=ms.get("maturity_stage"),
                entry_barriers=ms.get("entry_barriers", []),
            )

        # Parse trends
        trends = []
        for t in data.get("trends", []):
            trends.append(
                Trend(
                    trend=t.get("trend", ""),
                    category=t.get("category", ""),
                    direction=t.get("direction", "stable"),
                    impact=RiskLevel(t.get("impact", "medium")),
                    timeframe=t.get("timeframe", ""),
                    evidence=t.get("evidence", ""),
                    confidence=t.get("confidence", 0.7),
                )
            )

        # Parse playbooks
        playbooks = []
        for p in data.get("playbooks", []):
            playbooks.append(
                Playbook(
                    name=p.get("name", ""),
                    description=p.get("description", ""),
                    when_to_use=p.get("when_to_use", []),
                    when_to_avoid=p.get("when_to_avoid", []),
                    success_examples=p.get("success_examples", []),
                    failure_examples=p.get("failure_examples", []),
                )
            )

        # Parse pitfalls
        pitfalls = []
        for p in data.get("pitfalls", []):
            pitfalls.append(
                Pitfall(
                    pitfall=p.get("pitfall", ""),
                    description=p.get("description", ""),
                    frequency=p.get("frequency", "occasional"),
                    severity=Severity(p.get("severity", "significant")),
                    avoidance=p.get("avoidance", ""),
                    warning_signs=p.get("warning_signs", []),
                )
            )

        return DomainIntelligence(
            market_structure=market_structure,
            key_players=data.get("key_players", []),
            value_chain=data.get("value_chain"),
            trends=trends,
            benchmarks=data.get("benchmarks", []),
            playbooks=playbooks,
            pitfalls=pitfalls,
            key_findings=data.get("key_findings", []),
            research_confidence=data.get("research_confidence", 0.7),
        )
