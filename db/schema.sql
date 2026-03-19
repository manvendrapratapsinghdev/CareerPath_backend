-- ============================================================
-- Career Path Guidance - SQLite Schema
-- Hierarchy: Stream → Node (infinite multi-level tree)
-- Resources: Books, Institutes, Job Sectors (many-to-many)
-- Leaf nodes are computed dynamically (no stored is_leaf column)
-- ============================================================

CREATE TABLE IF NOT EXISTS streams (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    slug  TEXT UNIQUE NOT NULL,
    name  TEXT NOT NULL,
    intro TEXT
);

-- Infinite tree: parent_id = NULL means root node (direct child of a stream)
CREATE TABLE IF NOT EXISTS career_nodes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    slug      TEXT UNIQUE NOT NULL,
    stream_id INTEGER NOT NULL REFERENCES streams(id) ON DELETE CASCADE,
    parent_id INTEGER REFERENCES career_nodes(id) ON DELETE CASCADE,
    name      TEXT NOT NULL,
    intro     TEXT
);

-- ── Resource entities (created once, assigned to many nodes) ──────────────────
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

-- ── Many-to-many: nodes ↔ resources ─────────────────────────────────────────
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
