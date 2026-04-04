REQUIREMENT_PROMPT = """\
=== REQUIREMENT UNDERSTANDING ===

Feature Request: {feature_description}

Project Context:
- Framework: Flask (sync, WSGI)
- Database: SQLite with raw sqlite3 (no ORM)
- Auth: JWT with @require_admin decorator
- Validation: Manual (no Pydantic/Marshmallow)
- Architecture: Blueprint-per-entity, function-based routes

Existing Tables: {table_list}
Existing Routes: {route_list}

PRODUCE:
1. FUNCTIONAL REQUIREMENTS — What the feature must do
2. NON-FUNCTIONAL REQUIREMENTS — Security, performance constraints
3. EDGE CASES — Invalid input, boundary conditions
4. ACCEPTANCE CRITERIA — Testable conditions proving completion
5. ENDPOINTS — REST endpoints (method, path, scope)
6. DB CHANGES — Tables, columns, junctions to create
7. AFFECTED/NEW FILES — What to create or modify
"""

REVISION_PROMPT = """\
=== REQUIREMENT REVISION ===

Original: {feature_description}
Feedback: {feedback}

Revise the structured requirement based on the feedback above.
"""
