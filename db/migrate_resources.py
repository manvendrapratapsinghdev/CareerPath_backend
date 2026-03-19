"""
migrate_resources.py  – One-time migration from leaf_node_details JSON columns
                         to normalized books / institutes / job_sectors tables.

Run ONCE on an existing database before deploying the new API version.
Safe to run multiple times (uses INSERT OR IGNORE for deduplication).

Usage:
    python db/migrate_resources.py
"""
import json
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, 'career_path.db')

NEW_TABLES = """
CREATE TABLE IF NOT EXISTS books (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    author      TEXT,
    url         TEXT,
    description TEXT
);

CREATE TABLE IF NOT EXISTS institutes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    city        TEXT,
    website     TEXT,
    description TEXT
);

CREATE TABLE IF NOT EXISTS job_sectors (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS node_books (
    node_id  INTEGER NOT NULL REFERENCES career_nodes(id) ON DELETE CASCADE,
    book_id  INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    PRIMARY KEY (node_id, book_id)
);

CREATE TABLE IF NOT EXISTS node_institutes (
    node_id      INTEGER NOT NULL REFERENCES career_nodes(id) ON DELETE CASCADE,
    institute_id INTEGER NOT NULL REFERENCES institutes(id) ON DELETE CASCADE,
    PRIMARY KEY (node_id, institute_id)
);

CREATE TABLE IF NOT EXISTS node_job_sectors (
    node_id       INTEGER NOT NULL REFERENCES career_nodes(id) ON DELETE CASCADE,
    job_sector_id INTEGER NOT NULL REFERENCES job_sectors(id) ON DELETE CASCADE,
    PRIMARY KEY (node_id, job_sector_id)
);
"""

conn = sqlite3.connect(DB_PATH)
conn.execute('PRAGMA foreign_keys = ON')

# ── 1. Create new tables (idempotent) ────────────────────────────────────────
conn.executescript(NEW_TABLES)
print('New tables created (or already exist).')

# ── 2. Check if leaf_node_details still exists ────────────────────────────────
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='leaf_node_details'")
if not cur.fetchone():
    print('leaf_node_details table not found — nothing to migrate.')
    conn.close()
    raise SystemExit(0)

# ── 3. Read all existing rows ────────────────────────────────────────────────
cur.execute('SELECT node_id, recommended_books, institutes, job_sectors FROM leaf_node_details')
rows = cur.fetchall()
print(f'Found {len(rows)} leaf_node_details rows to migrate.')


def _parse(raw):
    if not raw:
        return []
    try:
        v = json.loads(raw)
        return v if isinstance(v, list) else [str(v)]
    except (ValueError, TypeError):
        return []


def _get_or_create_book(cur, title):
    cur.execute('SELECT id FROM books WHERE lower(title) = lower(?)', (title,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute('INSERT INTO books (title) VALUES (?)', (title,))
    return cur.lastrowid


def _get_or_create_institute(cur, name):
    cur.execute('SELECT id FROM institutes WHERE lower(name) = lower(?)', (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute('INSERT INTO institutes (name) VALUES (?)', (name,))
    return cur.lastrowid


def _get_or_create_sector(cur, name):
    cur.execute('SELECT id FROM job_sectors WHERE lower(name) = lower(?)', (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute('INSERT INTO job_sectors (name) VALUES (?)', (name,))
    return cur.lastrowid


books_assigned = 0
insts_assigned = 0
sectors_assigned = 0

conn.isolation_level = None
conn.execute('BEGIN')

for node_id, raw_books, raw_insts, raw_sectors in rows:
    for title in _parse(raw_books):
        title = str(title).strip()
        if not title:
            continue
        book_id = _get_or_create_book(cur, title)
        cur.execute(
            'INSERT OR IGNORE INTO node_books (node_id, book_id) VALUES (?, ?)',
            (node_id, book_id),
        )
        if cur.rowcount:
            books_assigned += 1

    for name in _parse(raw_insts):
        name = str(name).strip()
        if not name:
            continue
        inst_id = _get_or_create_institute(cur, name)
        cur.execute(
            'INSERT OR IGNORE INTO node_institutes (node_id, institute_id) VALUES (?, ?)',
            (node_id, inst_id),
        )
        if cur.rowcount:
            insts_assigned += 1

    for name in _parse(raw_sectors):
        name = str(name).strip()
        if not name:
            continue
        sector_id = _get_or_create_sector(cur, name)
        cur.execute(
            'INSERT OR IGNORE INTO node_job_sectors (node_id, job_sector_id) VALUES (?, ?)',
            (node_id, sector_id),
        )
        if cur.rowcount:
            sectors_assigned += 1

conn.execute('COMMIT')
print(
    f'Assigned: {books_assigned} books, {insts_assigned} institutes, '
    f'{sectors_assigned} job sectors.'
)

for table in ('books', 'institutes', 'job_sectors'):
    cur.execute(f'SELECT count(*) FROM {table}')
    print(f'  {table}: {cur.fetchone()[0]} unique entities created')

# ── 4. Drop old table ────────────────────────────────────────────────────────
conn.execute('DROP TABLE IF EXISTS leaf_node_details')
print('Dropped leaf_node_details table.')

conn.close()
print('Migration complete.')
