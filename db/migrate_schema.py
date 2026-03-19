"""migrate_schema.py – Migrate career_path.db from the two-table hierarchy
(career_categories + career_nodes) to a single infinite-tree career_nodes table.

Run ONCE after the old DB already contains data.
Safe to re-run: if career_categories no longer exists the script exits early.

Usage:
    python db/migrate_schema.py
"""
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, 'career_path.db')

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
conn.execute('PRAGMA foreign_keys = OFF')   # allow table surgery
cur = conn.cursor()

# ── Guard: already migrated? ──────────────────────────────────────────────────
cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='career_categories'")
if not cur.fetchone():
    print("career_categories table not found – migration already applied or not needed.")
    conn.close()
    raise SystemExit(0)

# ── Read existing data ─────────────────────────────────────────────────────────
cur.execute('SELECT id, slug, stream_id, name, intro FROM career_categories ORDER BY id')
categories = [dict(r) for r in cur.fetchall()]

cur.execute('SELECT id, slug, parent_id, category_id, name, intro FROM career_nodes ORDER BY id')
old_nodes = [dict(r) for r in cur.fetchall()]

print(f"  Categories found : {len(categories)}")
print(f"  Nodes found      : {len(old_nodes)}")

# Lookup: category_id → stream_id
cat_stream = {c['id']: c['stream_id'] for c in categories}

# New IDs for category-derived root nodes start above the highest existing node ID
max_old_id = max((n['id'] for n in old_nodes), default=0)

# ── Single transaction ─────────────────────────────────────────────────────────
conn.execute('BEGIN')

# 1. Create the new career_nodes table alongside the old one
conn.execute('DROP TABLE IF EXISTS career_nodes_new')
conn.execute('''
CREATE TABLE career_nodes_new (
    id        INTEGER PRIMARY KEY,
    slug      TEXT UNIQUE NOT NULL,
    stream_id INTEGER NOT NULL REFERENCES streams(id) ON DELETE CASCADE,
    parent_id INTEGER REFERENCES career_nodes_new(id) ON DELETE CASCADE,
    name      TEXT NOT NULL,
    intro     TEXT
)
''')

# 2. Insert each category as a root node (parent_id = NULL)
cat_id_to_new_node_id = {}
next_id = max_old_id + 1
for cat in categories:
    conn.execute(
        'INSERT INTO career_nodes_new (id, slug, stream_id, parent_id, name, intro) '
        'VALUES (?, ?, ?, NULL, ?, ?)',
        (next_id, cat['slug'], cat['stream_id'], cat['name'], cat['intro'])
    )
    cat_id_to_new_node_id[cat['id']] = next_id
    next_id += 1
print(f"  Root nodes created : {len(cat_id_to_new_node_id)}")

# 3. Re-insert old nodes preserving their original IDs
#    – root nodes (parent_id IS NULL) are re-parented to the new category root node
#    – non-root nodes keep their existing parent_id (which still points to a valid node)
for node in old_nodes:
    stream_id = cat_stream[node['category_id']]
    if node['parent_id'] is None:
        parent_id = cat_id_to_new_node_id[node['category_id']]
    else:
        parent_id = node['parent_id']
    conn.execute(
        'INSERT INTO career_nodes_new (id, slug, stream_id, parent_id, name, intro) '
        'VALUES (?, ?, ?, ?, ?, ?)',
        (node['id'], node['slug'], stream_id, parent_id, node['name'], node['intro'])
    )
print(f"  Old nodes migrated : {len(old_nodes)}")

# 4. Drop old tables (FK is OFF so junction tables are unaffected)
conn.execute('DROP TABLE career_nodes')
conn.execute('DROP TABLE career_categories')

# 5. Rename new table into place
conn.execute('ALTER TABLE career_nodes_new RENAME TO career_nodes')

conn.execute('COMMIT')
print("Migration complete – career_path.db updated successfully.")
conn.execute('PRAGMA foreign_keys = ON')
conn.close()
