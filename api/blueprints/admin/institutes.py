"""Admin routes: GET/POST/PUT/DELETE /api/admin/institutes"""
from flask import Blueprint, jsonify, request

from api.auth import require_admin
from api.db import get_db, not_found

bp = Blueprint('admin_institutes', __name__)


@bp.route('/api/admin/institutes', methods=['GET'])
@require_admin
def admin_list_institutes():
    """List all institutes. Optional ?node_id=<id> filters to institutes assigned to that leaf node."""
    node_id = request.args.get('node_id')
    conn = get_db()
    cur = conn.cursor()
    if node_id:
        cur.execute(
            'SELECT i.id, i.name, i.city, i.website, i.description '
            'FROM institutes i JOIN node_institutes ni ON ni.institute_id = i.id '
            'WHERE ni.node_id = ? ORDER BY i.name',
            (node_id,),
        )
    else:
        cur.execute('SELECT id, name, city, website, description FROM institutes ORDER BY name')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)


@bp.route('/api/admin/institutes', methods=['POST'])
@require_admin
def admin_create_institute():
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'name is required'}), 400
    city    = data.get('city', '').strip() or None
    website = data.get('website', '').strip() or None
    desc    = data.get('description', '').strip() or None
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'INSERT INTO institutes (name, city, website, description) VALUES (?, ?, ?, ?)',
        (name, city, website, desc),
    )
    conn.commit()
    new_id = cur.lastrowid
    cur.execute('SELECT id, name, city, website, description FROM institutes WHERE id = ?', (new_id,))
    result = dict(cur.fetchone())
    conn.close()
    return jsonify(result), 201


@bp.route('/api/admin/institutes/<int:inst_id>', methods=['PUT'])
@require_admin
def admin_update_institute(inst_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, name, city, website, description FROM institutes WHERE id = ?', (inst_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return not_found('Institute not found')
    name    = data.get('name', row['name']) or row['name']
    city    = data.get('city', row['city'])
    website = data.get('website', row['website'])
    desc    = data.get('description', row['description'])
    cur.execute(
        'UPDATE institutes SET name=?, city=?, website=?, description=? WHERE id=?',
        (name, city, website, desc, inst_id),
    )
    conn.commit()
    cur.execute('SELECT id, name, city, website, description FROM institutes WHERE id = ?', (inst_id,))
    result = dict(cur.fetchone())
    conn.close()
    return jsonify(result)


@bp.route('/api/admin/institutes/<int:inst_id>', methods=['DELETE'])
@require_admin
def admin_delete_institute(inst_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM institutes WHERE id = ?', (inst_id,))
    if not cur.fetchone():
        conn.close()
        return not_found('Institute not found')
    cur.execute('DELETE FROM institutes WHERE id = ?', (inst_id,))
    conn.commit()
    conn.close()
    return jsonify({'deleted': True, 'id': inst_id})
