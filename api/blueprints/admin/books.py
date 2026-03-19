"""Admin routes: GET/POST/PUT/DELETE /api/admin/books"""
from flask import Blueprint, jsonify, request

from api.auth import require_admin
from api.db import get_db, not_found

bp = Blueprint('admin_books', __name__)


@bp.route('/api/admin/books', methods=['GET'])
@require_admin
def admin_list_books():
    """List all books. Optional ?node_id=<id> filters to books assigned to that leaf node."""
    node_id = request.args.get('node_id')
    conn = get_db()
    cur = conn.cursor()
    if node_id:
        cur.execute(
            'SELECT b.id, b.title, b.author, b.url, b.description '
            'FROM books b JOIN node_books nb ON nb.book_id = b.id '
            'WHERE nb.node_id = ? ORDER BY b.title',
            (node_id,),
        )
    else:
        cur.execute('SELECT id, title, author, url, description FROM books ORDER BY title')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)


@bp.route('/api/admin/books', methods=['POST'])
@require_admin
def admin_create_book():
    data = request.get_json(silent=True) or {}
    title = data.get('title', '').strip()
    if not title:
        return jsonify({'error': 'title is required'}), 400
    author = data.get('author', '').strip() or None
    url    = data.get('url', '').strip() or None
    desc   = data.get('description', '').strip() or None
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'INSERT INTO books (title, author, url, description) VALUES (?, ?, ?, ?)',
        (title, author, url, desc),
    )
    conn.commit()
    new_id = cur.lastrowid
    cur.execute('SELECT id, title, author, url, description FROM books WHERE id = ?', (new_id,))
    result = dict(cur.fetchone())
    conn.close()
    return jsonify(result), 201


@bp.route('/api/admin/books/<int:book_id>', methods=['PUT'])
@require_admin
def admin_update_book(book_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, title, author, url, description FROM books WHERE id = ?', (book_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return not_found('Book not found')
    title  = data.get('title', row['title']) or row['title']
    author = data.get('author', row['author'])
    url    = data.get('url', row['url'])
    desc   = data.get('description', row['description'])
    cur.execute(
        'UPDATE books SET title=?, author=?, url=?, description=? WHERE id=?',
        (title, author, url, desc, book_id),
    )
    conn.commit()
    cur.execute('SELECT id, title, author, url, description FROM books WHERE id = ?', (book_id,))
    result = dict(cur.fetchone())
    conn.close()
    return jsonify(result)


@bp.route('/api/admin/books/<int:book_id>', methods=['DELETE'])
@require_admin
def admin_delete_book(book_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM books WHERE id = ?', (book_id,))
    if not cur.fetchone():
        conn.close()
        return not_found('Book not found')
    cur.execute('DELETE FROM books WHERE id = ?', (book_id,))
    conn.commit()
    conn.close()
    return jsonify({'deleted': True, 'id': book_id})
