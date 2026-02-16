"""Validation & Coherence Agent - Stage 9."""

import json
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import (
    ValidationReport,
    ValidationIssue,
    EditRecommendation,
    Severity,
)


class ValidationCoherenceAgent(BaseAgent[ValidationReport]):
    """Validates consistency across all artifacts."""

    @property
    def name(self) -> str:
        return "validation-coherence"

    @property
    def stage(self) -> int:
        return 9

    def _build_prompt(self, **inputs: Any) -> str:
        # Serialize all inputs
        serialized = {}
        for key, value in inputs.items():
            if hasattr(value, "model_dump"):
                serialized[key] = value.model_dump()
            else:
                serialized[key] = value

        return f"""Validate consistency and coherence across all strategy artifacts.

## All Artifacts
{json.dumps(serialized, indent=2, default=str)}

## Instructions
1. Check goal alignment across all artifacts
2. Verify metrics consistency with goals
3. Validate timeline feasibility
4. Confirm resource requirements match
5. Check logical reasoning flow
6. Validate assumptions are consistent
7. Verify completeness
8. Flag all issues with severity
9. Suggest specific, surgical edits (not rewrites)

Be thorough. Check EVERYTHING.

## Output Format
```json
{{
    "overall_status": "pass|pass_with_issues|fail",
    "consistency_score": 0.0-1.0,
    "goal_alignment": {{
        "status": "pass|issues",
        "findings": ["..."]
    }},
    "metrics_consistency": {{
        "status": "pass|issues",
        "findings": ["..."]
    }},
    "timeline_consistency": {{
        "status": "pass|issues",
        "findings": ["..."]
    }},
    "resource_consistency": {{
        "status": "pass|issues",
        "findings": ["..."]
    }},
    "logic_check": {{
        "status": "pass|issues",
        "findings": ["..."]
    }},
    "completeness_check": {{
        "status": "pass|issues",
        "missing_elements": ["..."]
    }},
    "issues": [{{
        "issue_id": "V1",
        "category": "goal_alignment|metrics|timeline|resource|logic|assumption|completeness",
        "severity": "critical|significant|minor",
        "description": "What's wrong",
        "location_artifact": "Which artifact",
        "location_section": "Which section",
        "evidence": "How we found it",
        "suggested_edit": "Specific fix"
    }}],
    "critical_issues": 1,
    "significant_issues": 3,
    "minor_issues": 5,
    "edit_recommendations": [{{
        "edit_id": "E1",
        "resolves_issues": ["V1", "V2"],
        "priority": 1,
        "artifact": "strategy_document",
        "section": "success_metrics",
        "current_text": "Exact current text",
        "suggested_text": "Exact suggested replacement",
        "rationale": "Why this edit"
    }}],
    "required_actions": ["Must fix before proceeding"],
    "sign_off_checklist": [{{
        "item": "Goals consistent across artifacts",
        "status": "pass|fail"
    }}]
}}
```
"""

    def _parse_response(self, response: str) -> ValidationReport:
        data = self._extract_json(response)

        # Parse issues
        issues = []
        for i in data.get("issues", []):
            issues.append(
                ValidationIssue(
                    issue_id=i.get("issue_id", ""),
                    category=i.get("category", ""),
                    severity=Severity(i.get("severity", "minor")),
                    description=i.get("description", ""),
                    location_artifact=i.get("location_artifact", ""),
                    location_section=i.get("location_section", ""),
                    evidence=i.get("evidence"),
                    suggested_edit=i.get("suggested_edit"),
                )
            )

        # Parse edit recommendations
        edits = []
        for e in data.get("edit_recommendations", []):
            edits.append(
                EditRecommendation(
                    edit_id=e.get("edit_id", ""),
                    resolves_issues=e.get("resolves_issues", []),
                    priority=e.get("priority", 1),
                    artifact=e.get("artifact", ""),
                    section=e.get("section", ""),
                    current_text=e.get("current_text", ""),
                    suggested_text=e.get("suggested_text", ""),
                    rationale=e.get("rationale", ""),
                )
            )

        return ValidationReport(
            overall_status=data.get("overall_status", "pass"),
            consistency_score=data.get("consistency_score", 0.8),
            goal_alignment=data.get("goal_alignment"),
            metrics_consistency=data.get("metrics_consistency"),
            timeline_consistency=data.get("timeline_consistency"),
            resource_consistency=data.get("resource_consistency"),
            logic_check=data.get("logic_check"),
            completeness_check=data.get("completeness_check"),
            issues=issues,
            critical_issues=data.get("critical_issues", 0),
            significant_issues=data.get("significant_issues", 0),
            minor_issues=data.get("minor_issues", 0),
            edit_recommendations=edits,
            required_actions=data.get("required_actions", []),
            sign_off_checklist=data.get("sign_off_checklist", []),
        )
