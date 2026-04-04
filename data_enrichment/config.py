"""Configuration constants for the data enrichment pipeline."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
PROJECT_ROOT = BASE_DIR.parent
DB_PATH = PROJECT_ROOT / "db" / "career_path.db"
TEMP_DIR = BASE_DIR / "temp"

# ── API Endpoints ────────────────────────────────────────────────────────────
GOOGLE_BOOKS_API = "https://www.googleapis.com/books/v1/volumes"
OPEN_LIBRARY_SEARCH_API = "https://openlibrary.org/search.json"

# ── Google Books (optional — Open Library is used by default) ────────────────
GOOGLE_BOOKS_API_KEY = os.getenv("GOOGLE_BOOKS_API_KEY", "")

# ── Rate Limiting ────────────────────────────────────────────────────────────
CRAWL_BATCH_SIZE = 20
CRAWL_DELAY_SECONDS = 1.0
VERIFY_BATCH_SIZE = 10
INSERT_BATCH_SIZE = 50

# ── Verification ─────────────────────────────────────────────────────────────
MIN_CONFIDENCE_SCORE = 0.7

# ── Retry ────────────────────────────────────────────────────────────────────
MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2  # seconds; exponential: 2, 4, 8
REQUEST_TIMEOUT = 15  # seconds
