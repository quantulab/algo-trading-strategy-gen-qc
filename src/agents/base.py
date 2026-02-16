"""Base agent class for all pipeline agents."""

import json
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, TypeVar, Generic

from anthropic import Anthropic
from pydantic import BaseModel

from src.models.schemas import AgentTrace


T = TypeVar("T", bound=BaseModel)


class AgentResult(BaseModel, Generic[T]):
    """Result from an agent execution."""
    success: bool
    output: T | None = None
    error: str | None = None
    trace: AgentTrace | None = None
    raw_response: str | None = None


class BaseAgent(ABC, Generic[T]):
    """Base class for all pipeline agents.

    Each agent:
    1. Loads its prompt template from src/templates/
    2. Processes input according to its stage
    3. Returns typed output using Pydantic models
    """

    def __init__(
        self,
        client: Anthropic | None = None,
        model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 8192,
    ):
        self.client = client or Anthropic()
        self.model = model
        self.max_tokens = max_tokens
        self._template: str | None = None

    @property
    @abstractmethod
    def name(self) -> str:
        """Agent name (e.g., 'idea-normalization')."""
        ...

    @property
    @abstractmethod
    def stage(self) -> int:
        """Pipeline stage number (1-10)."""
        ...

    @property
    def template_path(self) -> Path:
        """Path to the agent's prompt template."""
        return Path(__file__).parent.parent / "templates" / f"{self.name}-agent.md"

    def load_template(self) -> str:
        """Load the agent's prompt template."""
        if self._template is None:
            if self.template_path.exists():
                self._template = self.template_path.read_text()
            else:
                # Fallback to basic system prompt
                self._template = self._default_template()
        return self._template

    def _default_template(self) -> str:
        """Default template if file not found."""
        return f"""You are the {self.name} agent in a strategy generation pipeline.

Your role is to process the input according to your stage ({self.stage}) and produce structured output.

Always respond with valid JSON that matches the expected output schema.
"""

    @abstractmethod
    def _build_prompt(self, **inputs: Any) -> str:
        """Build the user prompt from inputs."""
        ...

    @abstractmethod
    def _parse_response(self, response: str) -> T:
        """Parse the model response into the output type."""
        ...

    def _extract_json(self, text: str) -> dict[str, Any]:
        """Extract JSON from model response, handling markdown code blocks."""
        # Try to find JSON in code blocks first
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            if end > start:
                text = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            if end > start:
                text = text[start:end].strip()

        # Try to parse as JSON
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to find any JSON object in the text
            for i, char in enumerate(text):
                if char == "{":
                    depth = 0
                    for j, c in enumerate(text[i:], i):
                        if c == "{":
                            depth += 1
                        elif c == "}":
                            depth -= 1
                            if depth == 0:
                                try:
                                    return json.loads(text[i : j + 1])
                                except json.JSONDecodeError:
                                    continue
            raise ValueError(f"Could not parse JSON from response: {text[:500]}...")

    async def run(self, **inputs: Any) -> AgentResult[T]:
        """Execute the agent and return results."""
        started_at = datetime.now()
        trace = AgentTrace(
            agent_name=self.name,
            stage=self.stage,
            started_at=started_at.isoformat(),
            status="running",
            input_summary=str(inputs)[:200],
        )

        try:
            # Build prompts
            system_prompt = self.load_template()
            user_prompt = self._build_prompt(**inputs)

            # Call the model
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )

            raw_response = response.content[0].text

            # Parse response
            output = self._parse_response(raw_response)

            # Update trace
            completed_at = datetime.now()
            trace.completed_at = completed_at.isoformat()
            trace.duration_seconds = (completed_at - started_at).total_seconds()
            trace.status = "completed"
            trace.output_summary = str(output)[:200] if output else None

            return AgentResult(
                success=True,
                output=output,
                trace=trace,
                raw_response=raw_response,
            )

        except Exception as e:
            completed_at = datetime.now()
            trace.completed_at = completed_at.isoformat()
            trace.duration_seconds = (completed_at - started_at).total_seconds()
            trace.status = "failed"
            trace.error = str(e)

            return AgentResult(
                success=False,
                error=str(e),
                trace=trace,
            )

    def run_sync(self, **inputs: Any) -> AgentResult[T]:
        """Synchronous version of run."""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self.run(**inputs))
