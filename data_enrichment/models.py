"""Dataclasses for enrichment records and pipeline progress."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ── Enrichment Records ───────────────────────────────────────────────────────

@dataclass
class BookEnrichment:
    book_id: int
    title: str
    author: str | None = None
    # crawled
    url: str | None = None
    description: str | None = None
    source_api: str = ""
    # status tracking
    status: str = "pending"  # pending | crawled | verified | rejected | no_data | inserted
    confidence: float = 0.0
    rejection_reason: str = ""
    crawled_at: str | None = None
    verified_at: str | None = None


@dataclass
class InstituteEnrichment:
    institute_id: int
    name: str
    city: str | None = None
    existing_website: str | None = None
    # crawled
    website: str | None = None
    description: str | None = None
    # status tracking
    status: str = "pending"
    confidence: float = 0.0
    rejection_reason: str = ""
    crawled_at: str | None = None
    verified_at: str | None = None


@dataclass
class JobSectorEnrichment:
    job_sector_id: int
    name: str
    # generated
    description: str | None = None
    # status tracking
    status: str = "pending"
    confidence: float = 0.0
    rejection_reason: str = ""
    crawled_at: str | None = None
    verified_at: str | None = None


# ── Pipeline Progress ────────────────────────────────────────────────────────

@dataclass
class PipelineProgress:
    resource_type: str  # books | institutes | job_sectors
    total: int = 0
    crawled: int = 0
    verified: int = 0
    rejected: int = 0
    inserted: int = 0
    last_processed_id: int = 0
    started_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(asdict(self), indent=2))
        self.updated_at = _now()

    @classmethod
    def load(cls, path: Path) -> PipelineProgress:
        data = json.loads(path.read_text())
        return cls(**data)


# ── Serialisation Helpers ────────────────────────────────────────────────────

def save_enrichment_list(items: list, path: Path) -> None:
    path.write_text(json.dumps([asdict(i) for i in items], indent=2, ensure_ascii=False))


def load_enrichment_list(path: Path, cls: type) -> list:
    if not path.exists():
        return []
    raw = json.loads(path.read_text())
    return [cls(**r) for r in raw]
