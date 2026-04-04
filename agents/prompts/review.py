REVIEW_PROMPT = """\
=== CODE REVIEW ===

Task: {task_title}
Files Under Review: {file_list}

REVIEW CHECKLIST:
[ ] SQL injection safety — no f-strings or .format() in execute() calls
[ ] Auth decorator — @require_admin on ALL admin mutation routes
[ ] Input validation — POST/PUT routes call get_json() and strip() inputs
[ ] Connection safety — every get_db() has matching conn.close()
[ ] Error responses — use jsonify({{'error': msg}}), status_code
[ ] No hardcoded secrets — no passwords, tokens in source
[ ] Naming conventions — snake_case for functions, tables, columns
[ ] HTTP status codes — 201 for POST create, 204 for DELETE, 404 for not found
[ ] No async/await — project is sync-only Flask
[ ] No ORM — must use raw sqlite3 with parameterized queries

Previous Feedback (if revision): {previous_feedback}

VERDICT: PASS or NEEDS_REVISION with specific feedback per issue.
"""
