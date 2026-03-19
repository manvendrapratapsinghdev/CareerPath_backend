"""
sync_db.py  – Syncs data/streams.json and data/career_paths.json into the
              SQLite DB, inserting ONLY records whose slug is not yet present.
              Existing records are left completely untouched.

Usage:
    python db/sync_db.py
"""
import json
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, 'career_path.db')
DATA_DIR = os.path.join(BASE_DIR, '..', 'data')

with open(os.path.join(DATA_DIR, 'streams.json')) as f:
    streams_data = json.load(f)['streams']

with open(os.path.join(DATA_DIR, 'career_paths.json')) as f:
    nodes_data = json.load(f)['nodes']

nodes_by_slug = {n['id']: n for n in nodes_data}

# ---------------------------------------------------------------------------
conn = sqlite3.connect(DB_PATH)
conn.execute('PRAGMA foreign_keys = ON')
conn.isolation_level = None   # manual transaction control
conn.execute('BEGIN')
cur = conn.cursor()

# ── 1. Streams (INSERT OR IGNORE – never touch existing rows) ────────────────
slug_to_stream_id = {}
new_streams = 0
for s in streams_data:
    cur.execute(
        "INSERT OR IGNORE INTO streams (slug, name) VALUES (?, ?)",
        (s['id'], s['name'])
    )
    if cur.rowcount:
        new_streams += 1
    cur.execute("SELECT id FROM streams WHERE slug = ?", (s['id'],))
    slug_to_stream_id[s['id']] = cur.fetchone()[0]
print(f"  Streams  – already in DB: {len(streams_data) - new_streams}, newly inserted: {new_streams}")

# ── 2. Career categories ─────────────────────────────────────────────────────
slug_to_cat_id = {}
new_cats = 0
for s in streams_data:
    for cat_slug in s['categoryIds']:
        node = nodes_by_slug.get(cat_slug)
        if not node:
            print(f"  WARNING: category slug '{cat_slug}' not found in career_paths.json – skipped")
            continue
        cur.execute(
            "INSERT OR IGNORE INTO career_categories (slug, stream_id, name) VALUES (?, ?, ?)",
            (cat_slug, slug_to_stream_id[s['id']], node['name'])
        )
        if cur.rowcount:
            new_cats += 1
        cur.execute("SELECT id FROM career_categories WHERE slug = ?", (cat_slug,))
        slug_to_cat_id[cat_slug] = cur.fetchone()[0]
print(f"  Categories – already in DB: {len(slug_to_cat_id) - new_cats}, newly inserted: {new_cats}")

# ── 3. Career nodes – BFS level by level from each category root ─────────────
slug_to_node_id = {}
# Pre-load existing node slugs → id mapping so we can set correct parent_id
for row in cur.execute("SELECT slug, id FROM career_nodes"):
    slug_to_node_id[row[0]] = row[1]

queue = []
for cat_slug, cat_id in slug_to_cat_id.items():
    cat_node = nodes_by_slug.get(cat_slug, {})
    for child_slug in cat_node.get('childIds', []):
        queue.append({'slug': child_slug, 'parent': None, 'cat': cat_id})

new_nodes = 0
visited_queue = set(slug_to_node_id.keys())  # skip slugs already in DB during BFS traversal resolution

while queue:
    next_level = []
    for item in queue:
        slug = item['slug']
        nd = nodes_by_slug.get(slug)
        if not nd:
            continue
        is_leaf = 1 if len(nd.get('childIds', [])) == 0 else 0
        cur.execute(
            "INSERT OR IGNORE INTO career_nodes "
            "(slug, parent_id, category_id, name, is_leaf) VALUES (?, ?, ?, ?, ?)",
            (slug, item['parent'], item['cat'], nd['name'], is_leaf)
        )
        if cur.rowcount:
            new_nodes += 1
        if slug not in slug_to_node_id:
            cur.execute("SELECT id FROM career_nodes WHERE slug = ?", (slug,))
            slug_to_node_id[slug] = cur.fetchone()[0]
        nid = slug_to_node_id[slug]
        for child_slug in nd.get('childIds', []):
            if child_slug not in visited_queue:
                visited_queue.add(child_slug)
                next_level.append({'slug': child_slug, 'parent': nid, 'cat': item['cat']})
    queue = next_level

total_nodes_in_json = len(visited_queue)
print(f"  Nodes    – already in DB: {total_nodes_in_json - new_nodes}, newly inserted: {new_nodes}")

conn.execute('COMMIT')
cur.close()
conn.close()
print("\nDone – sync complete. Only missing records were inserted.")
