# career_categories has been removed.
# Categories are now modelled as root-level career_nodes (parent_id IS NULL).
# See blueprints/public/nodes.py for GET /api/streams/<stream_id>/nodes.



@bp.route('/api/streams/<int:stream_id>/categories', methods=['GET'])
def list_categories(stream_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'SELECT id, slug, name, intro FROM career_categories WHERE stream_id = ? ORDER BY id',
        (stream_id,)
    )
    cats = cur.fetchall()
    result = []
    for c in cats:
        cur.execute(
            'SELECT id FROM career_nodes WHERE category_id = ? AND parent_id IS NULL ORDER BY id',
            (c['id'],)
        )
        node_ids = [r['id'] for r in cur.fetchall()]
        result.append({
            'id': c['id'], 'slug': c['slug'], 'name': c['name'], 'intro': c['intro'],
            'stream_id': stream_id, 'node_ids': node_ids,
        })
    cur.close()
    conn.close()
    return jsonify(result)


@bp.route('/api/categories/<int:category_id>', methods=['GET'])
def get_category(category_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'SELECT id, slug, name, intro, stream_id FROM career_categories WHERE id = ?',
        (category_id,)
    )
    c = cur.fetchone()
    if not c:
        cur.close(); conn.close()
        return not_found('Category not found')
    cur.execute(
        'SELECT id FROM career_nodes WHERE category_id = ? AND parent_id IS NULL ORDER BY id',
        (category_id,)
    )
    node_ids = [r['id'] for r in cur.fetchall()]
    cur.close()
    conn.close()
    return jsonify({
        'id': c['id'], 'slug': c['slug'], 'name': c['name'], 'intro': c['intro'],
        'stream_id': c['stream_id'], 'node_ids': node_ids,
    })


@bp.route('/api/categories/<int:category_id>/nodes', methods=['GET'])
def category_top_nodes(category_id):
    """Top-level nodes directly under a category (parent_id IS NULL)."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'SELECT id, slug, name, intro, is_leaf FROM career_nodes '
        'WHERE category_id = ? AND parent_id IS NULL ORDER BY id',
        (category_id,)
    )
    rows = cur.fetchall()
    result = []
    for r in rows:
        cur.execute(
            'SELECT id FROM career_nodes WHERE parent_id = ? ORDER BY id', (r['id'],)
        )
        child_ids = [x['id'] for x in cur.fetchall()]
        result.append({
            'id': r['id'], 'slug': r['slug'], 'name': r['name'], 'intro': r['intro'],
            'is_leaf': bool(r['is_leaf']), 'child_ids': child_ids,
            'category_id': category_id,
        })
    cur.close()
    conn.close()
    return jsonify(result)
