"""Public routes: /api/health, /api/books, /api/institutes, /api/job_sectors"""
from flask import Blueprint, jsonify

from api.db import get_db

bp = Blueprint('public_resources', __name__)


@bp.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})


@bp.route('/api/books', methods=['GET'])
def list_books():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, title, author, url, description FROM books ORDER BY title')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)


@bp.route('/api/institutes', methods=['GET'])
def list_institutes():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, name, city, website, description FROM institutes ORDER BY name')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)


@bp.route('/api/job_sectors', methods=['GET'])
def list_job_sectors():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, name, description FROM job_sectors ORDER BY name')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)
