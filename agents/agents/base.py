"""
Base agent class — every specialized agent inherits from this.

Provides: logging, state management, prompt building, and the
execute() contract that subclasses implement.
"""

from __future__ import annotations

import logging
import os
import traceback
from abc import ABC, abstractmethod
from typing import Any

from agents.config import ProjectConfig
from agents.models import AgentResult, AgentRole, AtomicTask, ResultStatus
from agents.state import PipelineState


class BaseAgent(ABC):
    """Abstract base for all pipeline agents."""

    role: AgentRole  # set by each subclass

    def __init__(self, config: ProjectConfig) -> None:
        self.config = config
        self.log = logging.getLogger(f"agents.{self.role.value}")

    def run(self, task: AtomicTask | None, state: PipelineState,
            context: dict[str, Any] | None = None) -> AgentResult:
        """
        Execute this agent on the given task.
        Returns AgentResult with PASS, FAIL, or NEEDS_REVISION.
        """
        context = context or {}
        self.log.info("▶ [%s] starting%s",
                      self.role.value,
                      f" task {task.id}: {task.title}" if task else "")

        try:
            result = self.execute(task, state, context)
            action = "passed" if result.status == ResultStatus.PASS else "needs_revision"
            state.record(self.role.value, task.id if task else None, action, result.feedback or "OK")
            self.log.info("✓ [%s] %s", self.role.value, result.status.value)
            return result
        except Exception as exc:
            tb = traceback.format_exc()
            self.log.error("✗ [%s] failed: %s\n%s", self.role.value, exc, tb)
            state.record(self.role.value, task.id if task else None, "failed", str(exc))
            return AgentResult(status=ResultStatus.FAIL, feedback=str(exc))

    @abstractmethod
    def execute(self, task: AtomicTask | None, state: PipelineState,
                context: dict[str, Any]) -> AgentResult:
        """Subclass contract. Pure logic, no error handling needed."""

    def build_prompt(self, task: AtomicTask | None, state: PipelineState,
                     context: dict[str, Any] | None = None) -> str:
        """Build structured prompt template. Override in subclasses."""
        return ""

    # ── File I/O helpers ─────────────────────────────────────────────────

    @staticmethod
    def read_file(path: str) -> str:
        with open(path, encoding="utf-8") as f:
            return f.read()

    @staticmethod
    def write_file(path: str, content: str) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    @staticmethod
    def file_exists(path: str) -> bool:
        return os.path.isfile(path)
