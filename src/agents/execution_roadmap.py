"""Execution Roadmap Agent - Stage 7."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import (
    ExecutionRoadmap,
    Phase,
    Activity,
    Milestone,
    Dependency,
    Metric,
)


class ExecutionRoadmapAgent(BaseAgent[ExecutionRoadmap]):
    """Translates strategy into concrete execution plans."""

    @property
    def name(self) -> str:
        return "execution-roadmap"

    @property
    def stage(self) -> int:
        return 7

    def _build_prompt(self, **inputs: Any) -> str:
        strategy = inputs.get("strategy_document", {})
        if hasattr(strategy, "model_dump"):
            strategy = strategy.model_dump()

        feasibility = inputs.get("feasibility_assessment", {})
        if hasattr(feasibility, "model_dump"):
            feasibility = feasibility.model_dump()

        return f"""Create a detailed execution roadmap for this strategy.

## Strategy Document
{json.dumps(strategy, indent=2, default=str)}

## Feasibility Assessment
{json.dumps(feasibility, indent=2, default=str)}

## Instructions
1. Break down initiatives into activities
2. Map all dependencies
3. Design phases (30-60-90 or quarterly)
4. Define milestones with success criteria
5. Allocate resources to phases
6. Define KPIs for each phase
7. Build in checkpoints and review points
8. Identify critical path

## Output Format
```json
{{
    "total_duration_days": 180,
    "total_phases": 3,
    "total_milestones": 8,
    "phases": [{{
        "phase_id": "PH1",
        "name": "Foundation",
        "theme": "What this phase achieves",
        "start_day": 1,
        "end_day": 30,
        "duration": "30 days",
        "objectives": ["Objective 1"],
        "activities": [{{
            "activity_id": "A1",
            "name": "Activity name",
            "description": "What it is",
            "deliverable": "Concrete output",
            "workstream_id": "W1",
            "initiative_id": "I1",
            "owner": "Role",
            "estimated_effort": "X person-days",
            "start_day": 1,
            "end_day": 10,
            "dependencies": []
        }}],
        "milestones": [{{
            "milestone_id": "M1",
            "name": "Milestone name",
            "date": "Day 15",
            "deliverables": ["Deliverable 1"],
            "success_criteria": ["Criterion 1"],
            "owner": "Role"
        }}],
        "entry_criteria": ["What must be true to start"],
        "exit_criteria": ["What must be true to finish"],
        "resources_required": {{"team": [], "budget": "$X"}},
        "key_risks": ["Risk 1"],
        "kpis": [{{"name": "metric", "target": "value", "timeframe": "phase 1"}}]
    }}],
    "dependencies": [{{
        "dependency_id": "D1",
        "from_activity": "A1",
        "to_activity": "A2",
        "dependency_type": "finish-to-start",
        "lag_days": 0
    }}],
    "critical_path": ["A1", "A3", "A5"],
    "critical_path_duration": 90,
    "checkpoints": [{{
        "date": "Day 30",
        "purpose": "Phase gate review",
        "decision_criteria": "Go/no-go criteria"
    }}],
    "total_budget": "$X",
    "team_requirements": [{{"role": "...", "count": 1, "timing": "Phase 1"}}],
    "tool_export_format": "jira|notion|csv",
    "roadmap_confidence": 0.0-1.0
}}
```
"""

    def _parse_response(self, response: str) -> ExecutionRoadmap:
        data = self._extract_json(response)

        # Parse phases
        phases = []
        for p in data.get("phases", []):
            # Parse activities
            activities = []
            for a in p.get("activities", []):
                activities.append(
                    Activity(
                        activity_id=a.get("activity_id", ""),
                        name=a.get("name", ""),
                        description=a.get("description", ""),
                        deliverable=a.get("deliverable", ""),
                        workstream_id=a.get("workstream_id"),
                        initiative_id=a.get("initiative_id"),
                        owner=a.get("owner"),
                        estimated_effort=a.get("estimated_effort"),
                        start_day=a.get("start_day"),
                        end_day=a.get("end_day"),
                        dependencies=a.get("dependencies", []),
                    )
                )

            # Parse milestones
            milestones = []
            for m in p.get("milestones", []):
                milestones.append(
                    Milestone(
                        milestone_id=m.get("milestone_id", ""),
                        name=m.get("name", ""),
                        date=m.get("date", ""),
                        deliverables=m.get("deliverables", []),
                        success_criteria=m.get("success_criteria", []),
                        owner=m.get("owner"),
                    )
                )

            # Parse KPIs
            kpis = []
            for k in p.get("kpis", []):
                if isinstance(k, dict):
                    kpis.append(Metric(**k))

            phases.append(
                Phase(
                    phase_id=p.get("phase_id", ""),
                    name=p.get("name", ""),
                    theme=p.get("theme", ""),
                    start_day=p.get("start_day", 0),
                    end_day=p.get("end_day", 0),
                    duration=p.get("duration", ""),
                    objectives=p.get("objectives", []),
                    activities=activities,
                    milestones=milestones,
                    entry_criteria=p.get("entry_criteria", []),
                    exit_criteria=p.get("exit_criteria", []),
                    resources_required=p.get("resources_required"),
                    key_risks=p.get("key_risks", []),
                    kpis=kpis,
                )
            )

        # Parse dependencies
        dependencies = []
        for d in data.get("dependencies", []):
            dependencies.append(
                Dependency(
                    dependency_id=d.get("dependency_id", ""),
                    from_activity=d.get("from_activity", ""),
                    to_activity=d.get("to_activity", ""),
                    dependency_type=d.get("dependency_type", "finish-to-start"),
                    lag_days=d.get("lag_days", 0),
                )
            )

        return ExecutionRoadmap(
            total_duration_days=data.get("total_duration_days", 0),
            total_phases=data.get("total_phases", len(phases)),
            total_milestones=data.get("total_milestones", 0),
            phases=phases,
            dependencies=dependencies,
            critical_path=data.get("critical_path", []),
            critical_path_duration=data.get("critical_path_duration"),
            checkpoints=data.get("checkpoints", []),
            total_budget=data.get("total_budget"),
            team_requirements=data.get("team_requirements", []),
            tool_export_format=data.get("tool_export_format"),
            roadmap_confidence=data.get("roadmap_confidence", 0.7),
        )
