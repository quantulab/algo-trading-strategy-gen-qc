"""Stage executor for multi-node pipeline execution.

Handles:
- Sequential, parallel, conditional, and ensemble execution modes
- Condition evaluation for conditional nodes
- Output aggregation (merge, synthesis, voting, weighted_voting, select_first)
- Judge-based evaluation with retry logic
"""

import asyncio
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from anthropic import Anthropic
from pydantic import BaseModel

from src.models.pipeline_config import (
    AggregationStrategy,
    ConditionOperator,
    ExecutionMode,
    NodeCondition,
    NodeConfig,
    NodeResult,
    StageConfig,
    StageResult,
)
from src.models.schemas import AgentTrace
from src.pipeline.judge import JudgeAgent, JudgeResult, RetryContext


class ConditionEvaluator:
    """Evaluates runtime conditions for conditional node execution."""

    @staticmethod
    def get_nested_value(obj: Any, path: str) -> tuple[bool, Any]:
        """Get a nested value from an object using dot notation.

        Returns:
            Tuple of (found, value)
        """
        parts = path.split(".")
        current = obj

        for part in parts:
            if isinstance(current, dict):
                if part not in current:
                    return False, None
                current = current[part]
            elif isinstance(current, BaseModel):
                if not hasattr(current, part):
                    return False, None
                current = getattr(current, part)
            elif hasattr(current, part):
                current = getattr(current, part)
            else:
                return False, None

        return True, current

    @classmethod
    def evaluate(cls, condition: NodeCondition, context: dict[str, Any]) -> bool:
        """Evaluate a condition against the current context.

        Args:
            condition: The condition to evaluate
            context: Dictionary containing config, state, and other runtime values

        Returns:
            True if condition is met, False otherwise
        """
        found, value = cls.get_nested_value(context, condition.field)

        match condition.operator:
            case ConditionOperator.EXISTS:
                return found
            case ConditionOperator.NOT_EXISTS:
                return not found
            case ConditionOperator.EQ:
                return found and value == condition.value
            case ConditionOperator.NE:
                return found and value != condition.value
            case ConditionOperator.GT:
                return found and value > condition.value
            case ConditionOperator.GE:
                return found and value >= condition.value
            case ConditionOperator.LT:
                return found and value < condition.value
            case ConditionOperator.LE:
                return found and value <= condition.value
            case ConditionOperator.IN:
                return found and value in condition.value
            case ConditionOperator.NOT_IN:
                return found and value not in condition.value
            case ConditionOperator.CONTAINS:
                return found and condition.value in value
            case ConditionOperator.MATCHES:
                return found and bool(re.match(condition.value, str(value)))
            case _:
                return False


class NodeExecutor:
    """Executes a single node (agent) within a stage."""

    def __init__(
        self,
        client: Anthropic,
        templates_dir: Path,
        default_model: str = "claude-sonnet-4-20250514",
        default_max_tokens: int = 8192,
    ):
        self.client = client
        self.templates_dir = templates_dir
        self.default_model = default_model
        self.default_max_tokens = default_max_tokens
        self._template_cache: dict[str, str] = {}

    def load_template(self, template_name: str) -> str:
        """Load an agent template from file."""
        if template_name in self._template_cache:
            return self._template_cache[template_name]

        template_path = self.templates_dir / f"{template_name}.md"
        if template_path.exists():
            content = template_path.read_text()
            self._template_cache[template_name] = content
            return content

        # Fallback template
        fallback = f"You are the {template_name} agent for trading strategy generation."
        self._template_cache[template_name] = fallback
        return fallback

    async def execute(
        self,
        node: NodeConfig,
        user_prompt: str,
        context: dict[str, Any],
    ) -> NodeResult:
        """Execute a single node.

        Args:
            node: Node configuration
            user_prompt: User prompt for the agent
            context: Runtime context for condition evaluation

        Returns:
            NodeResult with output or error
        """
        started_at = datetime.now()

        # Check condition
        if node.condition:
            if not ConditionEvaluator.evaluate(node.condition, context):
                return NodeResult(
                    node_id=node.node_id,
                    success=True,
                    output=None,
                    duration_seconds=0.0,
                )

        try:
            system_prompt = self.load_template(node.template)
            model = node.model or self.default_model
            max_tokens = node.max_tokens or self.default_max_tokens

            response = self.client.messages.create(
                model=model,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )

            raw_text = response.content[0].text
            output = self._extract_json(raw_text)

            duration = (datetime.now() - started_at).total_seconds()

            return NodeResult(
                node_id=node.node_id,
                success=True,
                output=output,
                duration_seconds=duration,
                model_used=model,
                tokens_used=response.usage.input_tokens + response.usage.output_tokens,
            )

        except Exception as e:
            duration = (datetime.now() - started_at).total_seconds()
            return NodeResult(
                node_id=node.node_id,
                success=False,
                error=str(e),
                duration_seconds=duration,
            )

    def _extract_json(self, text: str) -> dict[str, Any]:
        """Extract JSON from text, handling code blocks."""
        # Try code blocks first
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

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Find JSON object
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
            raise ValueError("Could not extract JSON from response")


class OutputAggregator:
    """Aggregates outputs from multiple nodes."""

    def __init__(self, client: Anthropic, templates_dir: Path):
        self.client = client
        self.templates_dir = templates_dir
        self.node_executor = NodeExecutor(client, templates_dir)

    async def aggregate(
        self,
        stage: StageConfig,
        node_results: dict[str, NodeResult],
        context: dict[str, Any],
    ) -> Any:
        """Aggregate node outputs according to stage configuration.

        Args:
            stage: Stage configuration with aggregation settings
            node_results: Results from all executed nodes
            context: Runtime context

        Returns:
            Aggregated output
        """
        strategy = stage.aggregation.strategy

        # Filter successful results with output
        valid_results = {
            node_id: result
            for node_id, result in node_results.items()
            if result.success and result.output is not None
        }

        if not valid_results:
            return None

        match strategy:
            case AggregationStrategy.MERGE:
                return self._merge(stage, valid_results)
            case AggregationStrategy.SYNTHESIS:
                return await self._synthesize(stage, valid_results, context)
            case AggregationStrategy.VOTING:
                return self._vote(stage, valid_results)
            case AggregationStrategy.WEIGHTED_VOTING:
                return self._weighted_vote(stage, valid_results)
            case AggregationStrategy.SELECT_FIRST:
                return self._select_first(stage, valid_results)
            case _:
                return self._merge(stage, valid_results)

    def _merge(
        self, stage: StageConfig, results: dict[str, NodeResult]
    ) -> dict[str, Any]:
        """Merge all outputs into a dictionary keyed by node output_field or node_id."""
        merged = {}
        for node_id, result in results.items():
            # Find the node config to get output_field
            node_config = next(
                (n for n in stage.nodes if n.node_id == node_id), None
            )
            key = node_config.output_field if node_config and node_config.output_field else node_id
            merged[key] = result.output
        return merged

    async def _synthesize(
        self,
        stage: StageConfig,
        results: dict[str, NodeResult],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Use a synthesis agent to combine outputs."""
        if not stage.aggregation.synthesizer:
            # Fallback to merge
            return self._merge(stage, results)

        # Build synthesis prompt
        outputs_json = json.dumps(
            {node_id: result.output for node_id, result in results.items()},
            indent=2,
            default=str,
        )

        synthesis_prompt = f"""Synthesize the following outputs from multiple agents into a coherent result.

## Agent Outputs
{outputs_json}

## Instructions
Combine these outputs into a single, coherent response that:
1. Preserves key insights from all agents
2. Resolves any conflicts by taking the most well-supported position
3. Eliminates redundancy
4. Maintains the output schema expected by downstream stages

Respond with JSON.
"""

        # Create a synthetic node config for the synthesizer
        synth_node = NodeConfig(
            node_id="synthesizer",
            template=stage.aggregation.synthesizer,
        )

        result = await self.node_executor.execute(synth_node, synthesis_prompt, context)
        return result.output if result.success else self._merge(stage, results)

    def _vote(self, stage: StageConfig, results: dict[str, NodeResult]) -> Any:
        """Simple majority voting on a specific field."""
        voting_field = stage.aggregation.voting_field
        if not voting_field:
            # Return first result
            return next(iter(results.values())).output

        votes: dict[Any, int] = {}
        for result in results.values():
            if isinstance(result.output, dict) and voting_field in result.output:
                value = result.output[voting_field]
                # Make hashable
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, sort_keys=True)
                votes[value] = votes.get(value, 0) + 1

        if not votes:
            return next(iter(results.values())).output

        # Find winner
        winner = max(votes.keys(), key=lambda k: votes[k])
        vote_pct = votes[winner] / len(results)

        # Check threshold
        threshold = stage.aggregation.voting_threshold or 0.5
        if vote_pct < threshold:
            # No consensus, return first result
            return next(iter(results.values())).output

        # Try to parse back if it was JSON
        if isinstance(winner, str) and winner.startswith(("{", "[")):
            try:
                winner = json.loads(winner)
            except json.JSONDecodeError:
                pass

        # Return full output from first agent that voted for winner
        for result in results.values():
            if isinstance(result.output, dict) and voting_field in result.output:
                value = result.output[voting_field]
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, sort_keys=True)
                if value == winner:
                    return result.output

        return next(iter(results.values())).output

    def _weighted_vote(
        self, stage: StageConfig, results: dict[str, NodeResult]
    ) -> Any:
        """Weighted voting based on node weights."""
        voting_field = stage.aggregation.voting_field
        if not voting_field:
            return next(iter(results.values())).output

        # Get node weights
        node_weights = {n.node_id: n.weight for n in stage.nodes}

        votes: dict[Any, float] = {}
        for node_id, result in results.items():
            weight = node_weights.get(node_id, 1.0)
            if isinstance(result.output, dict) and voting_field in result.output:
                value = result.output[voting_field]
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, sort_keys=True)
                votes[value] = votes.get(value, 0.0) + weight

        if not votes:
            return next(iter(results.values())).output

        # Find winner
        total_weight = sum(node_weights.get(nid, 1.0) for nid in results.keys())
        winner = max(votes.keys(), key=lambda k: votes[k])
        vote_pct = votes[winner] / total_weight

        threshold = stage.aggregation.voting_threshold or 0.5
        if vote_pct < threshold:
            return next(iter(results.values())).output

        # Return full output from first agent that voted for winner
        for node_id, result in results.items():
            if isinstance(result.output, dict) and voting_field in result.output:
                value = result.output[voting_field]
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, sort_keys=True)
                if value == winner:
                    return result.output

        return next(iter(results.values())).output

    def _select_first(
        self, stage: StageConfig, results: dict[str, NodeResult]
    ) -> Any:
        """Select output from first matching node in priority order."""
        priority = stage.aggregation.select_first_priority or []

        # Check priority order first
        for node_id in priority:
            if node_id in results and results[node_id].output is not None:
                return results[node_id].output

        # Fallback to first available
        for result in results.values():
            if result.output is not None:
                return result.output

        return None


class StageExecutor:
    """Executes a complete stage with multiple nodes."""

    def __init__(
        self,
        client: Anthropic,
        templates_dir: Path,
        default_model: str = "claude-sonnet-4-20250514",
        default_max_tokens: int = 8192,
        enable_judge: bool = True,  # Enabled by default
        judge_max_retries: int = 3,
        judge_threshold: int = 75,
    ):
        self.client = client
        self.templates_dir = templates_dir
        self.node_executor = NodeExecutor(
            client, templates_dir, default_model, default_max_tokens
        )
        self.aggregator = OutputAggregator(client, templates_dir)

        # Judge configuration
        self.enable_judge = enable_judge
        self.judge_max_retries = judge_max_retries
        self.judge_threshold = judge_threshold
        self._judge: JudgeAgent | None = None

    @property
    def judge(self) -> JudgeAgent:
        """Lazy-load the judge agent."""
        if self._judge is None:
            self._judge = JudgeAgent()
        return self._judge

    async def execute(
        self,
        stage: StageConfig,
        build_prompt: callable,
        context: dict[str, Any],
    ) -> StageResult:
        """Execute a stage with all its nodes.

        Args:
            stage: Stage configuration
            build_prompt: Function to build user prompt for each node
            context: Runtime context for condition evaluation

        Returns:
            StageResult with aggregated output
        """
        started_at = datetime.now()
        result = StageResult(
            stage_id=stage.stage_id,
            stage_name=stage.name,
            success=False,
            execution_mode=stage.execution_mode,
        )

        # Check skip condition
        if stage.skip_condition:
            if ConditionEvaluator.evaluate(stage.skip_condition, context):
                result.success = True
                result.duration_seconds = 0.0
                return result

        # Get enabled nodes
        enabled_nodes = [n for n in stage.nodes if n.enabled]
        if not enabled_nodes:
            result.success = True
            result.duration_seconds = 0.0
            return result

        try:
            match stage.execution_mode:
                case ExecutionMode.SEQUENTIAL:
                    node_results = await self._execute_sequential(
                        enabled_nodes, build_prompt, context
                    )
                case ExecutionMode.PARALLEL:
                    node_results = await self._execute_parallel(
                        enabled_nodes, build_prompt, context
                    )
                case ExecutionMode.CONDITIONAL:
                    node_results = await self._execute_conditional(
                        enabled_nodes, build_prompt, context
                    )
                case ExecutionMode.ENSEMBLE:
                    node_results = await self._execute_parallel(
                        enabled_nodes, build_prompt, context
                    )
                case _:
                    node_results = await self._execute_sequential(
                        enabled_nodes, build_prompt, context
                    )

            result.node_results = {nid: r.output for nid, r in node_results.items() if r.success}
            result.nodes_executed = [nid for nid, r in node_results.items() if r.success]
            result.nodes_skipped = [nid for nid, r in node_results.items() if not r.success or r.output is None]

            # Collect errors
            for node_id, node_result in node_results.items():
                if not node_result.success and node_result.error:
                    result.errors.append(f"{node_id}: {node_result.error}")

            # Aggregate outputs
            aggregated = await self.aggregator.aggregate(stage, node_results, context)
            result.aggregated_output = aggregated
            result.success = aggregated is not None or len(enabled_nodes) == 0

        except Exception as e:
            result.errors.append(str(e))

        result.duration_seconds = (datetime.now() - started_at).total_seconds()
        return result

    async def _execute_sequential(
        self,
        nodes: list[NodeConfig],
        build_prompt: callable,
        context: dict[str, Any],
    ) -> dict[str, NodeResult]:
        """Execute nodes sequentially, passing output to next node."""
        results: dict[str, NodeResult] = {}
        chain_context = context.copy()

        for node in nodes:
            prompt = build_prompt(node, chain_context)
            result = await self.node_executor.execute(node, prompt, chain_context)
            results[node.node_id] = result

            # Add output to chain context for next node
            if result.success and result.output:
                chain_context[f"prev_{node.node_id}"] = result.output

        return results

    async def _execute_parallel(
        self,
        nodes: list[NodeConfig],
        build_prompt: callable,
        context: dict[str, Any],
    ) -> dict[str, NodeResult]:
        """Execute all nodes in parallel."""
        tasks = []
        for node in nodes:
            prompt = build_prompt(node, context)
            tasks.append(self.node_executor.execute(node, prompt, context))

        node_results = await asyncio.gather(*tasks, return_exceptions=True)

        results: dict[str, NodeResult] = {}
        for node, result in zip(nodes, node_results):
            if isinstance(result, Exception):
                results[node.node_id] = NodeResult(
                    node_id=node.node_id,
                    success=False,
                    error=str(result),
                )
            else:
                results[node.node_id] = result

        return results

    async def _execute_conditional(
        self,
        nodes: list[NodeConfig],
        build_prompt: callable,
        context: dict[str, Any],
    ) -> dict[str, NodeResult]:
        """Execute nodes whose conditions are met."""
        results: dict[str, NodeResult] = {}

        for node in nodes:
            # Check condition before execution
            should_run = True
            if node.condition:
                should_run = ConditionEvaluator.evaluate(node.condition, context)

            if should_run:
                prompt = build_prompt(node, context)
                result = await self.node_executor.execute(node, prompt, context)
                results[node.node_id] = result
            else:
                # Mark as skipped
                results[node.node_id] = NodeResult(
                    node_id=node.node_id,
                    success=True,
                    output=None,
                    duration_seconds=0.0,
                )

        return results

    async def execute_with_judge(
        self,
        stage: StageConfig,
        build_prompt: Callable[[NodeConfig, dict[str, Any]], str],
        context: dict[str, Any],
        expected_schema: dict[str, Any] | None = None,
        max_retries: int | None = None,
        threshold: int | None = None,
    ) -> tuple[StageResult, JudgeResult | None, RetryContext]:
        """Execute a stage with judge evaluation and retry logic.

        This method wraps the standard execute() with:
        1. Judge evaluation of outputs
        2. Retry with feedback if score below threshold
        3. Up to max_retries attempts

        Args:
            stage: Stage configuration
            build_prompt: Function to build user prompt for each node
            context: Runtime context for condition evaluation
            expected_schema: Expected output schema for validation
            max_retries: Override default max retries
            threshold: Override default passing threshold

        Returns:
            Tuple of (StageResult, JudgeResult, RetryContext)
        """
        max_retries = max_retries or self.judge_max_retries
        threshold = threshold or self.judge_threshold

        retry_context = RetryContext(
            stage_name=stage.name,
            original_input=context,
            expected_schema=expected_schema,
            max_retries=max_retries,
            passing_threshold=threshold,
        )

        best_result: StageResult | None = None
        best_evaluation: JudgeResult | None = None

        while retry_context.has_retries_remaining:
            attempt = retry_context.attempt_number

            # Build prompt modifier for retry feedback
            if retry_context.previous_evaluations:
                feedback = retry_context.get_feedback_history()
                # Modify context to include feedback
                retry_aware_context = context.copy()
                retry_aware_context["_judge_feedback"] = feedback
                retry_aware_context["_attempt"] = attempt
            else:
                retry_aware_context = context

            # Create a wrapped build_prompt that includes feedback
            def build_prompt_with_feedback(
                node: NodeConfig,
                ctx: dict[str, Any],
                base_prompt: str = "",
            ) -> str:
                base = build_prompt(node, ctx)
                feedback = ctx.get("_judge_feedback", "")
                if feedback:
                    base += f"\n\n---\n\n## IMPORTANT: Previous Attempt Failed\n\nAttempt {ctx.get('_attempt', 1)} of {max_retries}.\n\n{feedback}\n\n**Please address all feedback above.**"
                return base

            # Execute stage
            result = await self.execute(
                stage,
                lambda node, ctx: build_prompt_with_feedback(node, ctx),
                retry_aware_context,
            )

            # Evaluate with judge
            evaluation = await self.judge.evaluate(
                stage_name=stage.name,
                output=result.aggregated_output,
                expected_schema=expected_schema,
                previous_feedback=retry_context.get_feedback_history(),
                attempt=attempt,
                threshold=threshold,
            )

            # Record attempt
            retry_context.add_attempt(result.aggregated_output, evaluation)

            # Track best result
            if best_evaluation is None or evaluation.score > best_evaluation.score:
                best_result = result
                best_evaluation = evaluation

            # Log attempt
            status = "PASS" if evaluation.passed else "RETRY"
            print(f"  [Judge] Stage '{stage.name}' - Attempt {attempt}: Score {evaluation.score}/100 - {status}")
            if evaluation.deficiencies:
                major_count = evaluation.major_issues_count
                print(f"    Issues: {len(evaluation.deficiencies)} total ({major_count} major/critical)")

            # Check if passed
            if evaluation.passed:
                # Attach judge metadata to result
                result.judge_score = evaluation.score
                result.judge_passed = True
                result.judge_attempts = attempt
                return result, evaluation, retry_context

        # Return best result after all retries
        print(f"  [Judge] Max retries ({max_retries}) reached for '{stage.name}'. Best score: {best_evaluation.score}/100")

        # Attach judge metadata
        if best_result:
            best_result.judge_score = best_evaluation.score if best_evaluation else 0
            best_result.judge_passed = best_evaluation.passed if best_evaluation else False
            best_result.judge_attempts = max_retries

        return best_result, best_evaluation, retry_context
