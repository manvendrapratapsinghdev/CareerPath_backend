"""Admin routes: POST/PUT/DELETE /api/admin/streams"""
import sqlite3

from flask import Blueprint, jsonify, request

from api.auth import require_admin
from api.db import get_db, not_found

bp = Blueprint('admin_streams', __name__)


@bp.route('/api/admin/streams', methods=['POST'])
@require_admin
def admin_create_stream():
    data = request.get_json(silent=True) or {}
    slug = data.get('slug', '').strip()
    name = data.get('name', '').strip()
    intro = data.get('intro', '').strip() or None
    if not slug or not name:
        return jsonify({'error': 'slug and name are required'}), 400
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(
            'INSERT INTO streams (slug, name, intro) VALUES (?, ?, ?)',
            (slug, name, intro),
        )
        conn.commit()
        new_id = cur.lastrowid
    except sqlite3.IntegrityError as exc:
        conn.close()
        return jsonify({'error': str(exc)}), 409
    cur.execute('SELECT id, slug, name, intro FROM streams WHERE id = ?', (new_id,))
    result = dict(cur.fetchone())
    conn.close()
    return jsonify(result), 201


@bp.route('/api/admin/streams/<int:stream_id>', methods=['PUT'])
@require_admin
def admin_update_stream(stream_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, slug, name, intro FROM streams WHERE id = ?', (stream_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return not_found('Stream not found')
    slug  = data.get('slug', row['slug']) or row['slug']
    name  = data.get('name', row['name']) or row['name']
    intro = data.get('intro', row['intro'])
    try:
        cur.execute(
            'UPDATE streams SET slug=?, name=?, intro=? WHERE id=?',
            (slug, name, intro, stream_id),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.close()
        return jsonify({'error': str(exc)}), 409
    cur.execute('SELECT id, slug, name, intro FROM streams WHERE id = ?', (stream_id,))
    result = dict(cur.fetchone())
    conn.close()
    return jsonify(result)


@bp.route('/api/admin/streams/<int:stream_id>', methods=['DELETE'])
@require_admin
def admin_delete_stream(stream_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM streams WHERE id = ?', (stream_id,))
    if not cur.fetchone():
        conn.close()
        return not_found('Stream not found')
    cur.execute('DELETE FROM streams WHERE id = ?', (stream_id,))
    conn.commit()
    conn.close()
    return jsonify({'deleted': True, 'id': stream_id})
