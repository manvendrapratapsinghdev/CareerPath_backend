"""Verification helpers for Claude Code to review crawled data.

Claude Code (the CLI agent) IS the verifier. These functions prepare
review batches and apply approval/rejection decisions.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

from data_enrichment.config import TEMP_DIR
from data_enrichment.models import (
    BookEnrichment,
    InstituteEnrichment,
    JobSectorEnrichment,
    _now,
)

log = logging.getLogger("enrichment.verifier")


def prepare_review(items: list, resource_type: str) -> Path:
    """Write crawled items to a review file for Claude Code to inspect."""
    crawled = [i for i in items if getattr(i, "status", "") == "crawled"]
    if not crawled:
        log.info("Nothing to review for %s", resource_type)
        return None

    review_path = TEMP_DIR / f"{resource_type}_review.json"

    if resource_type == "books":
        data = [
            {
                "book_id": b.book_id,
                "title": b.title,
                "author": b.author,
                "url": b.url,
                "description": (b.description or "")[:300],
                "source_api": b.source_api,
            }
            for b in crawled
        ]
    elif resource_type == "institutes":
        data = [
            {
                "institute_id": i.institute_id,
                "name": i.name,
                "city": i.city,
                "website": i.website,
                "description": (i.description or "")[:300],
            }
            for i in crawled
        ]
    elif resource_type == "job_sectors":
        data = [
            {
                "job_sector_id": j.job_sector_id,
                "name": j.name,
                "description": (j.description or "")[:300],
            }
            for j in crawled
        ]
    else:
        return None

    review_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    log.info("Review file: %s (%d items)", review_path.name, len(data))
    return review_path


def apply_approvals(
    items: list,
    approved_ids: list[int],
    rejected: dict[int, str] | None = None,
    id_field: str = "book_id",
) -> list:
    """Mark items as verified or rejected based on Claude Code's review.

    Args:
        items: full enrichment list
        approved_ids: list of IDs that passed review
        rejected: optional {id: reason} for rejected items
        id_field: the ID field name on the dataclass
    """
    rejected = rejected or {}
    approved_set = set(approved_ids)

    for item in items:
        if item.status != "crawled":
            continue
        item_id = getattr(item, id_field)
        if item_id in approved_set:
            item.status = "verified"
            item.confidence = 1.0
            item.verified_at = _now()
        elif item_id in rejected:
            item.status = "rejected"
            item.confidence = 0.0
            item.rejection_reason = rejected[item_id]
            item.verified_at = _now()

    verified = sum(1 for i in items if i.status == "verified")
    rej_count = sum(1 for i in items if i.status == "rejected")
    log.info("Applied: %d verified, %d rejected", verified, rej_count)
    return items


def auto_approve_all(items: list) -> list:
    """Approve all crawled items (use after Claude Code has reviewed)."""
    for item in items:
        if item.status == "crawled":
            item.status = "verified"
            item.confidence = 1.0
            item.verified_at = _now()
    return items
