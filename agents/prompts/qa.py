QA_PROMPT = """\
=== QA / TESTING ===

Task: {task_title}
Acceptance Criteria:
{acceptance_criteria}

Edge Cases:
{edge_cases}

Files Under Test: {file_list}

TEST PLAN:
1. Acceptance criteria — verify each criterion is satisfied by the code
2. Edge cases — verify proper error handling (400, not crash)
3. SQL validation — parse migration SQL in in-memory SQLite
4. Route conflicts — check paths don't clash with existing API_ROUTES
5. Blueprint registration — verify import and list entry correct
6. Lint check — run flake8/ruff on generated files

Previous QA Feedback (if revision): {previous_feedback}

VERDICT: PASS or NEEDS_REVISION with specific failing test details.
"""
