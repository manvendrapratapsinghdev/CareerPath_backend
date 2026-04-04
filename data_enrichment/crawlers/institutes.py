"""Institute enrichment - generates a template for Claude Code to fill."""
from __future__ import annotations

import json
import logging

from data_enrichment.config import TEMP_DIR
from data_enrichment.crawlers.base import BaseCrawler
from data_enrichment.models import InstituteEnrichment, _now

log = logging.getLogger("enrichment.crawler.institutes")


class InstituteCrawler(BaseCrawler):
    """
    Unlike books (which have a free API), institute data is best generated
    by Claude Code directly. This crawler writes a template JSON that
    Claude Code fills in with website URLs and descriptions.
    """

    def crawl_batch(self, items: list[InstituteEnrichment]) -> list[InstituteEnrichment]:
        pending = [i for i in items if i.status == "pending"]
        if not pending:
            return items

        # Write a template file for Claude Code to fill
        template_path = TEMP_DIR / "institutes_template.json"
        template = []
        for inst in pending:
            template.append({
                "institute_id": inst.institute_id,
                "name": inst.name,
                "city": inst.city,
                "existing_website": inst.existing_website,
                "website": None,       # <-- Claude Code fills this
                "description": None,   # <-- Claude Code fills this
            })

        template_path.write_text(
            json.dumps(template, indent=2, ensure_ascii=False)
        )
        log.info(
            "Template written: %s (%d institutes). "
            "Claude Code should now fill website + description fields.",
            template_path.name, len(pending),
        )
        print(f"\n  Template ready: {template_path}")
        print(f"  {len(pending)} institutes need website + description.")
        print("  Claude Code will now fill this template.\n")
        return items

    def apply_template(self, items: list[InstituteEnrichment]) -> list[InstituteEnrichment]:
        """Apply filled template back to enrichment items."""
        template_path = TEMP_DIR / "institutes_template.json"
        if not template_path.exists():
            log.warning("No template found at %s", template_path)
            return items

        filled = json.loads(template_path.read_text())
        filled_map = {r["institute_id"]: r for r in filled}

        for inst in items:
            if inst.status != "pending":
                continue
            r = filled_map.get(inst.institute_id)
            if not r:
                continue

            if not inst.existing_website and r.get("website"):
                inst.website = r["website"]
            elif inst.existing_website:
                inst.website = inst.existing_website

            if r.get("description"):
                inst.description = r["description"]
                inst.status = "crawled"
                inst.crawled_at = _now()
                log.info("Filled: %s", inst.name)
            else:
                inst.status = "no_data"

        return items
