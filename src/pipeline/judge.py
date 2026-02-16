"""Judge/Evaluator system for AI output validation with retry logic.

This module provides:
- JudgeResult: Structured evaluation results
- OutputEvaluator: Base class for evaluating agent outputs
- JudgeAgent: AI-powered judge using LLM for evaluation
- RetryOrchestrator: Manages retry logic with feedback loop
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable

import anthropic
from pydantic import BaseModel


class Severity(str, Enum):
    """Severity levels for deficiencies."""
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"


class DeficiencyCategory(str, Enum):
    """Categories for evaluation deficiencies."""
    COMPLETENESS = "completeness"
    ACCURACY = "accuracy"
    COHERENCE = "coherence"
    ACTIONABILITY = "actionability"


class Deficiency(BaseModel):
    """A specific deficiency identified in the output."""
    category: DeficiencyCategory
    issue: str
    severity: Severity
    suggestion: str


class ScoreBreakdown(BaseModel):
    """Breakdown of scores by category."""
    completeness: int = 0  # 0-25
    accuracy: int = 0  # 0-25
    coherence: int = 0  # 0-25
    actionability: int = 0  # 0-25


class JudgeResult(BaseModel):
    """Result from evaluating an agent output."""
    score: int  # 0-100
    passed: bool
    breakdown: ScoreBreakdown
    deficiencies: list[Deficiency] = []
    feedback: str = ""
    reasoning: str = ""
    attempt: int = 1

    @property
    def has_critical_issues(self) -> bool:
        """Check if there are any critical deficiencies."""
        return any(d.severity == Severity.CRITICAL for d in self.deficiencies)

    @property
    def major_issues_count(self) -> int:
        """Count major and critical deficiencies."""
        return sum(
            1 for d in self.deficiencies
            if d.severity in (Severity.CRITICAL, Severity.MAJOR)
        )


@dataclass
class RetryContext:
    """Context for retry attempts."""
    stage_name: str
    original_input: Any
    expected_schema: dict[str, Any] | None = None
    previous_outputs: list[Any] = field(default_factory=list)
    previous_evaluations: list[JudgeResult] = field(default_factory=list)
    max_retries: int = 3
    passing_threshold: int = 75

    @property
    def attempt_number(self) -> int:
        """Current attempt number (1-indexed)."""
        return len(self.previous_outputs) + 1

    @property
    def has_retries_remaining(self) -> bool:
        """Check if more retry attempts are allowed."""
        return self.attempt_number <= self.max_retries

    def add_attempt(self, output: Any, evaluation: JudgeResult) -> None:
        """Record an attempt."""
        self.previous_outputs.append(output)
        self.previous_evaluations.append(evaluation)

    def get_feedback_history(self) -> str:
        """Get formatted feedback from all previous attempts."""
        if not self.previous_evaluations:
            return ""

        lines = ["## Previous Attempt Feedback\n"]
        for i, eval_result in enumerate(self.previous_evaluations, 1):
            lines.append(f"### Attempt {i} (Score: {eval_result.score}/100)")
            lines.append(f"**Feedback**: {eval_result.feedback}")
            if eval_result.deficiencies:
                lines.append("\n**Issues to Address**:")
                for d in eval_result.deficiencies:
                    lines.append(f"- [{d.severity.value.upper()}] {d.issue}")
                    lines.append(f"  Suggestion: {d.suggestion}")
            lines.append("")

        return "\n".join(lines)


class JudgeAgent:
    """AI-powered judge that evaluates agent outputs using an LLM."""

    def __init__(
        self,
        model: str = "claude-sonnet-4-20250514",
        template_path: Path | None = None,
    ):
        """Initialize the judge agent.

        Args:
            model: Model to use for evaluation
            template_path: Path to judge template. Defaults to built-in template.
        """
        self.model = model
        self.client = anthropic.Anthropic()

        if template_path is None:
            template_path = Path(__file__).parent.parent / "templates" / "judge-evaluator-agent.md"

        if template_path.exists():
            self.template = template_path.read_text()
        else:
            self.template = self._default_template()

    def _default_template(self) -> str:
        """Return a minimal default template."""
        return """You are an AI output evaluator. Evaluate the given output and return a JSON object with:
- score (0-100)
- passed (true if score >= threshold)
- breakdown (completeness, accuracy, coherence, actionability - each 0-25)
- deficiencies (list of issues with category, issue, severity, suggestion)
- feedback (detailed feedback for retry)
- reasoning (explanation)"""

    async def evaluate(
        self,
        stage_name: str,
        output: Any,
        expected_schema: dict[str, Any] | None = None,
        previous_feedback: str = "",
        attempt: int = 1,
        threshold: int = 75,
    ) -> JudgeResult:
        """Evaluate an agent output.

        Args:
            stage_name: Name of the pipeline stage
            output: The output to evaluate
            expected_schema: Expected output schema
            previous_feedback: Feedback from previous attempts
            attempt: Current attempt number
            threshold: Score threshold for passing

        Returns:
            JudgeResult with evaluation details
        """
        import json

        # Build evaluation prompt
        prompt = f"""Evaluate the following output from the "{stage_name}" stage.

## Attempt Number
{attempt} of 3

## Expected Output
{json.dumps(expected_schema, indent=2) if expected_schema else "No specific schema provided"}

## Actual Output
{json.dumps(output, indent=2, default=str) if isinstance(output, (dict, list)) else str(output)}

## Previous Feedback
{previous_feedback if previous_feedback else "This is the first attempt."}

## Passing Threshold
{threshold}/100

Please evaluate this output and respond with a JSON object following the format in your instructions.
"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                system=self.template,
                messages=[{"role": "user", "content": prompt}],
            )

            # Parse response
            response_text = response.content[0].text

            # Extract JSON from response
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                result_data = json.loads(json_str)

                # Build JudgeResult
                breakdown = ScoreBreakdown(
                    completeness=result_data.get("breakdown", {}).get("completeness", 0),
                    accuracy=result_data.get("breakdown", {}).get("accuracy", 0),
                    coherence=result_data.get("breakdown", {}).get("coherence", 0),
                    actionability=result_data.get("breakdown", {}).get("actionability", 0),
                )

                deficiencies = []
                for d in result_data.get("deficiencies", []):
                    try:
                        deficiencies.append(Deficiency(
                            category=DeficiencyCategory(d.get("category", "completeness")),
                            issue=d.get("issue", "Unknown issue"),
                            severity=Severity(d.get("severity", "minor")),
                            suggestion=d.get("suggestion", ""),
                        ))
                    except ValueError:
                        continue

                return JudgeResult(
                    score=result_data.get("score", 0),
                    passed=result_data.get("passed", False),
                    breakdown=breakdown,
                    deficiencies=deficiencies,
                    feedback=result_data.get("feedback", ""),
                    reasoning=result_data.get("reasoning", ""),
                    attempt=attempt,
                )

        except Exception as e:
            # Return a failing result on error
            return JudgeResult(
                score=0,
                passed=False,
                breakdown=ScoreBreakdown(),
                deficiencies=[Deficiency(
                    category=DeficiencyCategory.ACCURACY,
                    issue=f"Evaluation error: {str(e)}",
                    severity=Severity.CRITICAL,
                    suggestion="Check output format and retry",
                )],
                feedback=f"Failed to evaluate output: {str(e)}",
                reasoning="Evaluation failed due to error",
                attempt=attempt,
            )

        # Fallback
        return JudgeResult(
            score=50,
            passed=False,
            breakdown=ScoreBreakdown(
                completeness=12, accuracy=12, coherence=13, actionability=13
            ),
            feedback="Could not parse evaluation response",
            reasoning="Response parsing failed",
            attempt=attempt,
        )


class RetryOrchestrator:
    """Orchestrates retry logic with judge evaluation.

    Manages the retry loop:
    1. Execute generator function
    2. Evaluate output with judge
    3. If failed and retries remain, retry with feedback
    4. Return best result after max retries
    """

    def __init__(
        self,
        judge: JudgeAgent | None = None,
        max_retries: int = 3,
        passing_threshold: int = 75,
    ):
        """Initialize the retry orchestrator.

        Args:
            judge: JudgeAgent instance for evaluation
            max_retries: Maximum retry attempts (default: 3)
            passing_threshold: Score needed to pass (default: 75)
        """
        self.judge = judge or JudgeAgent()
        self.max_retries = max_retries
        self.passing_threshold = passing_threshold

    async def execute_with_retry(
        self,
        generator_fn: Callable[..., Any],
        stage_name: str,
        original_input: Any,
        expected_schema: dict[str, Any] | None = None,
        **generator_kwargs: Any,
    ) -> tuple[Any, JudgeResult, RetryContext]:
        """Execute a generator function with retry logic.

        Args:
            generator_fn: Async function that generates output
            stage_name: Name of the pipeline stage
            original_input: Original input to the generator
            expected_schema: Expected output schema for validation
            **generator_kwargs: Additional kwargs for generator function

        Returns:
            Tuple of (final_output, final_evaluation, retry_context)
        """
        context = RetryContext(
            stage_name=stage_name,
            original_input=original_input,
            expected_schema=expected_schema,
            max_retries=self.max_retries,
            passing_threshold=self.passing_threshold,
        )

        best_output = None
        best_evaluation = None

        while context.has_retries_remaining:
            attempt = context.attempt_number
            feedback_history = context.get_feedback_history()

            # Add feedback to generator kwargs if retry
            if feedback_history:
                generator_kwargs["previous_feedback"] = feedback_history

            # Generate output
            try:
                if "attempt" in generator_kwargs or hasattr(generator_fn, "__code__") and "attempt" in generator_fn.__code__.co_varnames:
                    generator_kwargs["attempt"] = attempt

                output = await generator_fn(original_input, **generator_kwargs)
            except Exception as e:
                # Create error output
                output = {"error": str(e), "attempt": attempt}

            # Evaluate output
            evaluation = await self.judge.evaluate(
                stage_name=stage_name,
                output=output,
                expected_schema=expected_schema,
                previous_feedback=feedback_history,
                attempt=attempt,
                threshold=self.passing_threshold,
            )

            # Record attempt
            context.add_attempt(output, evaluation)

            # Track best result
            if best_evaluation is None or evaluation.score > best_evaluation.score:
                best_output = output
                best_evaluation = evaluation

            # Check if passed
            if evaluation.passed:
                return output, evaluation, context

            # Log retry attempt
            print(f"  [Judge] Attempt {attempt}: Score {evaluation.score}/100 - {'PASS' if evaluation.passed else 'RETRY'}")
            if evaluation.deficiencies:
                print(f"    Issues: {len(evaluation.deficiencies)} ({evaluation.major_issues_count} major/critical)")

        # Return best result after all retries
        print(f"  [Judge] Max retries ({self.max_retries}) reached. Best score: {best_evaluation.score}/100")
        return best_output, best_evaluation, context

    def create_retry_prompt_suffix(self, context: RetryContext) -> str:
        """Create a prompt suffix with retry context for agents.

        Args:
            context: The retry context

        Returns:
            Formatted string to append to agent prompts
        """
        if not context.previous_evaluations:
            return ""

        lines = [
            "\n\n---",
            "## IMPORTANT: Previous Attempt Failed - Please Address Feedback",
            "",
            f"This is attempt {context.attempt_number} of {context.max_retries}.",
            "",
            context.get_feedback_history(),
            "",
            "**Please carefully address all the issues mentioned above.**",
            "**Be specific and complete in your response.**",
        ]

        return "\n".join(lines)


# Convenience functions for integration

async def evaluate_and_retry(
    generator_fn: Callable[..., Any],
    stage_name: str,
    input_data: Any,
    expected_schema: dict[str, Any] | None = None,
    max_retries: int = 3,
    passing_threshold: int = 75,
    model: str = "claude-sonnet-4-20250514",
    **kwargs: Any,
) -> tuple[Any, JudgeResult]:
    """Convenience function to evaluate and retry a generator.

    Args:
        generator_fn: Async function that generates output
        stage_name: Name of the pipeline stage
        input_data: Input data for the generator
        expected_schema: Expected output schema
        max_retries: Maximum retry attempts
        passing_threshold: Score needed to pass
        model: Model for judge evaluation
        **kwargs: Additional kwargs for generator

    Returns:
        Tuple of (final_output, final_evaluation)
    """
    judge = JudgeAgent(model=model)
    orchestrator = RetryOrchestrator(
        judge=judge,
        max_retries=max_retries,
        passing_threshold=passing_threshold,
    )

    output, evaluation, _ = await orchestrator.execute_with_retry(
        generator_fn=generator_fn,
        stage_name=stage_name,
        original_input=input_data,
        expected_schema=expected_schema,
        **kwargs,
    )

    return output, evaluation
