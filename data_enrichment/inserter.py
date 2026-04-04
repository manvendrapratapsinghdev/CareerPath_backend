"""Safe DB insertion for verified enrichment data."""
from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from data_enrichment.config import DB_PATH, TEMP_DIR
from data_enrichment.models import (
    BookEnrichment,
    InstituteEnrichment,
    JobSectorEnrichment,
)

log = logging.getLogger("enrichment.inserter")


class DBInserter:
    def __init__(self, db_path: str | Path = DB_PATH):
        self.db_path = str(db_path)

    def insert_books(self, items: list[BookEnrichment]) -> int:
        verified = [i for i in items if i.status == "verified"]
        if not verified:
            return 0

        self._backup("books", verified)

        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN")
        updated = 0

        try:
            for b in verified:
                changes = []
                params = []

                if b.url:
                    changes.append("url = CASE WHEN url IS NULL OR url = '' THEN ? ELSE url END")
                    params.append(b.url)
                if b.description:
                    changes.append("description = CASE WHEN description IS NULL OR description = '' THEN ? ELSE description END")
                    params.append(b.description)

                if not changes:
                    continue

                params.append(b.book_id)
                sql = f"UPDATE books SET {', '.join(changes)} WHERE id = ?"
                cur = conn.execute(sql, params)
                if cur.rowcount:
                    updated += 1
                    b.status = "inserted"

            conn.execute("COMMIT")
            log.info("Inserted %d/%d books", updated, len(verified))
        except Exception:
            conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

        return updated

    def insert_institutes(self, items: list[InstituteEnrichment]) -> int:
        verified = [i for i in items if i.status == "verified"]
        if not verified:
            return 0

        self._backup("institutes", verified)

        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN")
        updated = 0

        try:
            for inst in verified:
                changes = []
                params = []

                if inst.website:
                    changes.append("website = CASE WHEN website IS NULL OR website = '' THEN ? ELSE website END")
                    params.append(inst.website)
                if inst.description:
                    changes.append("description = CASE WHEN description IS NULL OR description = '' THEN ? ELSE description END")
                    params.append(inst.description)

                if not changes:
                    continue

                params.append(inst.institute_id)
                sql = f"UPDATE institutes SET {', '.join(changes)} WHERE id = ?"
                cur = conn.execute(sql, params)
                if cur.rowcount:
                    updated += 1
                    inst.status = "inserted"

            conn.execute("COMMIT")
            log.info("Inserted %d/%d institutes", updated, len(verified))
        except Exception:
            conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

        return updated

    def insert_job_sectors(self, items: list[JobSectorEnrichment]) -> int:
        verified = [i for i in items if i.status == "verified"]
        if not verified:
            return 0

        self._backup("job_sectors", verified)

        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN")
        updated = 0

        try:
            for js in verified:
                if not js.description:
                    continue

                cur = conn.execute(
                    "UPDATE job_sectors SET description = ? "
                    "WHERE id = ? AND (description IS NULL OR description = '')",
                    (js.description, js.job_sector_id),
                )
                if cur.rowcount:
                    updated += 1
                    js.status = "inserted"

            conn.execute("COMMIT")
            log.info("Inserted %d/%d job sectors", updated, len(verified))
        except Exception:
            conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

        return updated

    def _backup(self, resource_type: str, items: list) -> None:
        """Save a backup of items being inserted."""
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        path = TEMP_DIR / f"backup_{resource_type}_{ts}.json"
        from dataclasses import asdict
        path.write_text(json.dumps([asdict(i) for i in items], indent=2, ensure_ascii=False))
        log.info("Backup saved: %s", path.name)
