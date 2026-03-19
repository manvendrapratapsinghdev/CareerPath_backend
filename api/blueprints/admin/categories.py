# career_categories has been removed.
# All hierarchy levels are now managed through /api/admin/nodes.
# See blueprints/admin/nodes.py.



@bp.route('/api/admin/categories', methods=['GET'])
@require_admin
def admin_list_categories():
    """Flat list of all categories across all streams."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'SELECT c.id, c.slug, c.name, c.intro, c.stream_id, s.name AS stream_name '
        'FROM career_categories c JOIN streams s ON s.id = c.stream_id ORDER BY c.id'
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)


@bp.route('/api/admin/categories', methods=['POST'])
@require_admin
def admin_create_category():
    data = request.get_json(silent=True) or {}
    slug      = data.get('slug', '').strip()
    name      = data.get('name', '').strip()
    stream_id = data.get('stream_id')
    intro     = data.get('intro', '').strip() or None
    if not slug or not name or not stream_id:
        return jsonify({'error': 'slug, name and stream_id are required'}), 400
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(
            'INSERT INTO career_categories (slug, stream_id, name, intro) VALUES (?, ?, ?, ?)',
            (slug, stream_id, name, intro),
        )
        conn.commit()
        new_id = cur.lastrowid
    except sqlite3.IntegrityError as exc:
        conn.close()
        return jsonify({'error': str(exc)}), 409
    cur.execute(
        'SELECT id, slug, name, intro, stream_id FROM career_categories WHERE id = ?', (new_id,)
    )
    result = dict(cur.fetchone())
    conn.close()
    return jsonify(result), 201


@bp.route('/api/admin/categories/<int:cat_id>', methods=['PUT'])
@require_admin
def admin_update_category(cat_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'SELECT id, slug, name, intro, stream_id FROM career_categories WHERE id = ?', (cat_id,)
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        return not_found('Category not found')
    slug      = data.get('slug', row['slug']) or row['slug']
    name      = data.get('name', row['name']) or row['name']
    intro     = data.get('intro', row['intro'])
    stream_id = data.get('stream_id', row['stream_id']) or row['stream_id']
    try:
        cur.execute(
            'UPDATE career_categories SET slug=?, name=?, intro=?, stream_id=? WHERE id=?',
            (slug, name, intro, stream_id, cat_id),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.close()
        return jsonify({'error': str(exc)}), 409
    cur.execute(
        'SELECT id, slug, name, intro, stream_id FROM career_categories WHERE id = ?', (cat_id,)
    )
    result = dict(cur.fetchone())
    conn.close()
    return jsonify(result)


@bp.route('/api/admin/categories/<int:cat_id>', methods=['DELETE'])
@require_admin
def admin_delete_category(cat_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM career_categories WHERE id = ?', (cat_id,))
    if not cur.fetchone():
        conn.close()
        return not_found('Category not found')
    cur.execute('DELETE FROM career_categories WHERE id = ?', (cat_id,))
    conn.commit()
    conn.close()
    return jsonify({'deleted': True, 'id': cat_id})
