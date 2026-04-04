"""Public read-only routes for exams."""
from flask import Blueprint, jsonify

from api.db import get_db, not_found

bp = Blueprint('public_exams', __name__, url_prefix='/api')


@bp.route('/exams')
def list_exams():
    conn = get_db()
    rows = conn.execute('SELECT * FROM exams ORDER BY id').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@bp.route('/exams/<int:exam_id>')
def get_exam(exam_id):
    conn = get_db()
    row = conn.execute('SELECT * FROM exams WHERE id = ?', (exam_id,)).fetchone()
    conn.close()
    if not row:
        return not_found('Exam not found')
    return jsonify(dict(row))
