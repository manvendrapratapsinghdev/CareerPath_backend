"""
TeamLead — the master orchestrator with retry loops and strict gating.

Drives the full pipeline: requirement → breakdown → per-task (dev → review → QA → commit).
Review and QA loop back to Developer on failure (max 3 iterations each).
"""

from __future__ import annotations

import logging
import time
from dataclasses import asdict
from typing import Any

from agents.agents import (
    CommitAgent,
    DeveloperAgent,
    QAAgent,
    RequirementAgent,
    ReviewAgent,
    TaskBreakdownAgent,
)
from agents.config import ProjectConfig
from agents.models import (
    AgentRole,
    AtomicTask,
    DBChange,
    EndpointSpec,
    ResultStatus,
)


def _reconstruct_task(data: dict) -> AtomicTask:
    """Reconstruct AtomicTask from dict, handling nested dataclasses."""
    d = dict(data)
    d["endpoints"] = [EndpointSpec(**ep) if isinstance(ep, dict) else ep for ep in d.get("endpoints", [])]
    d["db_changes"] = [DBChange(**dc) if isinstance(dc, dict) else dc for dc in d.get("db_changes", [])]
    # Convert priority string back to enum
    priority = d.get("priority")
    if isinstance(priority, str):
        from agents.models import TaskPriority
        d["priority"] = TaskPriority(priority)
    return AtomicTask(**d)
from agents.state import PipelineState

log = logging.getLogger("agents.pipeline")


class PipelineError(Exception):
    """Raised when a pipeline stage fails irrecoverably."""


class TeamLead:
    """
    The master orchestrator. Drives tasks through the pipeline
    with retry loops and strict gating.
    """

    def __init__(self, config: ProjectConfig | None = None):
        self.config = config or ProjectConfig.load()
        self.agents = {
            AgentRole.REQUIREMENT: RequirementAgent(self.config),
            AgentRole.TASK_BREAKDOWN: TaskBreakdownAgent(self.config),
            AgentRole.DEVELOPER: DeveloperAgent(self.config),
            AgentRole.REVIEW: ReviewAgent(self.config),
            AgentRole.QA: QAAgent(self.config),
            AgentRole.COMMIT: CommitAgent(self.config),
        }

    def run(self, feature_description: str, resume: bool = False) -> dict[str, Any]:
        """Full pipeline execution."""
        start = time.time()

        # Load or create state
        if resume and PipelineState.exists():
            state = PipelineState.load()
            log.info("Resuming pipeline %s from phase: %s", state.pipeline_id, state.phase)
        else:
            state = PipelineState()
            state.feature_description = feature_description
            state.save()
            log.info("Starting pipeline %s", state.pipeline_id)

        try:
            # Phase 1: Requirement Understanding
            if state.phase in ("idle", "requirement"):
                state.phase = "requirement"
                state.save()
                log.info("═" * 60)
                log.info("  Phase 1: Requirement Understanding")
                log.info("═" * 60)

                result = self.agents[AgentRole.REQUIREMENT].run(None, state)
                if result.status != ResultStatus.PASS:
                    raise PipelineError(f"Requirement agent failed: {result.feedback}")
                state.phase = "task_breakdown"
                state.save()

            # Phase 2: Task Breakdown
            if state.phase == "task_breakdown":
                log.info("═" * 60)
                log.info("  Phase 2: Task Breakdown")
                log.info("═" * 60)

                result = self.agents[AgentRole.TASK_BREAKDOWN].run(None, state)
                if result.status != ResultStatus.PASS:
                    raise PipelineError(f"Task breakdown failed: {result.feedback}")
                if not state.atomic_tasks:
                    raise PipelineError("No atomic tasks produced")
                state.phase = "execution"
                state.save()

            # Phase 3: Per-task execution
            if state.phase == "execution":
                log.info("═" * 60)
                log.info("  Phase 3: Task Execution (%d tasks)", len(state.atomic_tasks))
                log.info("═" * 60)

                for task_data in state.atomic_tasks:
                    task = _reconstruct_task(task_data)
                    ts = state.get_task_state(task.id)

                    # Skip already committed tasks (for resume)
                    if ts.status == "committed":
                        log.info("  Skipping (already committed): %s", task.title)
                        continue

                    self._execute_task(task, state)

                state.phase = "done"
                state.save()

        except PipelineError as e:
            state.phase = "failed"
            state.record("pipeline", None, "failed", str(e))
            state.save()
            log.error("Pipeline FAILED: %s", e)
            raise

        elapsed = time.time() - start
        result = state.summary()
        result["elapsed_seconds"] = round(elapsed, 1)
        state.result = result
        state.save()

        log.info("═" * 60)
        log.info("  Pipeline COMPLETE in %.1fs", elapsed)
        log.info("═" * 60)

        return result

    def _execute_task(self, task: AtomicTask, state: PipelineState) -> None:
        """Execute a single task: Developer → Review loop → QA loop → Commit."""
        log.info("─" * 50)
        log.info("  Task: %s", task.title)
        log.info("─" * 50)

        # Gate: check dependencies
        committed = state.committed_task_ids()
        for dep_id in task.depends_on:
            if dep_id not in committed:
                raise PipelineError(
                    f"Task {task.id} depends on {dep_id} which is not committed"
                )

        # Step A: Developer writes code
        state.mark_task_in_progress(task.id)
        task.revision_feedback = ""
        task.revision_source = ""
        dev_result = self.agents[AgentRole.DEVELOPER].run(task, state)

        if dev_result.status == ResultStatus.FAIL:
            state.mark_task_failed(task.id, dev_result.feedback)
            raise PipelineError(f"Developer failed: {dev_result.feedback}")

        # Step B: Review loop
        review_pass = False
        for attempt in range(self.config.review_max_loops):
            log.info("  Review attempt %d/%d", attempt + 1, self.config.review_max_loops)
            review_result = self.agents[AgentRole.REVIEW].run(task, state)
            state.record_review(task.id, review_result)

            if review_result.status == ResultStatus.PASS:
                review_pass = True
                log.info("  ✓ Review PASSED")
                break

            log.info("  ✗ Review NEEDS_REVISION — sending feedback to Developer")
            task.revision_feedback = review_result.feedback
            task.revision_source = "review"
            self.agents[AgentRole.DEVELOPER].run(task, state)

        if not review_pass:
            state.mark_task_failed(task.id, "Review failed after max loops")
            raise PipelineError(
                f"Task '{task.title}' failed review after {self.config.review_max_loops} attempts"
            )

        # Step C: QA loop
        qa_pass = False
        for attempt in range(self.config.qa_max_loops):
            log.info("  QA attempt %d/%d", attempt + 1, self.config.qa_max_loops)
            qa_result = self.agents[AgentRole.QA].run(task, state)
            state.record_qa(task.id, qa_result)

            if qa_result.status == ResultStatus.PASS:
                qa_pass = True
                log.info("  ✓ QA PASSED")
                break

            log.info("  ✗ QA NEEDS_REVISION — sending feedback to Developer")
            task.revision_feedback = qa_result.feedback
            task.revision_source = "qa"
            self.agents[AgentRole.DEVELOPER].run(task, state)

            # Re-verify review after QA fix
            re_review = self.agents[AgentRole.REVIEW].run(task, state)
            state.record_review(task.id, re_review)
            if re_review.status != ResultStatus.PASS:
                log.info("  ✗ Re-review failed after QA fix — fixing review issues")
                task.revision_feedback = re_review.feedback
                task.revision_source = "review"
                self.agents[AgentRole.DEVELOPER].run(task, state)

        if not qa_pass:
            state.mark_task_failed(task.id, "QA failed after max loops")
            raise PipelineError(
                f"Task '{task.title}' failed QA after {self.config.qa_max_loops} attempts"
            )

        # Step D: Commit (gated)
        log.info("  Committing task...")
        commit_result = self.agents[AgentRole.COMMIT].run(task, state)

        if commit_result.status != ResultStatus.PASS:
            state.mark_task_failed(task.id, commit_result.feedback)
            raise PipelineError(f"Commit failed: {commit_result.feedback}")

        log.info("  ✓ Task COMMITTED: %s", task.title)

    def plan(self, feature_description: str) -> dict[str, Any]:
        """Dry-run: requirement + breakdown only, no code changes."""
        state = PipelineState()
        state.feature_description = feature_description

        req_result = self.agents[AgentRole.REQUIREMENT].run(None, state)
        if req_result.status != ResultStatus.PASS:
            return {"error": req_result.feedback}

        breakdown_result = self.agents[AgentRole.TASK_BREAKDOWN].run(None, state)
        if breakdown_result.status != ResultStatus.PASS:
            return {"error": breakdown_result.feedback}

        return {
            "requirement": state.structured_requirement,
            "tasks": state.atomic_tasks,
            "task_count": len(state.atomic_tasks),
        }
