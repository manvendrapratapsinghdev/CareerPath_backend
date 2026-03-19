"""Public routes: GET /api/streams and GET /api/streams/<id>"""
from flask import Blueprint, jsonify

from api.db import get_db, not_found

bp = Blueprint('public_streams', __name__)


@bp.route('/api/streams', methods=['GET'])
def list_streams():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, slug, name, intro FROM streams ORDER BY id')
    streams = cur.fetchall()
    result = []
    for s in streams:
        cur.execute(
            'SELECT id FROM career_nodes WHERE stream_id = ? AND parent_id IS NULL ORDER BY id',
            (s['id'],)
        )
        root_node_ids = [r['id'] for r in cur.fetchall()]
        result.append({
            'id': s['id'], 'slug': s['slug'], 'name': s['name'], 'intro': s['intro'],
            'root_node_ids': root_node_ids,
        })
    cur.close()
    conn.close()
    return jsonify(result)


@bp.route('/api/streams/<int:stream_id>', methods=['GET'])
def get_stream(stream_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, slug, name, intro FROM streams WHERE id = ?', (stream_id,))
    s = cur.fetchone()
    if not s:
        cur.close(); conn.close()
        return not_found('Stream not found')
    cur.execute(
        'SELECT id FROM career_nodes WHERE stream_id = ? AND parent_id IS NULL ORDER BY id',
        (stream_id,)
    )
    root_node_ids = [r['id'] for r in cur.fetchall()]
    cur.close()
    conn.close()
    return jsonify({
        'id': s['id'], 'slug': s['slug'], 'name': s['name'], 'intro': s['intro'],
        'root_node_ids': root_node_ids,
    })
