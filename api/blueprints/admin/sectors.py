"""Admin routes: GET/POST/PUT/DELETE /api/admin/job_sectors"""
from flask import Blueprint, jsonify, request

from api.auth import require_admin
from api.db import get_db, not_found

bp = Blueprint('admin_sectors', __name__)


@bp.route('/api/admin/job_sectors', methods=['GET'])
@require_admin
def admin_list_job_sectors():
    """List all job sectors. Optional ?node_id=<id> filters to sectors assigned to that leaf node."""
    node_id = request.args.get('node_id')
    conn = get_db()
    cur = conn.cursor()
    if node_id:
        cur.execute(
            'SELECT js.id, js.name, js.description '
            'FROM job_sectors js JOIN node_job_sectors njs ON njs.job_sector_id = js.id '
            'WHERE njs.node_id = ? ORDER BY js.name',
            (node_id,),
        )
    else:
        cur.execute('SELECT id, name, description FROM job_sectors ORDER BY name')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)


@bp.route('/api/admin/job_sectors', methods=['POST'])
@require_admin
def admin_create_job_sector():
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'name is required'}), 400
    desc = data.get('description', '').strip() or None
    conn = get_db()
    cur = conn.cursor()
    cur.execute('INSERT INTO job_sectors (name, description) VALUES (?, ?)', (name, desc))
    conn.commit()
    new_id = cur.lastrowid
    cur.execute('SELECT id, name, description FROM job_sectors WHERE id = ?', (new_id,))
    result = dict(cur.fetchone())
    conn.close()
    return jsonify(result), 201


@bp.route('/api/admin/job_sectors/<int:sector_id>', methods=['PUT'])
@require_admin
def admin_update_job_sector(sector_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, name, description FROM job_sectors WHERE id = ?', (sector_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return not_found('Job sector not found')
    name = data.get('name', row['name']) or row['name']
    desc = data.get('description', row['description'])
    cur.execute(
        'UPDATE job_sectors SET name=?, description=? WHERE id=?', (name, desc, sector_id)
    )
    conn.commit()
    cur.execute('SELECT id, name, description FROM job_sectors WHERE id = ?', (sector_id,))
    result = dict(cur.fetchone())
    conn.close()
    return jsonify(result)


@bp.route('/api/admin/job_sectors/<int:sector_id>', methods=['DELETE'])
@require_admin
def admin_delete_job_sector(sector_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM job_sectors WHERE id = ?', (sector_id,))
    if not cur.fetchone():
        conn.close()
        return not_found('Job sector not found')
    cur.execute('DELETE FROM job_sectors WHERE id = ?', (sector_id,))
    conn.commit()
    conn.close()
    return jsonify({'deleted': True, 'id': sector_id})
