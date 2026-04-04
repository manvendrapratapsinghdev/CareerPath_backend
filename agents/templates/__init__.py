"""
Code generation templates.

These are plain Python string templates (not Jinja2) to keep dependencies minimal.
The CodeGenAgent uses them as fallback patterns when generating boilerplate.
"""

# ── Admin blueprint template ─────────────────────────────────────────────────

ADMIN_BLUEPRINT_TEMPLATE = '''\
"""{docstring}"""
from flask import Blueprint, jsonify, request

from api.auth import require_admin
from api.db import get_db, not_found

bp = Blueprint('{bp_name}', __name__, url_prefix='/api/admin')


@bp.route('/{plural}', methods=['GET'])
@require_admin
def admin_list_{plural}():
    conn = get_db()
    rows = conn.execute('SELECT * FROM {plural} ORDER BY id').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@bp.route('/{plural}', methods=['POST'])
@require_admin
def admin_create_{slug}():
    data = request.get_json(force=True)
    name = data.get('name', '').strip()
    if not name:
        return jsonify({{'error': 'name is required'}}), 400
{optional_parse}
    conn = get_db()
    cur = conn.execute(
        'INSERT INTO {plural} ({col_list}) VALUES ({placeholders})',
        ({val_tuple},)
    )
    conn.commit()
    new_id = cur.lastrowid
    row = conn.execute('SELECT * FROM {plural} WHERE id = ?', (new_id,)).fetchone()
    conn.close()
    return jsonify(dict(row)), 201


@bp.route('/{plural}/<int:{slug}_id>', methods=['PUT'])
@require_admin
def admin_update_{slug}({slug}_id):
    conn = get_db()
    row = conn.execute('SELECT * FROM {plural} WHERE id = ?', ({slug}_id,)).fetchone()
    if not row:
        conn.close()
        return not_found('{entity} not found')
    data = request.get_json(force=True)
    name = data.get('name', '').strip()
    if not name:
        conn.close()
        return jsonify({{'error': 'name is required'}}), 400
{optional_parse_update}
    conn.execute(
        'UPDATE {plural} SET {set_clause} WHERE id = ?',
        ({update_vals}, {slug}_id)
    )
    conn.commit()
    updated = conn.execute('SELECT * FROM {plural} WHERE id = ?', ({slug}_id,)).fetchone()
    conn.close()
    return jsonify(dict(updated))


@bp.route('/{plural}/<int:{slug}_id>', methods=['DELETE'])
@require_admin
def admin_delete_{slug}({slug}_id):
    conn = get_db()
    row = conn.execute('SELECT * FROM {plural} WHERE id = ?', ({slug}_id,)).fetchone()
    if not row:
        conn.close()
        return not_found('{entity} not found')
    conn.execute('DELETE FROM {plural} WHERE id = ?', ({slug}_id,))
    conn.commit()
    conn.close()
    return '', 204
'''

# ── Public blueprint template ────────────────────────────────────────────────

PUBLIC_BLUEPRINT_TEMPLATE = '''\
"""{docstring}"""
from flask import Blueprint, jsonify

from api.db import get_db, not_found

bp = Blueprint('{bp_name}', __name__, url_prefix='/api')


@bp.route('/{plural}')
def list_{plural}():
    conn = get_db()
    rows = conn.execute('SELECT * FROM {plural} ORDER BY id').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@bp.route('/{plural}/<int:{slug}_id>')
def get_{slug}({slug}_id):
    conn = get_db()
    row = conn.execute('SELECT * FROM {plural} WHERE id = ?', ({slug}_id,)).fetchone()
    conn.close()
    if not row:
        return not_found('{entity} not found')
    return jsonify(dict(row))
'''

# ── Migration template ───────────────────────────────────────────────────────

MIGRATION_TEMPLATE = '''\
"""Migration: {description}"""
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'career_path.db')

MIGRATION_SQL = """
{sql}
"""

conn = sqlite3.connect(DB_PATH)
conn.executescript(MIGRATION_SQL)
conn.commit()
conn.close()
print(f'Migration complete: {{DB_PATH}}')
'''
