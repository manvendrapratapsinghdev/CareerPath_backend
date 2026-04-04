"""Admin CRUD routes for exams."""
from flask import Blueprint, jsonify, request

from api.auth import require_admin
from api.db import get_db, not_found

bp = Blueprint('admin_exams', __name__, url_prefix='/api/admin')


@bp.route('/exams', methods=['GET'])
@require_admin
def admin_list_exams():
    conn = get_db()
    rows = conn.execute('SELECT * FROM exams ORDER BY id').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@bp.route('/exams', methods=['POST'])
@require_admin
def admin_create_exam():
    data = request.get_json(force=True)
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'name is required'}), 400
    conn = get_db()
    cur = conn.execute(
        'INSERT INTO exams (name) VALUES (?)',
        (name,)
    )
    conn.commit()
    new_id = cur.lastrowid
    row = conn.execute('SELECT * FROM exams WHERE id = ?', (new_id,)).fetchone()
    conn.close()
    return jsonify(dict(row)), 201


@bp.route('/exams/<int:exam_id>', methods=['PUT'])
@require_admin
def admin_update_exam(exam_id):
    conn = get_db()
    row = conn.execute('SELECT * FROM exams WHERE id = ?', (exam_id,)).fetchone()
    if not row:
        conn.close()
        return not_found('Exam not found')
    data = request.get_json(force=True)
    name = data.get('name', '').strip()
    if not name:
        conn.close()
        return jsonify({'error': 'name is required'}), 400
    conn.execute(
        'UPDATE exams SET name = ? WHERE id = ?',
        (name, exam_id)
    )
    conn.commit()
    updated = conn.execute('SELECT * FROM exams WHERE id = ?', (exam_id,)).fetchone()
    conn.close()
    return jsonify(dict(updated))


@bp.route('/exams/<int:exam_id>', methods=['DELETE'])
@require_admin
def admin_delete_exam(exam_id):
    conn = get_db()
    row = conn.execute('SELECT * FROM exams WHERE id = ?', (exam_id,)).fetchone()
    if not row:
        conn.close()
        return not_found('Exam not found')
    conn.execute('DELETE FROM exams WHERE id = ?', (exam_id,))
    conn.commit()
    conn.close()
    return '', 204
