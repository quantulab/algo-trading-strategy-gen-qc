"""Packaging & Export Agent - Stage 10."""

import json
from typing import Any
from datetime import datetime

from src.agents.base import BaseAgent
from src.models.schemas import PackagedOutputs


class PackagingExportAgent(BaseAgent[PackagedOutputs]):
    """Packages strategy into multiple output formats."""

    @property
    def name(self) -> str:
        return "packaging-export"

    @property
    def stage(self) -> int:
        return 10

    def _build_prompt(self, **inputs: Any) -> str:
        # Serialize all inputs
        serialized = {}
        for key, value in inputs.items():
            if hasattr(value, "model_dump"):
                serialized[key] = value.model_dump()
            else:
                serialized[key] = value

        output_formats = inputs.get("output_formats", ["markdown", "json", "executive_summary"])

        return f"""Package the validated strategy into the requested output formats.

## Validated Strategy Artifacts
{json.dumps(serialized, indent=2, default=str)}

## Requested Formats
{output_formats}

## Instructions
1. Generate comprehensive markdown document
2. Create structured JSON specification
3. Produce executive slide outline (if requested)
4. Write standalone executive summary
5. Ensure content consistency across formats
6. Track word counts

## Output Format
```json
{{
    "markdown_document": "# Strategy Title\\n\\n## Executive Summary\\n...(full markdown document)",
    "json_spec": {{
        "metadata": {{"id": "...", "title": "...", "version": "1.0"}},
        "goals": [...],
        "target": {...},
        "pillars": [...],
        "initiatives": [...],
        "roadmap": {...},
        "risks": [...],
        "metrics": [...]
    }},
    "yaml_spec": "metadata:\\n  title: ...\\n...",
    "slide_outline": [{{
        "slide_number": 1,
        "title": "Title Slide",
        "content": {{...}},
        "speaker_notes": "..."
    }}],
    "executive_summary": "# Executive Summary\\n\\n2-3 paragraphs...",
    "generated_at": "{datetime.now().isoformat()}",
    "formats_produced": ["markdown", "json", "executive_summary"],
    "word_counts": {{
        "markdown_document": 5000,
        "executive_summary": 500
    }},
    "content_consistency": "verified",
    "format_compliance": "verified"
}}
```

IMPORTANT: For markdown_document and executive_summary, include the FULL content, not placeholders.
"""

    def _parse_response(self, response: str) -> PackagedOutputs:
        data = self._extract_json(response)

        return PackagedOutputs(
            markdown_document=data.get("markdown_document"),
            json_spec=data.get("json_spec"),
            yaml_spec=data.get("yaml_spec"),
            slide_outline=data.get("slide_outline"),
            executive_summary=data.get("executive_summary"),
            generated_at=data.get("generated_at", datetime.now().isoformat()),
            formats_produced=data.get("formats_produced", []),
            word_counts=data.get("word_counts", {}),
            content_consistency=data.get("content_consistency", "verified"),
            format_compliance=data.get("format_compliance", "verified"),
        )
