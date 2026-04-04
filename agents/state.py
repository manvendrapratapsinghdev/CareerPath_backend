"""
Pipeline state — JSON-persisted state for resumability.

Saved after every agent execution so the pipeline can be resumed
if interrupted.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from agents.models import (
    AgentResult,
    AtomicTask,
    HistoryEntry,
    ResultStatus,
    TaskState,
)

STATE_DIR = Path(__file__).resolve().parent
STATE_FILE = STATE_DIR / ".pipeline_state.json"


@dataclass
class PipelineState:
    """Full pipeline state — persisted to JSON after every agent run."""

    pipeline_id: str = field(default_factory=lambda: f"pipe_{uuid.uuid4().hex[:10]}")
    feature_description: str = ""
    phase: str = "idle"             # idle|requirement|task_breakdown|execution|done|failed
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    # Phase 1 output
    structured_requirement: dict | None = None

    # Phase 2 output
    atomic_tasks: list[dict] = field(default_factory=list)

    # Per-task tracking
    task_states: dict[str, dict] = field(default_factory=dict)
    current_task_id: str | None = None

    # History (append-only)
    history: list[dict] = field(default_factory=list)

    # Final result
    result: dict | None = None

    # ── Persistence ──────────────────────────────────────────────────────

    def save(self) -> None:
        self.updated_at = time.time()
        tmp = STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, default=str))
        os.replace(str(tmp), str(STATE_FILE))

    @classmethod
    def load(cls) -> PipelineState:
        if STATE_FILE.exists():
            data = json.loads(STATE_FILE.read_text())
            return cls(**data)
        return cls()

    @classmethod
    def exists(cls) -> bool:
        return STATE_FILE.exists()

    def reset(self) -> None:
        if STATE_FILE.exists():
            STATE_FILE.unlink()

    # ── Task State Management ────────────────────────────────────────────

    def get_task_state(self, task_id: str) -> TaskState:
        raw = self.task_states.get(task_id, {})
        return TaskState(**raw) if raw else TaskState(task_id=task_id)

    def set_task_state(self, ts: TaskState) -> None:
        self.task_states[ts.task_id] = asdict(ts)
        self.save()

    def init_task_states(self, tasks: list[AtomicTask]) -> None:
        for t in tasks:
            if t.id not in self.task_states:
                self.task_states[t.id] = asdict(TaskState(task_id=t.id))
        self.save()

    # ── Recording ────────────────────────────────────────────────────────

    def record(self, agent_role: str, task_id: str | None,
               action: str, detail: str) -> None:
        entry = HistoryEntry(
            timestamp=time.time(),
            agent_role=agent_role,
            task_id=task_id,
            action=action,
            detail=detail,
        )
        self.history.append(asdict(entry))
        self.save()

    def record_review(self, task_id: str, result: AgentResult) -> None:
        ts = self.get_task_state(task_id)
        ts.review_attempts += 1
        if result.status == ResultStatus.PASS:
            ts.review_status = "pass"
        else:
            ts.review_status = "fail"
            ts.review_feedback.append(result.feedback)
        self.set_task_state(ts)

    def record_qa(self, task_id: str, result: AgentResult) -> None:
        ts = self.get_task_state(task_id)
        ts.qa_attempts += 1
        if result.status == ResultStatus.PASS:
            ts.qa_status = "pass"
        else:
            ts.qa_status = "fail"
            ts.qa_feedback.append(result.feedback)
        self.set_task_state(ts)

    def mark_task_in_progress(self, task_id: str) -> None:
        ts = self.get_task_state(task_id)
        ts.status = "in_progress"
        ts.developer_attempts += 1
        self.current_task_id = task_id
        self.set_task_state(ts)

    def mark_task_committed(self, task_id: str, commit_hash: str | None = None) -> None:
        ts = self.get_task_state(task_id)
        ts.status = "committed"
        ts.commit_hash = commit_hash
        self.set_task_state(ts)

    def mark_task_failed(self, task_id: str, reason: str) -> None:
        ts = self.get_task_state(task_id)
        ts.status = "failed"
        self.set_task_state(ts)
        self.record("pipeline", task_id, "failed", reason)

    # ── Queries ──────────────────────────────────────────────────────────

    def committed_task_ids(self) -> set[str]:
        return {
            tid for tid, ts in self.task_states.items()
            if ts.get("status") == "committed"
        }

    def summary(self) -> dict[str, Any]:
        total = len(self.task_states)
        committed = sum(1 for ts in self.task_states.values() if ts.get("status") == "committed")
        failed = sum(1 for ts in self.task_states.values() if ts.get("status") == "failed")
        pending = total - committed - failed
        return {
            "pipeline_id": self.pipeline_id,
            "phase": self.phase,
            "total_tasks": total,
            "committed": committed,
            "failed": failed,
            "pending": pending,
            "current_task": self.current_task_id,
            "history_entries": len(self.history),
        }
