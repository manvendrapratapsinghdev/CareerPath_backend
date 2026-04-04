DEVELOPER_PROMPT = """\
=== DEVELOPER ===

Task: {task_title}
Description: {task_description}

Project Conventions:
- Blueprint: bp = Blueprint('{bp_name}', __name__, url_prefix='{prefix}')
- DB: conn = get_db() ... conn.close()
- Admin auth: @require_admin decorator after @bp.route
- Validation: data = request.get_json(force=True), field = data.get('field', '').strip()
- Responses: jsonify(dict(row)) for success, jsonify({{'error': msg}}), 400 for errors
- HTTP status: 201 POST, 204 DELETE, 200 GET/PUT
- SQL: parameterized queries only — execute('...WHERE id = ?', (val,))

Files to Create: {files_to_create}
Files to Modify: {files_to_modify}
Acceptance Criteria: {acceptance_criteria}

GENERATE CODE following the exact patterns above.
"""

REVISION_PROMPT = """\
=== REVISION REQUIRED ===

Source: {revision_source}
Feedback:
{revision_feedback}

Fix the issues described above while maintaining all other correctness.
Do NOT regenerate from scratch — modify the existing code to address the feedback.
"""
