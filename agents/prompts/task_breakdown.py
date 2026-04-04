TASK_BREAKDOWN_PROMPT = """\
=== TASK BREAKDOWN ===

Feature: {feature_title}
Entity: {entity_name} (slug: {entity_slug}, plural: {entity_plural})

Structured Requirement:
- Endpoints: {endpoint_count}
- DB Changes: {db_change_count}
- Acceptance Criteria: {criteria_count}

DECOMPOSE into atomic tasks:
1. MIGRATION TASK — Create DB tables/junctions (CRITICAL priority)
2. ADMIN BLUEPRINT — CRUD endpoints with @require_admin (HIGH priority)
3. PUBLIC BLUEPRINT — Read-only endpoints (NORMAL priority)
4. REGISTRATION PATCH — Register blueprints in __init__.py (LOW priority)

For each task, assign:
- Subset of acceptance criteria relevant to that task
- Files to create/modify
- Dependencies (migration must complete before blueprints)
"""
