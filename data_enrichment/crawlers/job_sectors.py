"""Job sector enrichment - generates a template for Claude Code to fill."""
from __future__ import annotations

import json
import logging

from data_enrichment.config import TEMP_DIR
from data_enrichment.crawlers.base import BaseCrawler
from data_enrichment.models import JobSectorEnrichment, _now

log = logging.getLogger("enrichment.crawler.job_sectors")


class JobSectorCrawler(BaseCrawler):
    """
    Job sector descriptions are conceptual — not crawlable from web APIs.
    Claude Code generates them directly by filling a template JSON.
    """

    def crawl_batch(self, items: list[JobSectorEnrichment]) -> list[JobSectorEnrichment]:
        pending = [i for i in items if i.status == "pending"]
        if not pending:
            return items

        template_path = TEMP_DIR / "job_sectors_template.json"
        template = []
        for js in pending:
            template.append({
                "job_sector_id": js.job_sector_id,
                "name": js.name,
                "description": None,  # <-- Claude Code fills this
            })

        template_path.write_text(
            json.dumps(template, indent=2, ensure_ascii=False)
        )
        log.info(
            "Template written: %s (%d sectors). "
            "Claude Code should now fill description fields.",
            template_path.name, len(pending),
        )
        print(f"\n  Template ready: {template_path}")
        print(f"  {len(pending)} job sectors need descriptions.")
        print("  Claude Code will now fill this template.\n")
        return items

    def apply_template(self, items: list[JobSectorEnrichment]) -> list[JobSectorEnrichment]:
        """Apply filled template back to enrichment items."""
        template_path = TEMP_DIR / "job_sectors_template.json"
        if not template_path.exists():
            log.warning("No template found at %s", template_path)
            return items

        filled = json.loads(template_path.read_text())
        filled_map = {r["job_sector_id"]: r for r in filled}

        for js in items:
            if js.status != "pending":
                continue
            r = filled_map.get(js.job_sector_id)
            if not r:
                continue

            if r.get("description"):
                js.description = r["description"]
                js.status = "crawled"
                js.crawled_at = _now()
                log.info("Filled: %s", js.name)
            else:
                js.status = "no_data"

        return items
