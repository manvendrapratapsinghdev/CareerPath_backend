"""Public routes for the infinite career-node tree.

Endpoints
---------
GET /api/streams/<stream_id>/nodes        – root nodes for a stream
GET /api/nodes/<node_id>                  – single node details
GET /api/nodes/<node_id>/children         – direct children
GET /api/nodes/<node_id>/details          – leaf resources (leaf nodes only)
"""
from flask import Blueprint, jsonify

from api.db import get_db, not_found

bp = Blueprint('public_nodes', __name__)


def _is_leaf(cur, node_id):
    cur.execute('SELECT COUNT(*) AS cnt FROM career_nodes WHERE parent_id = ?', (node_id,))
    return cur.fetchone()['cnt'] == 0


# ── Root nodes for a stream ───────────────────────────────────────────────────

@bp.route('/api/streams/<int:stream_id>/nodes', methods=['GET'])
def stream_root_nodes(stream_id):
    """Return root-level nodes (parent_id IS NULL) belonging to a stream."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM streams WHERE id = ?', (stream_id,))
    if not cur.fetchone():
        conn.close()
        return not_found('Stream not found')
    cur.execute(
        'SELECT id, slug, name, intro FROM career_nodes '
        'WHERE stream_id = ? AND parent_id IS NULL ORDER BY id',
        (stream_id,)
    )
    rows = cur.fetchall()
    result = []
    for r in rows:
        cur.execute('SELECT id FROM career_nodes WHERE parent_id = ? ORDER BY id', (r['id'],))
        child_ids = [x['id'] for x in cur.fetchall()]
        result.append({
            'id': r['id'], 'slug': r['slug'], 'name': r['name'], 'intro': r['intro'],
            'stream_id': stream_id, 'parent_id': None,
            'is_leaf': len(child_ids) == 0, 'child_ids': child_ids,
        })
    conn.close()
    return jsonify(result)


# ── Single node ───────────────────────────────────────────────────────────────

@bp.route('/api/nodes/<int:node_id>', methods=['GET'])
def get_node(node_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'SELECT id, slug, name, intro, stream_id, parent_id FROM career_nodes WHERE id = ?',
        (node_id,)
    )
    n = cur.fetchone()
    if not n:
        conn.close()
        return not_found('Node not found')
    cur.execute('SELECT id FROM career_nodes WHERE parent_id = ? ORDER BY id', (node_id,))
    child_ids = [r['id'] for r in cur.fetchall()]
    conn.close()
    return jsonify({
        'id': n['id'], 'slug': n['slug'], 'name': n['name'], 'intro': n['intro'],
        'stream_id': n['stream_id'], 'parent_id': n['parent_id'],
        'is_leaf': len(child_ids) == 0, 'child_ids': child_ids,
    })


# ── Children ──────────────────────────────────────────────────────────────────

@bp.route('/api/nodes/<int:node_id>/children', methods=['GET'])
def node_children(node_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'SELECT id, slug, name, intro, stream_id FROM career_nodes '
        'WHERE parent_id = ? ORDER BY id',
        (node_id,)
    )
    rows = cur.fetchall()
    result = []
    for r in rows:
        cur.execute('SELECT id FROM career_nodes WHERE parent_id = ? ORDER BY id', (r['id'],))
        child_ids = [x['id'] for x in cur.fetchall()]
        result.append({
            'id': r['id'], 'slug': r['slug'], 'name': r['name'], 'intro': r['intro'],
            'stream_id': r['stream_id'], 'parent_id': node_id,
            'is_leaf': len(child_ids) == 0, 'child_ids': child_ids,
        })
    conn.close()
    return jsonify(result)


# ── Leaf details ──────────────────────────────────────────────────────────────

@bp.route('/api/nodes/<int:node_id>/details', methods=['GET'])
def node_details(node_id):
    """Return books, institutes and job sectors for a leaf node."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'SELECT id, slug, name, intro FROM career_nodes WHERE id = ?', (node_id,)
    )
    node = cur.fetchone()
    if not node:
        conn.close()
        return not_found('Node not found')

    if not _is_leaf(cur, node_id):
        conn.close()
        return jsonify({'error': 'Resources are only available on leaf nodes (nodes with no children)'}), 400

    cur.execute(
        'SELECT b.id, b.title, b.author, b.url, b.description '
        'FROM books b JOIN node_books nb ON nb.book_id = b.id '
        'WHERE nb.node_id = ? ORDER BY b.title',
        (node_id,)
    )
    books = [dict(r) for r in cur.fetchall()]

    cur.execute(
        'SELECT i.id, i.name, i.city, i.website, i.description '
        'FROM institutes i JOIN node_institutes ni ON ni.institute_id = i.id '
        'WHERE ni.node_id = ? ORDER BY i.name',
        (node_id,)
    )
    institutes = [dict(r) for r in cur.fetchall()]

    cur.execute(
        'SELECT js.id, js.name, js.description '
        'FROM job_sectors js JOIN node_job_sectors njs ON njs.job_sector_id = js.id '
        'WHERE njs.node_id = ? ORDER BY js.name',
        (node_id,)
    )
    job_sectors = [dict(r) for r in cur.fetchall()]

    conn.close()
    return jsonify({
        'id': node['id'], 'slug': node['slug'], 'name': node['name'], 'intro': node['intro'],
        'books': books, 'institutes': institutes, 'job_sectors': job_sectors,
    })

