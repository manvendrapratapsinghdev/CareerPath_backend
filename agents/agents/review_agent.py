"""
Code Review Agent

Reviews generated code for quality, security, and standards compliance.
Returns PASS or NEEDS_REVISION with specific feedback for the Developer.

Unlike the original ReviewAgent, this does NOT raise exceptions on critical
issues — it returns structured feedback for the retry loop.
"""

from __future__ import annotations

import os
import re
from typing import Any

from agents.agents.base import BaseAgent
from agents.models import (
    AgentResult,
    AgentRole,
    AtomicTask,
    Finding,
    ResultStatus,
    Severity,
)
from agents.state import PipelineState


class ReviewAgent(BaseAgent):
    role = AgentRole.REVIEW

    def execute(self, task: AtomicTask | None, state: PipelineState,
                context: dict[str, Any]) -> AgentResult:
        if not task:
            return AgentResult(status=ResultStatus.FAIL, feedback="No task to review")

        ts = state.get_task_state(task.id)
        all_files = ts.files_written + ts.files_modified
        findings: list[Finding] = []

        for filepath in all_files:
            if not filepath.endswith(".py") or not os.path.isfile(filepath):
                continue
            code = self.read_file(filepath)
            findings.extend(self._check_security(filepath, code))
            findings.extend(self._check_performance(filepath, code))
            findings.extend(self._check_validation(filepath, code))
            findings.extend(self._check_async_misuse(filepath, code))
            findings.extend(self._check_connection_leaks(filepath, code))
            findings.extend(self._check_consistency(filepath, code))

        # Auto-fix trivial issues
        auto_fixed = self._auto_fix(findings, all_files)

        # Determine verdict
        critical = [f for f in findings if f.severity in (Severity.CRITICAL, Severity.ERROR)]

        if critical:
            feedback_lines = ["Code review FAILED. Issues found:"]
            for f in critical:
                feedback_lines.append(f"  [{f.severity.value}] {f.category}: {f.message}")
                if f.suggestion:
                    feedback_lines.append(f"    Fix: {f.suggestion}")
            return AgentResult(
                status=ResultStatus.NEEDS_REVISION,
                feedback="\n".join(feedback_lines),
                findings=findings,
            )

        warnings = [f for f in findings if f.severity == Severity.WARNING]
        feedback = f"Code review PASSED. {len(warnings)} warnings."
        if auto_fixed:
            feedback += f" Auto-fixed: {', '.join(auto_fixed)}"

        return AgentResult(
            status=ResultStatus.PASS,
            feedback=feedback,
            findings=findings,
        )

    # ── Checks (ported from original review.py) ─────────────────────────

    def _check_security(self, filepath: str, code: str) -> list[Finding]:
        findings = []
        for match in re.findall(r"execute\(f['\"]", code):
            findings.append(Finding(
                severity=Severity.CRITICAL, category="security", file=filepath,
                message="SQL injection — f-string in execute()",
                suggestion="Use parameterized queries: execute('...WHERE id = ?', (val,))",
            ))
        for match in re.findall(r"execute\(['\"].*%s", code):
            findings.append(Finding(
                severity=Severity.CRITICAL, category="security", file=filepath,
                message="SQL injection — string formatting in execute()",
                suggestion="Use parameterized queries with ? placeholders",
            ))
        if "/admin/" in code and "require_admin" not in code:
            findings.append(Finding(
                severity=Severity.CRITICAL, category="security", file=filepath,
                message="Admin routes missing @require_admin decorator",
                suggestion="Add @require_admin to all admin mutation routes",
            ))
        for pattern in [r"password\s*=\s*['\"][^'\"]+['\"]", r"secret\s*=\s*['\"][^'\"]+['\"]"]:
            for match in re.finditer(pattern, code, re.I):
                findings.append(Finding(
                    severity=Severity.ERROR, category="security", file=filepath,
                    message=f"Hardcoded secret: {match.group()[:40]}...",
                    suggestion="Move to environment variable",
                ))
        return findings

    def _check_performance(self, filepath: str, code: str) -> list[Finding]:
        findings = []
        lines = code.split("\n")
        in_loop = False
        loop_line = 0
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith(("for ", "while ")):
                in_loop = True
                loop_line = i
            if in_loop and "execute(" in stripped:
                findings.append(Finding(
                    severity=Severity.WARNING, category="performance", file=filepath,
                    line=i, message=f"SQL inside loop (N+1) — loop at line {loop_line}",
                    suggestion="Batch queries or use JOIN/IN clause",
                ))
            if in_loop and stripped == "" and i - loop_line > 2:
                in_loop = False
        return findings

    def _check_validation(self, filepath: str, code: str) -> list[Finding]:
        findings = []
        if ("methods=['POST']" in code or "methods=['PUT']" in code):
            if "get_json" not in code:
                findings.append(Finding(
                    severity=Severity.ERROR, category="validation", file=filepath,
                    message="POST/PUT route without request body parsing",
                    suggestion="Add data = request.get_json(force=True)",
                ))
            if "get_json" in code and ".strip()" not in code:
                findings.append(Finding(
                    severity=Severity.WARNING, category="validation", file=filepath,
                    message="Input fields not stripped",
                    suggestion="Use data.get('field', '').strip()",
                ))
        return findings

    def _check_async_misuse(self, filepath: str, code: str) -> list[Finding]:
        findings = []
        if "async def" in code:
            findings.append(Finding(
                severity=Severity.ERROR, category="async", file=filepath,
                message="async def in sync Flask project",
                suggestion="Remove async — this project is synchronous",
            ))
        if "await " in code:
            findings.append(Finding(
                severity=Severity.ERROR, category="async", file=filepath,
                message="await keyword in sync Flask project",
            ))
        return findings

    def _check_connection_leaks(self, filepath: str, code: str) -> list[Finding]:
        findings = []
        opens = code.count("get_db()")
        closes = code.count("conn.close()")
        if opens > closes:
            findings.append(Finding(
                severity=Severity.WARNING, category="performance", file=filepath,
                message=f"Connection leak: {opens} get_db() but only {closes} conn.close()",
                suggestion="Add conn.close() before every return after get_db()",
            ))
        return findings

    def _check_consistency(self, filepath: str, code: str) -> list[Finding]:
        findings = []
        if "json.dumps" in code and "jsonify" not in code:
            findings.append(Finding(
                severity=Severity.WARNING, category="consistency", file=filepath,
                message="Using json.dumps instead of Flask jsonify",
                suggestion="Replace json.dumps with jsonify",
            ))
        return findings

    def _auto_fix(self, findings: list[Finding], files: list[str]) -> list[str]:
        fixed = []
        for filepath in files:
            if not filepath.endswith(".py") or not os.path.isfile(filepath):
                continue
            code = self.read_file(filepath)
            original = code
            if "json.dumps" in code and "from flask import" in code and "jsonify" in code:
                code = code.replace("json.dumps(", "jsonify(")
                fixed.append(f"{filepath}: json.dumps→jsonify")
            if code != original:
                self.write_file(filepath, code)
        return fixed
