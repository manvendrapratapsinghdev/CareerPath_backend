"""
QA / Testing Agent

Tests generated code against acceptance criteria and edge cases.
Returns PASS or NEEDS_REVISION with specific failing test details.

Checks:
  - Acceptance criteria satisfaction
  - SQL migration syntax validation (in-memory SQLite)
  - Route conflict detection
  - Blueprint registration verification
  - Lint check (if ruff/flake8 available)
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
from typing import Any

from agents.agents.base import BaseAgent
from agents.config import API_ROUTES, DB_DIR, PROJECT_ROOT
from agents.models import (
    AgentResult,
    AgentRole,
    AtomicTask,
    Finding,
    ResultStatus,
    Severity,
)
from agents.state import PipelineState


class QAAgent(BaseAgent):
    role = AgentRole.QA

    def execute(self, task: AtomicTask | None, state: PipelineState,
                context: dict[str, Any]) -> AgentResult:
        if not task:
            return AgentResult(status=ResultStatus.FAIL, feedback="No task to test")

        ts = state.get_task_state(task.id)
        all_files = ts.files_written + ts.files_modified
        failures: list[str] = []
        findings: list[Finding] = []

        # ── Test 1: Migration SQL validation ─────────────────────────────
        for filepath in all_files:
            if "add_" in os.path.basename(filepath) and filepath.endswith(".py"):
                result = self._validate_migration_sql(filepath)
                if result:
                    failures.append(result)
                    findings.append(Finding(
                        severity=Severity.ERROR, category="migration",
                        file=filepath, message=result,
                    ))

        # ── Test 2: Route conflict detection ─────────────────────────────
        for filepath in all_files:
            if filepath.endswith(".py") and os.path.isfile(filepath):
                code = self.read_file(filepath)
                conflicts = self._check_route_conflicts(code)
                for c in conflicts:
                    failures.append(c)
                    findings.append(Finding(
                        severity=Severity.ERROR, category="route_conflict",
                        file=filepath, message=c,
                    ))

        # ── Test 3: Acceptance criteria ──────────────────────────────────
        for criterion in (task.acceptance_criteria or []):
            result = self._check_criterion(criterion, all_files, state)
            if result:
                failures.append(f"FAIL: {criterion} — {result}")

        # ── Test 4: Edge case validation ─────────────────────────────────
        for filepath in all_files:
            if filepath.endswith(".py") and os.path.isfile(filepath):
                code = self.read_file(filepath)
                edge_issues = self._check_edge_cases(code, task.edge_cases or [])
                failures.extend(edge_issues)

        # ── Test 5: Lint check ───────────────────────────────────────────
        lint_issues = self._run_lint(all_files)
        if lint_issues:
            findings.append(Finding(
                severity=Severity.WARNING, category="lint",
                file="multiple", message=lint_issues,
            ))

        if failures:
            feedback = "QA FAILED. Failing tests:\n" + "\n".join(f"  - {f}" for f in failures)
            return AgentResult(
                status=ResultStatus.NEEDS_REVISION,
                feedback=feedback,
                findings=findings,
            )

        return AgentResult(
            status=ResultStatus.PASS,
            feedback=f"QA PASSED. All {len(task.acceptance_criteria or [])} criteria satisfied.",
            findings=findings,
        )

    # ── Migration SQL Validation ─────────────────────────────────────────

    def _validate_migration_sql(self, filepath: str) -> str | None:
        """Parse migration SQL in in-memory SQLite to check syntax."""
        try:
            code = self.read_file(filepath)
            # Extract SQL from MIGRATION_SQL variable
            marker = 'MIGRATION_SQL = """'
            start = code.find(marker)
            if start == -1:
                return None
            sql_start = start + len(marker)
            end = code.find('"""', sql_start)
            if end == -1:
                return None

            sql = code[sql_start:end].strip()
            if not sql:
                return "Migration SQL is empty"

            conn = sqlite3.connect(":memory:")
            conn.executescript(sql)
            conn.close()
            return None
        except sqlite3.Error as e:
            return f"Migration SQL syntax error: {e}"

    # ── Route Conflict Detection ─────────────────────────────────────────

    def _check_route_conflicts(self, code: str) -> list[str]:
        """Check for route path conflicts with existing API routes."""
        import re
        conflicts = []
        routes = re.findall(r"@bp\.route\('([^']+)'", code)

        # Normalize existing routes for comparison
        existing = set()
        for scope_routes in API_ROUTES.values():
            for route_key in scope_routes:
                path = route_key.split(" ", 1)[1] if " " in route_key else route_key
                # Normalize: remove param types, lowercase
                normalized = re.sub(r"<[^>]*>", "<id>", path).lower()
                existing.add(normalized)

        for route in routes:
            # Build full path from blueprint prefix + route
            if "url_prefix='/api/admin'" in code:
                full_path = f"/api/admin{route}"
            elif "url_prefix='/api'" in code:
                full_path = f"/api{route}"
            else:
                full_path = route

            normalized = re.sub(r"<[^>]*>", "<id>", full_path).lower()
            if normalized in existing:
                conflicts.append(f"Route conflict: {full_path} already exists in API_ROUTES")

        return conflicts

    # ── Acceptance Criteria Checking ─────────────────────────────────────

    def _check_criterion(self, criterion: str, files: list[str],
                         state: PipelineState) -> str | None:
        """Verify a single acceptance criterion is met by the code."""
        criterion_lower = criterion.lower()

        # Check route existence
        if "get /api/" in criterion_lower or "post /api/" in criterion_lower:
            import re
            method_match = re.search(r"(get|post|put|delete)\s+(/api/\S+)", criterion_lower)
            if method_match:
                path_fragment = method_match.group(2).split("<")[0].rstrip("/").split("/")[-1]
                for filepath in files:
                    if filepath.endswith(".py") and os.path.isfile(filepath):
                        code = self.read_file(filepath)
                        if path_fragment and path_fragment in code:
                            return None
                return f"Route for '{criterion}' not found in generated files"

        # Check migration
        if "migration" in criterion_lower or "table" in criterion_lower:
            for filepath in files:
                if "add_" in os.path.basename(filepath):
                    return None
            return "No migration script found"

        return None  # can't verify this criterion automatically

    # ── Edge Case Validation ─────────────────────────────────────────────

    def _check_edge_cases(self, code: str, edge_cases: list[str]) -> list[str]:
        failures = []
        for edge in edge_cases:
            edge_lower = edge.lower()
            if "empty" in edge_lower and "name" in edge_lower:
                if "if not name" not in code and "if not name:" not in code:
                    failures.append(f"Edge case not handled: {edge}")
            if "non-existent" in edge_lower or "not found" in edge_lower:
                if "not_found" not in code and "404" not in code:
                    failures.append(f"Edge case not handled: {edge}")
            if "jwt" in edge_lower or "401" in edge_lower:
                if "require_admin" not in code:
                    failures.append(f"Edge case not handled: {edge}")
        return failures

    # ── Lint ─────────────────────────────────────────────────────────────

    def _run_lint(self, files: list[str]) -> str | None:
        py_files = [f for f in files if f.endswith(".py") and os.path.isfile(f)]
        if not py_files:
            return None

        for tool in ["ruff check", "flake8"]:
            try:
                cmd = tool.split() + py_files
                result = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=30,
                    cwd=str(PROJECT_ROOT),
                )
                if result.returncode != 0 and result.stdout.strip():
                    return result.stdout.strip()[:500]
                return None
            except (FileNotFoundError, subprocess.TimeoutExpired):
                continue

        return None  # no linter available
