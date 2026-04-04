"""
Task Breakdown Agent

Converts a StructuredRequirement into ordered atomic tasks with
dependencies. Each task is self-contained and independently testable.

Standard breakdown:
  1. Migration (CRITICAL) — no dependencies
  2. Admin blueprint (HIGH) — depends on migration
  3. Public blueprint (NORMAL) — depends on migration
  4. Registration patch (LOW) — depends on blueprints
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from agents.agents.base import BaseAgent
from agents.config import BLUEPRINTS_DIR, DB_DIR
from agents.models import (
    AgentResult,
    AgentRole,
    AtomicTask,
    DBChange,
    EndpointSpec,
    ResultStatus,
    StructuredRequirement,
    TaskPriority,
)
from agents.state import PipelineState


class TaskBreakdownAgent(BaseAgent):
    role = AgentRole.TASK_BREAKDOWN

    def execute(self, task: AtomicTask | None, state: PipelineState,
                context: dict[str, Any]) -> AgentResult:
        req_data = state.structured_requirement
        if not req_data:
            return AgentResult(status=ResultStatus.FAIL, feedback="No structured requirement found")

        # Reconstruct nested dataclasses from dicts
        req_data = dict(req_data)
        req_data["endpoints"] = [EndpointSpec(**ep) for ep in req_data.get("endpoints", [])]
        req_data["db_changes"] = [DBChange(**dc) for dc in req_data.get("db_changes", [])]
        req = StructuredRequirement(**req_data)
        tasks = self._breakdown(req)

        state.atomic_tasks = [asdict(t) for t in tasks]
        state.init_task_states(tasks)
        state.save()

        return AgentResult(
            status=ResultStatus.PASS,
            artifacts={"task_count": len(tasks), "task_ids": [t.id for t in tasks]},
            feedback=f"Broke down into {len(tasks)} atomic tasks",
        )

    def _breakdown(self, req: StructuredRequirement) -> list[AtomicTask]:
        tasks: list[AtomicTask] = []
        slug = req.entity_slug
        plural = req.entity_plural

        admin_eps = [ep for ep in req.endpoints if ep.scope == "admin"]
        public_eps = [ep for ep in req.endpoints if ep.scope == "public"]

        # ── Task 1: Migration ────────────────────────────────────────────
        migration_task_id = None
        if req.db_changes:
            t = AtomicTask(
                title=f"Create {plural} database migration",
                description=f"Create migration script for {plural} table(s)",
                priority=TaskPriority.CRITICAL,
                files_to_create=[str(DB_DIR / f"add_{plural}.py")],
                acceptance_criteria=[
                    c for c in req.acceptance_criteria if "migration" in c.lower() or "table" in c.lower()
                ] or [f"Migration script creates {plural} table in SQLite"],
                db_changes=req.db_changes,
            )
            migration_task_id = t.id
            tasks.append(t)

        # ── Task 2: Admin blueprint ──────────────────────────────────────
        admin_task_id = None
        if admin_eps:
            deps = [migration_task_id] if migration_task_id else []
            t = AtomicTask(
                title=f"Create {plural} admin CRUD blueprint",
                description=f"Admin endpoints: list, create, update, delete {plural}",
                priority=TaskPriority.HIGH,
                depends_on=deps,
                files_to_create=[str(BLUEPRINTS_DIR / "admin" / f"{plural}.py")],
                acceptance_criteria=[
                    c for c in req.acceptance_criteria
                    if "admin" in c.lower() or "post" in c.lower()
                    or "put" in c.lower() or "delete" in c.lower()
                    or "401" in c or "400" in c
                ],
                edge_cases=[
                    e for e in req.edge_cases
                    if "admin" in e.lower() or "empty" in e.lower()
                    or "non-existent" in e.lower() or "jwt" in e.lower()
                ],
                endpoints=[ep for ep in req.endpoints if ep.scope == "admin"],
                validation_rules=req.validation_rules,
            )
            admin_task_id = t.id
            tasks.append(t)

        # ── Task 3: Public blueprint ─────────────────────────────────────
        public_task_id = None
        if public_eps:
            deps = [migration_task_id] if migration_task_id else []
            t = AtomicTask(
                title=f"Create {plural} public read-only blueprint",
                description=f"Public endpoints: list and get single {slug}",
                priority=TaskPriority.NORMAL,
                depends_on=deps,
                files_to_create=[str(BLUEPRINTS_DIR / "public" / f"{plural}.py")],
                acceptance_criteria=[
                    c for c in req.acceptance_criteria
                    if "get /api/" in c.lower() and "admin" not in c.lower()
                ],
                edge_cases=[
                    e for e in req.edge_cases if "404" in e.lower() or "not found" in e.lower()
                ],
                endpoints=[ep for ep in req.endpoints if ep.scope == "public"],
            )
            public_task_id = t.id
            tasks.append(t)

        # ── Task 4: Blueprint registration ───────────────────────────────
        reg_deps = [tid for tid in [admin_task_id, public_task_id] if tid]
        if reg_deps:
            t = AtomicTask(
                title=f"Register {plural} blueprints",
                description=f"Patch blueprints/__init__.py to import and register {plural} blueprints",
                priority=TaskPriority.LOW,
                depends_on=reg_deps,
                files_to_modify=[str(BLUEPRINTS_DIR / "__init__.py")],
                acceptance_criteria=[f"Blueprints for {plural} are registered and accessible"],
            )
            tasks.append(t)

        return tasks
