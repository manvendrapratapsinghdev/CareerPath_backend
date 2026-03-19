"""Admin routes: GET/POST/PUT/DELETE /api/admin/nodes and node resource assignments."""
import sqlite3

from flask import Blueprint, jsonify, request

from api.auth import require_admin
from api.db import get_db, not_found

bp = Blueprint('admin_nodes', __name__)


def _child_count(cur, node_id):
    cur.execute('SELECT COUNT(*) AS cnt FROM career_nodes WHERE parent_id = ?', (node_id,))
    return cur.fetchone()['cnt']


def _build_path(cur, node_id, node_name, parent_id):
    """Return breadcrumb path string for a node, e.g. 'Science > Physics > Quantum'."""
    parts = [node_name]
    pid = parent_id
    while pid is not None:
        cur.execute('SELECT name, parent_id FROM career_nodes WHERE id = ?', (pid,))
        p = cur.fetchone()
        if not p:
            break
        parts.append(p['name'])
        pid = p['parent_id']
    parts.reverse()
    return ' > '.join(parts)


# ── Leaf nodes (filter list for resource pages) ────────────────────────────────

@bp.route('/api/admin/nodes/leaves', methods=['GET'])
@require_admin
def admin_list_leaf_nodes():
    """All leaf nodes (no children) with breadcrumb path – used as filter list for resource pages.

    Optional query params:
      ?stream_id=<id>  – limit to a single stream
    """
    stream_filter = request.args.get('stream_id')
    conn = get_db()
    cur = conn.cursor()

    where = ('WHERE (SELECT COUNT(*) FROM career_nodes c WHERE c.parent_id = n.id) = 0'
             + (' AND n.stream_id = ?' if stream_filter else ''))
    params = [stream_filter] if stream_filter else []

    cur.execute(
        f'SELECT n.id, n.slug, n.name, n.stream_id, n.parent_id, s.name AS stream_name '
        f'FROM career_nodes n JOIN streams s ON s.id = n.stream_id '
        f'{where} ORDER BY s.name, n.name',
        params,
    )
    rows = cur.fetchall()
    result = [
        {
            'id': r['id'],
            'slug': r['slug'],
            'name': r['name'],
            'stream_id': r['stream_id'],
            'stream_name': r['stream_name'],
            'parent_id': r['parent_id'],
            'path': _build_path(cur, r['id'], r['name'], r['parent_id']),
        }
        for r in rows
    ]
    conn.close()
    return jsonify(result)


# ── Node CRUD ──────────────────────────────────────────────────────────────────

@bp.route('/api/admin/nodes', methods=['GET'])
@require_admin
def admin_list_nodes():
    """Flat list of all nodes. Optionally filter by ?is_leaf=true or ?stream_id=<id>."""
    leaf_filter   = request.args.get('is_leaf')
    stream_filter = request.args.get('stream_id')
    conn = get_db()
    cur = conn.cursor()

    where_parts = []
    params = []
    if stream_filter:
        where_parts.append('n.stream_id = ?')
        params.append(stream_filter)

    where_clause = ('WHERE ' + ' AND '.join(where_parts)) if where_parts else ''
    cur.execute(
        f'SELECT n.id, n.slug, n.name, n.intro, n.stream_id, n.parent_id, '
        f'       s.name AS stream_name, '
        f'       (SELECT COUNT(*) FROM career_nodes c WHERE c.parent_id = n.id) AS child_count '
        f'FROM career_nodes n JOIN streams s ON s.id = n.stream_id '
        f'{where_clause} ORDER BY n.id',
        params,
    )
    rows = cur.fetchall()
    result = [
        {**dict(r), 'is_leaf': r['child_count'] == 0}
        for r in rows
        if leaf_filter != 'true' or r['child_count'] == 0
    ]
    conn.close()
    return jsonify(result)


@bp.route('/api/admin/nodes', methods=['POST'])
@require_admin
def admin_create_node():
    data      = request.get_json(silent=True) or {}
    slug      = data.get('slug', '').strip()
    name      = data.get('name', '').strip()
    stream_id = data.get('stream_id')
    parent_id = data.get('parent_id') or None
    intro     = data.get('intro', '').strip() or None
    if not slug or not name or not stream_id:
        return jsonify({'error': 'slug, name and stream_id are required'}), 400
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(
            'INSERT INTO career_nodes (slug, name, stream_id, parent_id, intro) '
            'VALUES (?, ?, ?, ?, ?)',
            (slug, name, stream_id, parent_id, intro),
        )
        conn.commit()
        new_id = cur.lastrowid
    except sqlite3.IntegrityError as exc:
        conn.close()
        return jsonify({'error': str(exc)}), 409
    cur.execute(
        'SELECT id, slug, name, intro, stream_id, parent_id FROM career_nodes WHERE id = ?',
        (new_id,),
    )
    n = cur.fetchone()
    child_count = _child_count(cur, new_id)
    conn.close()
    return jsonify({
        'id': n['id'], 'slug': n['slug'], 'name': n['name'], 'intro': n['intro'],
        'stream_id': n['stream_id'], 'parent_id': n['parent_id'],
        'is_leaf': child_count == 0,
    }), 201


@bp.route('/api/admin/nodes/<int:node_id>', methods=['PUT'])
@require_admin
def admin_update_node(node_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'SELECT id, slug, name, intro, stream_id, parent_id FROM career_nodes WHERE id = ?',
        (node_id,),
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        return not_found('Node not found')
    slug      = data.get('slug', row['slug']) or row['slug']
    name      = data.get('name', row['name']) or row['name']
    intro     = data.get('intro', row['intro'])
    stream_id = data.get('stream_id', row['stream_id']) or row['stream_id']
    parent_id = data.get('parent_id', row['parent_id'])
    try:
        cur.execute(
            'UPDATE career_nodes SET slug=?, name=?, intro=?, stream_id=?, parent_id=? WHERE id=?',
            (slug, name, intro, stream_id, parent_id, node_id),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.close()
        return jsonify({'error': str(exc)}), 409
    cur.execute(
        'SELECT id, slug, name, intro, stream_id, parent_id FROM career_nodes WHERE id = ?',
        (node_id,),
    )
    n = cur.fetchone()
    child_count = _child_count(cur, node_id)
    conn.close()
    return jsonify({
        'id': n['id'], 'slug': n['slug'], 'name': n['name'], 'intro': n['intro'],
        'stream_id': n['stream_id'], 'parent_id': n['parent_id'],
        'is_leaf': child_count == 0,
    })


@bp.route('/api/admin/nodes/<int:node_id>', methods=['DELETE'])
@require_admin
def admin_delete_node(node_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM career_nodes WHERE id = ?', (node_id,))
    if not cur.fetchone():
        conn.close()
        return not_found('Node not found')
    cur.execute('DELETE FROM career_nodes WHERE id = ?', (node_id,))
    conn.commit()
    conn.close()
    return jsonify({'deleted': True, 'id': node_id})


# ── Resource assignments ───────────────────────────────────────────────────────

@bp.route('/api/admin/nodes/<int:node_id>/assignments', methods=['GET'])
@require_admin
def admin_get_assignments(node_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM career_nodes WHERE id = ?', (node_id,))
    if not cur.fetchone():
        conn.close()
        return not_found('Node not found')

    cur.execute(
        'SELECT b.id, b.title, b.author, b.url, b.description '
        'FROM books b JOIN node_books nb ON nb.book_id = b.id WHERE nb.node_id = ?',
        (node_id,)
    )
    books = [dict(r) for r in cur.fetchall()]

    cur.execute(
        'SELECT i.id, i.name, i.city, i.website, i.description '
        'FROM institutes i JOIN node_institutes ni ON ni.institute_id = i.id WHERE ni.node_id = ?',
        (node_id,)
    )
    institutes = [dict(r) for r in cur.fetchall()]

    cur.execute(
        'SELECT js.id, js.name, js.description '
        'FROM job_sectors js JOIN node_job_sectors njs ON njs.job_sector_id = js.id WHERE njs.node_id = ?',
        (node_id,)
    )
    job_sectors = [dict(r) for r in cur.fetchall()]

    conn.close()
    return jsonify({
        'node_id': node_id,
        'books': books,
        'institutes': institutes,
        'job_sectors': job_sectors,
    })


@bp.route('/api/admin/nodes/<int:node_id>/assignments', methods=['PUT'])
@require_admin
def admin_set_assignments(node_id):
    """Atomically replace all resource assignments for a leaf node."""
    data = request.get_json(silent=True) or {}
    try:
        book_ids   = [int(i) for i in data.get('book_ids', [])]
        inst_ids   = [int(i) for i in data.get('institute_ids', [])]
        sector_ids = [int(i) for i in data.get('job_sector_ids', [])]
    except (TypeError, ValueError):
        return jsonify({'error': 'IDs must be integers'}), 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM career_nodes WHERE id = ?', (node_id,))
    if not cur.fetchone():
        conn.close()
        return not_found('Node not found')

    if _child_count(cur, node_id) > 0:
        conn.close()
        return jsonify({'error': 'Resources can only be assigned to leaf nodes (nodes with no children)'}), 400

    cur.execute('DELETE FROM node_books WHERE node_id = ?', (node_id,))
    for bid in book_ids:
        cur.execute('INSERT OR IGNORE INTO node_books (node_id, book_id) VALUES (?, ?)', (node_id, bid))

    cur.execute('DELETE FROM node_institutes WHERE node_id = ?', (node_id,))
    for iid in inst_ids:
        cur.execute('INSERT OR IGNORE INTO node_institutes (node_id, institute_id) VALUES (?, ?)', (node_id, iid))

    cur.execute('DELETE FROM node_job_sectors WHERE node_id = ?', (node_id,))
    for sid in sector_ids:
        cur.execute('INSERT OR IGNORE INTO node_job_sectors (node_id, job_sector_id) VALUES (?, ?)', (node_id, sid))

    conn.commit()

    cur.execute(
        'SELECT b.id, b.title, b.author, b.url, b.description '
        'FROM books b JOIN node_books nb ON nb.book_id = b.id WHERE nb.node_id = ?',
        (node_id,)
    )
    books = [dict(r) for r in cur.fetchall()]

    cur.execute(
        'SELECT i.id, i.name, i.city, i.website, i.description '
        'FROM institutes i JOIN node_institutes ni ON ni.institute_id = i.id WHERE ni.node_id = ?',
        (node_id,)
    )
    institutes = [dict(r) for r in cur.fetchall()]

    cur.execute(
        'SELECT js.id, js.name, js.description '
        'FROM job_sectors js JOIN node_job_sectors njs ON njs.job_sector_id = js.id WHERE njs.node_id = ?',
        (node_id,)
    )
    job_sectors = [dict(r) for r in cur.fetchall()]

    conn.close()
    return jsonify({
        'node_id': node_id,
        'books': books,
        'institutes': institutes,
        'job_sectors': job_sectors,
    })

