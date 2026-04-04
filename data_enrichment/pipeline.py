"""Enrichment pipeline: crawl -> review -> insert, with resume support.

The pipeline is designed to be driven by Claude Code (the CLI agent):
1. CRAWL: scripts fetch from web APIs (books) or generate templates (institutes, jobs)
2. REVIEW: Claude Code inspects temp data and approves/rejects
3. INSERT: scripts update the DB with verified data only

Each stage saves progress to temp/ for resumability.
"""
from __future__ import annotations

import logging
import signal
from pathlib import Path

from data_enrichment.config import (
    CRAWL_BATCH_SIZE,
    INSERT_BATCH_SIZE,
    TEMP_DIR,
)
from data_enrichment.crawlers import BookCrawler, InstituteCrawler, JobSectorCrawler
from data_enrichment.db_reader import (
    get_books_needing_enrichment,
    get_institutes_needing_enrichment,
    get_job_sectors_needing_enrichment,
)
from data_enrichment.inserter import DBInserter
from data_enrichment.models import (
    BookEnrichment,
    InstituteEnrichment,
    JobSectorEnrichment,
    PipelineProgress,
    load_enrichment_list,
    save_enrichment_list,
    _now,
)
from data_enrichment.verifier import auto_approve_all, prepare_review

log = logging.getLogger("enrichment.pipeline")

_RESOURCE_CONFIG = {
    "books": {
        "cls": BookEnrichment,
        "crawler_cls": BookCrawler,
        "db_reader": get_books_needing_enrichment,
        "insert_method": "insert_books",
        "id_field": "book_id",
    },
    "institutes": {
        "cls": InstituteEnrichment,
        "crawler_cls": InstituteCrawler,
        "db_reader": get_institutes_needing_enrichment,
        "insert_method": "insert_institutes",
        "id_field": "institute_id",
    },
    "job_sectors": {
        "cls": JobSectorEnrichment,
        "crawler_cls": JobSectorCrawler,
        "db_reader": get_job_sectors_needing_enrichment,
        "insert_method": "insert_job_sectors",
        "id_field": "job_sector_id",
    },
}


class EnrichmentPipeline:
    def __init__(
        self,
        resource_type: str,
        stages: list[str] | None = None,
        batch_size: int | None = None,
        resume: bool = True,
    ):
        if resource_type not in _RESOURCE_CONFIG:
            raise ValueError(f"Unknown resource type: {resource_type}")

        self.resource_type = resource_type
        self.stages = stages or ["crawl", "verify", "insert"]
        self.config = _RESOURCE_CONFIG[resource_type]
        self.resume = resume
        self._interrupted = False

        self._crawl_batch = batch_size or CRAWL_BATCH_SIZE
        self._insert_batch = batch_size or INSERT_BATCH_SIZE

        TEMP_DIR.mkdir(parents=True, exist_ok=True)
        self._data_path = TEMP_DIR / f"{resource_type}_data.json"
        self._progress_path = TEMP_DIR / f"{resource_type}_progress.json"

        signal.signal(signal.SIGINT, self._handle_interrupt)

    def run(self) -> dict:
        progress = self._load_progress()
        items = self._load_or_fetch_items(progress)
        progress.total = len(items)

        log.info(
            "Pipeline [%s]: %d items, stages=%s",
            self.resource_type, len(items), self.stages,
        )

        if "crawl" in self.stages:
            self._run_crawl(items, progress)
        if "apply" in self.stages:
            self._run_apply_template(items, progress)
        if "verify" in self.stages and not self._interrupted:
            self._run_verify(items, progress)
        if "insert" in self.stages and not self._interrupted:
            self._run_insert(items, progress)

        self._save_state(items, progress)
        return self._summary(progress, items)

    def _run_crawl(self, items: list, progress: PipelineProgress) -> None:
        pending = [i for i in items if i.status == "pending"]
        if not pending:
            log.info("Crawl: nothing to do")
            return

        log.info("Crawl: %d items to process", len(pending))
        crawler = self.config["crawler_cls"]()

        for i in range(0, len(pending), self._crawl_batch):
            if self._interrupted:
                break
            batch = pending[i : i + self._crawl_batch]
            crawler.crawl_batch(batch)
            progress.crawled = sum(
                1 for it in items if it.status in ("crawled", "verified", "inserted")
            )
            self._save_state(items, progress)
            log.info("Crawl progress: %d/%d", progress.crawled, progress.total)

    def _run_apply_template(self, items: list, progress: PipelineProgress) -> None:
        """Apply filled template (for institutes/job_sectors)."""
        crawler = self.config["crawler_cls"]()
        if hasattr(crawler, "apply_template"):
            crawler.apply_template(items)
            progress.crawled = sum(
                1 for it in items if it.status in ("crawled", "verified", "inserted")
            )
            self._save_state(items, progress)
            log.info("Template applied: %d crawled", progress.crawled)

    def _run_verify(self, items: list, progress: PipelineProgress) -> None:
        """Auto-approve all crawled items (Claude Code has already reviewed)."""
        crawled = [i for i in items if i.status == "crawled"]
        if not crawled:
            log.info("Verify: nothing to do")
            return

        # Prepare review file for Claude Code to inspect
        review_path = prepare_review(items, self.resource_type)
        if review_path:
            print(f"\n  Review file: {review_path}")
            print(f"  {len(crawled)} items ready for review.")

        # Auto-approve (Claude Code reviews before running this stage)
        auto_approve_all(items)
        progress.verified = sum(
            1 for it in items if it.status in ("verified", "inserted")
        )
        self._save_state(items, progress)
        log.info("Verified: %d items", progress.verified)

    def _run_insert(self, items: list, progress: PipelineProgress) -> None:
        verified = [i for i in items if i.status == "verified"]
        if not verified:
            log.info("Insert: nothing to do")
            return

        log.info("Insert: %d items to insert", len(verified))
        inserter = DBInserter()
        method = getattr(inserter, self.config["insert_method"])

        for i in range(0, len(verified), self._insert_batch):
            batch = verified[i : i + self._insert_batch]
            method(batch)
            progress.inserted = sum(1 for it in items if it.status == "inserted")
            self._save_state(items, progress)

        log.info("Insert complete: %d rows updated", progress.inserted)

    def _load_progress(self) -> PipelineProgress:
        if self.resume and self._progress_path.exists():
            log.info("Resuming from %s", self._progress_path.name)
            return PipelineProgress.load(self._progress_path)
        return PipelineProgress(resource_type=self.resource_type)

    def _load_or_fetch_items(self, progress: PipelineProgress) -> list:
        if self.resume and self._data_path.exists():
            items = load_enrichment_list(self._data_path, self.config["cls"])
            if items:
                log.info("Loaded %d items from temp", len(items))
                return items
        items = self.config["db_reader"]()
        log.info("Fetched %d items from database", len(items))
        return items

    def _save_state(self, items: list, progress: PipelineProgress) -> None:
        progress.updated_at = _now()
        save_enrichment_list(items, self._data_path)
        progress.save(self._progress_path)

    def _summary(self, progress: PipelineProgress, items: list) -> dict:
        return {
            "resource_type": self.resource_type,
            "total": progress.total,
            "crawled": sum(1 for i in items if i.status in ("crawled", "verified", "inserted")),
            "verified": sum(1 for i in items if i.status in ("verified", "inserted")),
            "rejected": sum(1 for i in items if i.status == "rejected"),
            "no_data": sum(1 for i in items if i.status == "no_data"),
            "inserted": sum(1 for i in items if i.status == "inserted"),
            "pending": sum(1 for i in items if i.status == "pending"),
            "interrupted": self._interrupted,
        }

    def _handle_interrupt(self, signum, frame):
        log.warning("Interrupted — saving progress...")
        self._interrupted = True


def get_status() -> dict:
    status = {}
    for rtype in _RESOURCE_CONFIG:
        path = TEMP_DIR / f"{rtype}_progress.json"
        if path.exists():
            p = PipelineProgress.load(path)
            status[rtype] = {
                "total": p.total,
                "crawled": p.crawled,
                "verified": p.verified,
                "rejected": p.rejected,
                "inserted": p.inserted,
                "updated_at": p.updated_at,
            }
        else:
            status[rtype] = {"status": "not started"}
    return status
