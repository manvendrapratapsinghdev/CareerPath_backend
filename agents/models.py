"""
Data models for the multi-agent software development pipeline.

All models are plain dataclasses — no ORM, no framework dependency.
"""

from __future__ import annotations

import enum
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any


# ── Enums ────────────────────────────────────────────────────────────────────

class AgentRole(enum.Enum):
    REQUIREMENT = "requirement"
    TASK_BREAKDOWN = "task_breakdown"
    DEVELOPER = "developer"
    REVIEW = "review"
    QA = "qa"
    COMMIT = "commit"


class ResultStatus(enum.Enum):
    PASS = "pass"
    FAIL = "fail"
    NEEDS_REVISION = "needs_revision"


class TaskPriority(enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class Severity(enum.Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


# ── Agent Result ─────────────────────────────────────────────────────────────

@dataclass
class AgentResult:
    """Return type from every agent execution."""

    status: ResultStatus
    artifacts: dict[str, Any] = field(default_factory=dict)
    feedback: str = ""
    findings: list[Finding] = field(default_factory=list)
    files_written: list[str] = field(default_factory=list)
    files_modified: list[str] = field(default_factory=list)


# ── Finding ──────────────────────────────────────────────────────────────────

@dataclass
class Finding:
    """A single issue found by Review or QA agent."""

    severity: Severity
    category: str       # "security", "performance", "consistency", "validation"
    file: str
    line: int | None = None
    message: str = ""
    suggestion: str = ""


# ── Endpoint & DB Change (reused from original) ─────────────────────────────

@dataclass
class EndpointSpec:
    method: str         # GET, POST, PUT, DELETE
    path: str           # /api/admin/exams
    scope: str          # "public" or "admin"
    description: str = ""
    request_body: dict[str, Any] = field(default_factory=dict)
    response_body: dict[str, Any] = field(default_factory=dict)
    query_params: list[str] = field(default_factory=list)
    auth_required: bool = False


@dataclass
class DBChange:
    """A database schema change required for a feature."""

    change_type: str    # "create_table", "add_column", "create_junction"
    table: str = ""
    columns: list[str] = field(default_factory=list)
    references: dict[str, str] = field(default_factory=dict)
    sql: str = ""


# ── Structured Requirement (output of RequirementAgent) ─────────────────────

@dataclass
class StructuredRequirement:
    """Full structured requirement — output of Requirement Agent."""

    title: str = ""
    description: str = ""
    functional_requirements: list[str] = field(default_factory=list)
    non_functional_requirements: list[str] = field(default_factory=list)
    edge_cases: list[str] = field(default_factory=list)
    acceptance_criteria: list[str] = field(default_factory=list)
    endpoints: list[EndpointSpec] = field(default_factory=list)
    db_changes: list[DBChange] = field(default_factory=list)
    validation_rules: dict[str, list[str]] = field(default_factory=dict)
    affected_files: list[str] = field(default_factory=list)
    new_files: list[str] = field(default_factory=list)
    entity_name: str = ""
    entity_slug: str = ""
    entity_plural: str = ""


# ── Atomic Task (output of TaskBreakdownAgent) ──────────────────────────────

@dataclass
class AtomicTask:
    """A single atomic unit of work for the Developer agent."""

    id: str = field(default_factory=lambda: f"task_{uuid.uuid4().hex[:8]}")
    title: str = ""
    description: str = ""
    priority: TaskPriority = TaskPriority.NORMAL
    depends_on: list[str] = field(default_factory=list)
    acceptance_criteria: list[str] = field(default_factory=list)
    edge_cases: list[str] = field(default_factory=list)
    files_to_create: list[str] = field(default_factory=list)
    files_to_modify: list[str] = field(default_factory=list)

    # Populated on review/QA loop-back
    revision_feedback: str = ""
    revision_source: str = ""       # "review" or "qa"

    # Metadata from requirement
    endpoints: list[EndpointSpec] = field(default_factory=list)
    db_changes: list[DBChange] = field(default_factory=list)
    validation_rules: dict[str, list[str]] = field(default_factory=dict)


# ── Task State (per-task tracking in pipeline) ──────────────────────────────

@dataclass
class TaskState:
    """Tracks a single task's progress through the pipeline."""

    task_id: str = ""
    status: str = "pending"         # pending|in_progress|review|qa|committed|failed
    developer_attempts: int = 0
    review_status: str = "pending"  # pending|pass|fail
    review_attempts: int = 0
    review_feedback: list[str] = field(default_factory=list)
    qa_status: str = "pending"      # pending|pass|fail
    qa_attempts: int = 0
    qa_feedback: list[str] = field(default_factory=list)
    commit_hash: str | None = None
    files_written: list[str] = field(default_factory=list)
    files_modified: list[str] = field(default_factory=list)


# ── History Entry ────────────────────────────────────────────────────────────

@dataclass
class HistoryEntry:
    """Append-only log entry for pipeline execution."""

    timestamp: float = field(default_factory=time.time)
    agent_role: str = ""
    task_id: str | None = None
    action: str = ""            # executed|passed|failed|revised|committed
    detail: str = ""
