"""Query the SQLite database for records that need enrichment."""
import json
import sqlite3

from data_enrichment.config import DB_PATH, TEMP_DIR
from data_enrichment.models import (
    BookEnrichment,
    InstituteEnrichment,
    JobSectorEnrichment,
)

VERIFIED_PATH = TEMP_DIR / "verified_records.json"


def _load_verified() -> dict:
    """Load verified records tracking file."""
    if VERIFIED_PATH.exists():
        return json.loads(VERIFIED_PATH.read_text())
    return {}


def save_verified(verified: dict) -> None:
    """Save updated verified records."""
    VERIFIED_PATH.write_text(json.dumps(verified, indent=2))


def _connect():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def get_books_needing_enrichment() -> list[BookEnrichment]:
    """Books missing url OR description."""
    conn = _connect()
    rows = conn.execute(
        "SELECT id, title, author FROM books "
        "WHERE (url IS NULL OR url = '') OR (description IS NULL OR description = '') "
        "ORDER BY id"
    ).fetchall()
    conn.close()
    return [
        BookEnrichment(book_id=r["id"], title=r["title"], author=r["author"])
        for r in rows
    ]


def get_institutes_needing_enrichment() -> list[InstituteEnrichment]:
    """Institutes missing website OR description."""
    conn = _connect()
    rows = conn.execute(
        "SELECT id, name, city, website FROM institutes "
        "WHERE (website IS NULL OR website = '') OR (description IS NULL OR description = '') "
        "ORDER BY id"
    ).fetchall()
    conn.close()
    return [
        InstituteEnrichment(
            institute_id=r["id"],
            name=r["name"],
            city=r["city"],
            existing_website=r["website"],
        )
        for r in rows
    ]


def get_job_sectors_needing_enrichment() -> list[JobSectorEnrichment]:
    """Job sectors missing description."""
    conn = _connect()
    rows = conn.execute(
        "SELECT id, name FROM job_sectors "
        "WHERE description IS NULL OR description = '' "
        "ORDER BY id"
    ).fetchall()
    conn.close()
    return [
        JobSectorEnrichment(job_sector_id=r["id"], name=r["name"])
        for r in rows
    ]
