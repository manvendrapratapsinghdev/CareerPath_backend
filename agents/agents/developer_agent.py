"""
Developer Agent

Writes code for a single atomic task following project conventions.
Handles both initial generation and revision (feedback from Review/QA).
"""

from __future__ import annotations

import os
import textwrap
from typing import Any

from agents.agents.base import BaseAgent
from agents.config import BLUEPRINTS_DIR, DB_DIR, PROJECT_ROOT
from agents.models import (
    AgentResult,
    AgentRole,
    AtomicTask,
    ResultStatus,
    StructuredRequirement,
)
from agents.state import PipelineState
from agents.templates import (
    ADMIN_BLUEPRINT_TEMPLATE,
    MIGRATION_TEMPLATE,
    PUBLIC_BLUEPRINT_TEMPLATE,
)


class DeveloperAgent(BaseAgent):
    role = AgentRole.DEVELOPER

    def execute(self, task: AtomicTask | None, state: PipelineState,
                context: dict[str, Any]) -> AgentResult:
        if not task:
            return AgentResult(status=ResultStatus.FAIL, feedback="No task provided")

        req_data = state.structured_requirement or {}
        slug = req_data.get("entity_slug", "entity")
        plural = req_data.get("entity_plural", "entities")
        entity = req_data.get("entity_name", "Entity")

        is_revision = bool(task.revision_feedback)
        files_written = []
        files_modified = []

        # Determine task type from title/files
        title_lower = task.title.lower()

        if "migration" in title_lower:
            path = self._write_migration(task, slug, plural, is_revision)
            files_written.append(path)

        elif "admin" in title_lower and "blueprint" in title_lower:
            path = self._write_admin_blueprint(task, req_data, slug, plural, entity, is_revision)
            files_written.append(path)

        elif "public" in title_lower and "blueprint" in title_lower:
            path = self._write_public_blueprint(task, slug, plural, entity, is_revision)
            files_written.append(path)

        elif "register" in title_lower:
            path = self._patch_registration(slug, plural)
            if path:
                files_modified.append(path)

        # Update task state
        ts = state.get_task_state(task.id)
        ts.files_written = files_written
        ts.files_modified = files_modified
        state.set_task_state(ts)

        action = "revised" if is_revision else "generated"
        return AgentResult(
            status=ResultStatus.PASS,
            artifacts={"files_written": files_written, "files_modified": files_modified},
            feedback=f"Code {action} for: {task.title}",
            files_written=files_written,
            files_modified=files_modified,
        )

    # ── Migration ────────────────────────────────────────────────────────

    def _write_migration(self, task: AtomicTask, slug: str, plural: str,
                         is_revision: bool) -> str:
        path = str(DB_DIR / f"add_{plural}.py")

        if is_revision and self.file_exists(path):
            return self._apply_revision(path, task.revision_feedback)

        migration_sql = ""
        for ch in (task.db_changes or []):
            sql = ch.sql if hasattr(ch, "sql") else ch.get("sql", "")
            if sql:
                migration_sql += sql + "\n\n"
        migration_sql = migration_sql.strip()

        content = (
            f'"""Migration: add {plural} table(s) to the database."""\n'
            f'import os\n'
            f'import sqlite3\n'
            f'\n'
            f"DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'career_path.db')\n"
            f'\n'
            f'MIGRATION_SQL = """\n'
            f'{migration_sql}\n'
            f'"""\n'
            f'\n'
            f'conn = sqlite3.connect(DB_PATH)\n'
            f'conn.executescript(MIGRATION_SQL)\n'
            f'conn.commit()\n'
            f'conn.close()\n'
            f"print(f'Migration complete: {plural} tables created in {{DB_PATH}}.')\n"
        )
        self.write_file(path, content)
        self.log.info("Generated migration: %s", path)
        return path

    # ── Admin Blueprint ──────────────────────────────────────────────────

    def _write_admin_blueprint(self, task: AtomicTask, req_data: dict,
                               slug: str, plural: str, entity: str,
                               is_revision: bool) -> str:
        path = str(BLUEPRINTS_DIR / "admin" / f"{plural}.py")

        if is_revision and self.file_exists(path):
            return self._apply_revision(path, task.revision_feedback)

        bp_name = f"admin_{plural}"
        validation_rules = req_data.get("validation_rules", {})
        optional_fields = [k for k, v in validation_rules.items()
                          if k != "name" and "optional" in v]

        lines = [
            f'"""Admin CRUD routes for {plural}."""',
            "from flask import Blueprint, jsonify, request",
            "",
            "from api.auth import require_admin",
            "from api.db import get_db, not_found",
            "",
            f"bp = Blueprint('{bp_name}', __name__, url_prefix='/api/admin')",
            "", "",
            # GET list
            f"@bp.route('/{plural}', methods=['GET'])",
            "@require_admin",
            f"def admin_list_{plural}():",
            f"    conn = get_db()",
            f"    rows = conn.execute('SELECT * FROM {plural} ORDER BY id').fetchall()",
            f"    conn.close()",
            f"    return jsonify([dict(r) for r in rows])",
            "", "",
            # POST create
            f"@bp.route('/{plural}', methods=['POST'])",
            "@require_admin",
            f"def admin_create_{slug}():",
            f"    data = request.get_json(force=True)",
            f"    name = data.get('name', '').strip()",
            f"    if not name:",
            f"        return jsonify({{'error': 'name is required'}}), 400",
        ]

        for fname in optional_fields:
            lines.append(f"    {fname} = data.get('{fname}', '').strip() or None")

        all_fields = ["name"] + optional_fields
        col_list = ", ".join(all_fields)
        placeholders = ", ".join("?" for _ in all_fields)
        val_tuple = ", ".join(all_fields)

        lines.extend([
            f"    conn = get_db()",
            f"    cur = conn.execute(",
            f"        'INSERT INTO {plural} ({col_list}) VALUES ({placeholders})',",
            f"        ({val_tuple},)",
            f"    )",
            f"    conn.commit()",
            f"    new_id = cur.lastrowid",
            f"    row = conn.execute('SELECT * FROM {plural} WHERE id = ?', (new_id,)).fetchone()",
            f"    conn.close()",
            f"    return jsonify(dict(row)), 201",
            "", "",
            # PUT update
            f"@bp.route('/{plural}/<int:{slug}_id>', methods=['PUT'])",
            "@require_admin",
            f"def admin_update_{slug}({slug}_id):",
            f"    conn = get_db()",
            f"    row = conn.execute('SELECT * FROM {plural} WHERE id = ?', ({slug}_id,)).fetchone()",
            f"    if not row:",
            f"        conn.close()",
            f"        return not_found('{entity} not found')",
            f"    data = request.get_json(force=True)",
            f"    name = data.get('name', '').strip()",
            f"    if not name:",
            f"        conn.close()",
            f"        return jsonify({{'error': 'name is required'}}), 400",
        ])

        set_parts = ["name = ?"]
        update_vals = ["name"]
        for fname in optional_fields:
            lines.append(f"    {fname} = data.get('{fname}', '').strip() or None")
            set_parts.append(f"{fname} = ?")
            update_vals.append(fname)

        set_clause = ", ".join(set_parts)
        val_list = ", ".join(update_vals)

        lines.extend([
            f"    conn.execute(",
            f"        'UPDATE {plural} SET {set_clause} WHERE id = ?',",
            f"        ({val_list}, {slug}_id)",
            f"    )",
            f"    conn.commit()",
            f"    updated = conn.execute('SELECT * FROM {plural} WHERE id = ?', ({slug}_id,)).fetchone()",
            f"    conn.close()",
            f"    return jsonify(dict(updated))",
            "", "",
            # DELETE
            f"@bp.route('/{plural}/<int:{slug}_id>', methods=['DELETE'])",
            "@require_admin",
            f"def admin_delete_{slug}({slug}_id):",
            f"    conn = get_db()",
            f"    row = conn.execute('SELECT * FROM {plural} WHERE id = ?', ({slug}_id,)).fetchone()",
            f"    if not row:",
            f"        conn.close()",
            f"        return not_found('{entity} not found')",
            f"    conn.execute('DELETE FROM {plural} WHERE id = ?', ({slug}_id,))",
            f"    conn.commit()",
            f"    conn.close()",
            f"    return '', 204",
            "",
        ])

        self.write_file(path, "\n".join(lines))
        self.log.info("Generated admin blueprint: %s", path)
        return path

    # ── Public Blueprint ─────────────────────────────────────────────────

    def _write_public_blueprint(self, task: AtomicTask, slug: str,
                                plural: str, entity: str, is_revision: bool) -> str:
        path = str(BLUEPRINTS_DIR / "public" / f"{plural}.py")

        if is_revision and self.file_exists(path):
            return self._apply_revision(path, task.revision_feedback)

        bp_name = f"public_{plural}"
        lines = [
            f'"""Public read-only routes for {plural}."""',
            "from flask import Blueprint, jsonify",
            "",
            "from api.db import get_db, not_found",
            "",
            f"bp = Blueprint('{bp_name}', __name__, url_prefix='/api')",
            "", "",
            f"@bp.route('/{plural}')",
            f"def list_{plural}():",
            f"    conn = get_db()",
            f"    rows = conn.execute('SELECT * FROM {plural} ORDER BY id').fetchall()",
            f"    conn.close()",
            f"    return jsonify([dict(r) for r in rows])",
            "", "",
            f"@bp.route('/{plural}/<int:{slug}_id>')",
            f"def get_{slug}({slug}_id):",
            f"    conn = get_db()",
            f"    row = conn.execute('SELECT * FROM {plural} WHERE id = ?', ({slug}_id,)).fetchone()",
            f"    conn.close()",
            f"    if not row:",
            f"        return not_found('{entity} not found')",
            f"    return jsonify(dict(row))",
            "",
        ]

        self.write_file(path, "\n".join(lines))
        self.log.info("Generated public blueprint: %s", path)
        return path

    # ── Registration Patch ───────────────────────────────────────────────

    def _patch_registration(self, slug: str, plural: str) -> str | None:
        reg_file = str(BLUEPRINTS_DIR / "__init__.py")
        if not self.file_exists(reg_file):
            self.log.warning("Cannot patch — %s not found", reg_file)
            return None

        content = self.read_file(reg_file)

        admin_import = f"from .admin.{plural} import bp as admin_{plural}_bp"
        public_import = f"from .public.{plural} import bp as public_{plural}_bp"

        new_imports = []
        new_vars = []

        if admin_import not in content:
            new_imports.append(admin_import)
            new_vars.append(f"    admin_{plural}_bp,")
        if public_import not in content:
            new_imports.append(public_import)
            new_vars.append(f"    public_{plural}_bp,")

        if not new_imports:
            return None

        imports_str = "\n".join(new_imports)
        content = content.replace("_BLUEPRINTS = [", f"{imports_str}\n\n_BLUEPRINTS = [")

        for var in new_vars:
            content = content.replace("]", f"{var}\n]", 1)

        self.write_file(reg_file, content)
        self.log.info("Patched registration: %s", reg_file)
        return reg_file

    # ── Revision Helper ──────────────────────────────────────────────────

    def _apply_revision(self, path: str, feedback: str) -> str:
        """Apply revision feedback to existing code."""
        code = self.read_file(path)

        # Pattern-based fixes from feedback
        if "conn.close()" in feedback.lower() or "connection leak" in feedback.lower():
            # Ensure every get_db() has matching conn.close()
            opens = code.count("get_db()")
            closes = code.count("conn.close()")
            if opens > closes:
                # Add conn.close() before return statements that are missing it
                lines = code.split("\n")
                fixed_lines = []
                for i, line in enumerate(lines):
                    if line.strip().startswith("return ") and i > 0:
                        prev = lines[i - 1].strip()
                        if prev != "conn.close()" and "conn.close()" not in lines[max(0, i - 2)]:
                            indent = len(line) - len(line.lstrip())
                            fixed_lines.append(" " * indent + "conn.close()")
                    fixed_lines.append(line)
                code = "\n".join(fixed_lines)

        if "strip()" in feedback.lower():
            code = code.replace("data.get('name', '')", "data.get('name', '').strip()")

        if "jsonify" in feedback.lower() and "json.dumps" in code:
            code = code.replace("json.dumps(", "jsonify(")

        self.write_file(path, code)
        self.log.info("Applied revision to: %s", path)
        return path
