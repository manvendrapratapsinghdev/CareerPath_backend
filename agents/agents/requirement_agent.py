"""
Requirement Understanding Agent

Converts a natural-language feature description into a StructuredRequirement:
  - Functional / non-functional requirements
  - Edge cases & acceptance criteria
  - Endpoints, DB changes, validation rules
  - File plan (affected / new files)
"""

from __future__ import annotations

import re
from dataclasses import asdict
from typing import Any

from agents.agents.base import BaseAgent
from agents.config import API_ROUTES, BLUEPRINTS_DIR, DB_TABLES
from agents.models import (
    AgentResult,
    AgentRole,
    AtomicTask,
    DBChange,
    EndpointSpec,
    ResultStatus,
    StructuredRequirement,
)
from agents.state import PipelineState

_CRUD_KW = {"crud", "create", "read", "update", "delete", "manage", "add", "list"}
_PUBLIC_KW = {"public", "listing", "list", "view", "browse", "search", "get"}
_ADMIN_KW = {"admin", "manage", "crud", "create", "update", "delete", "edit"}


class RequirementAgent(BaseAgent):
    role = AgentRole.REQUIREMENT

    def execute(self, task: AtomicTask | None, state: PipelineState,
                context: dict[str, Any]) -> AgentResult:
        description = state.feature_description
        spec = self._interpret(description)

        state.structured_requirement = asdict(spec)
        state.save()

        return AgentResult(
            status=ResultStatus.PASS,
            artifacts={"structured_requirement": asdict(spec)},
            feedback=f"Parsed requirement: {spec.title} — "
                     f"{len(spec.functional_requirements)} functional reqs, "
                     f"{len(spec.acceptance_criteria)} acceptance criteria",
        )

    def _interpret(self, description: str) -> StructuredRequirement:
        tokens = set(re.findall(r"[a-z_]+", description.lower()))
        entity = self._extract_entity(description)
        slug = entity.lower().replace(" ", "_")
        plural = slug + "s" if not slug.endswith("s") else slug

        spec = StructuredRequirement(
            title=f"Add {entity} feature",
            description=description,
            entity_name=entity,
            entity_slug=slug,
            entity_plural=plural,
        )

        needs_public = bool(tokens & _PUBLIC_KW)
        needs_admin = bool(tokens & _ADMIN_KW) or bool(tokens & _CRUD_KW)
        if not needs_public and not needs_admin:
            needs_public = True
            needs_admin = True

        # ── Functional requirements ──────────────────────────────────────
        if needs_admin:
            spec.functional_requirements.extend([
                f"Admin can create a new {entity} with required fields",
                f"Admin can list all {plural}",
                f"Admin can update an existing {entity} by ID",
                f"Admin can delete a {entity} by ID",
            ])
        if needs_public:
            spec.functional_requirements.extend([
                f"Public users can list all {plural}",
                f"Public users can view a single {entity} by ID",
            ])

        # ── Non-functional requirements ──────────────────────────────────
        spec.non_functional_requirements = [
            "All admin routes must require JWT authentication",
            "SQL queries must use parameterized queries to prevent injection",
            "Database connections must be properly closed after use",
            "Input validation must strip whitespace and check for empty values",
        ]

        # ── Edge cases ──────────────────────────────────────────────────
        spec.edge_cases = [
            f"Creating {entity} with empty/whitespace-only name returns 400",
            f"Updating non-existent {entity} returns 404",
            f"Deleting non-existent {entity} returns 404",
            f"Creating duplicate {entity} handles gracefully (if unique constraint)",
            "Request without valid JWT token returns 401 on admin routes",
            "Malformed JSON body returns 400",
        ]

        # ── DB changes ──────────────────────────────────────────────────
        if plural not in DB_TABLES:
            columns = self._infer_columns(description, slug)
            spec.db_changes.append(DBChange(
                change_type="create_table",
                table=plural,
                columns=columns,
                sql=self._generate_create_table_sql(plural, description, slug),
            ))
            if "node" in description.lower() or "career" in description.lower():
                junction = f"node_{plural}"
                spec.db_changes.append(DBChange(
                    change_type="create_junction",
                    table=junction,
                    columns=[f"node_id FK→career_nodes", f"{slug}_id FK→{plural}"],
                    references={"career_nodes": "node_id", plural: f"{slug}_id"},
                    sql=(
                        f"CREATE TABLE IF NOT EXISTS {junction} (\n"
                        f"    node_id    INTEGER NOT NULL REFERENCES career_nodes(id) ON DELETE CASCADE,\n"
                        f"    {slug}_id  INTEGER NOT NULL REFERENCES {plural}(id) ON DELETE CASCADE,\n"
                        f"    PRIMARY KEY (node_id, {slug}_id)\n"
                        f");"
                    ),
                ))

        # ── Endpoints ───────────────────────────────────────────────────
        if needs_public:
            spec.endpoints.extend([
                EndpointSpec(method="GET", path=f"/api/{plural}", scope="public",
                             description=f"List all {plural}"),
                EndpointSpec(method="GET", path=f"/api/{plural}/<int:{slug}_id>", scope="public",
                             description=f"Get single {entity} by ID"),
            ])
        if needs_admin:
            spec.endpoints.extend([
                EndpointSpec(method="GET", path=f"/api/admin/{plural}", scope="admin",
                             description=f"Admin list {plural}", auth_required=True),
                EndpointSpec(method="POST", path=f"/api/admin/{plural}", scope="admin",
                             description=f"Create {entity}", auth_required=True,
                             request_body=self._infer_request_body(description, slug)),
                EndpointSpec(method="PUT", path=f"/api/admin/{plural}/<int:{slug}_id>", scope="admin",
                             description=f"Update {entity}", auth_required=True,
                             request_body=self._infer_request_body(description, slug)),
                EndpointSpec(method="DELETE", path=f"/api/admin/{plural}/<int:{slug}_id>", scope="admin",
                             description=f"Delete {entity}", auth_required=True),
            ])

        # ── Validation rules ────────────────────────────────────────────
        spec.validation_rules = self._infer_validation(description, slug)

        # ── Acceptance criteria ─────────────────────────────────────────
        spec.acceptance_criteria = [
            f"GET /api/{plural} returns a JSON array of all {plural}",
            f"GET /api/{plural}/<id> returns a single {entity} object or 404",
        ]
        if needs_admin:
            spec.acceptance_criteria.extend([
                f"POST /api/admin/{plural} creates a new {entity} and returns 201",
                f"PUT /api/admin/{plural}/<id> updates the {entity} and returns 200",
                f"DELETE /api/admin/{plural}/<id> deletes and returns 204",
                f"Admin routes return 401 without valid JWT",
                f"POST with empty name returns 400",
            ])
        if spec.db_changes:
            spec.acceptance_criteria.append(
                f"Migration script creates {plural} table successfully"
            )

        # ── File plan ───────────────────────────────────────────────────
        if needs_admin:
            f = str(BLUEPRINTS_DIR / "admin" / f"{plural}.py")
            (spec.affected_files if self.file_exists(f) else spec.new_files).append(f)
        if needs_public:
            f = str(BLUEPRINTS_DIR / "public" / f"{plural}.py")
            (spec.affected_files if self.file_exists(f) else spec.new_files).append(f)

        return spec

    @staticmethod
    def _extract_entity(description: str) -> str:
        m = re.search(r"(?:add|create|implement|build)\s+(\w+)", description, re.I)
        if m:
            return m.group(1).rstrip("s").capitalize()
        words = re.findall(r"[A-Z][a-z]+", description)
        return words[0] if words else "Entity"

    @staticmethod
    def _infer_columns(description: str, slug: str) -> list[str]:
        base = ["id INTEGER PK AUTOINCREMENT", "name TEXT NOT NULL"]
        if any(w in description.lower() for w in ("description", "desc", "detail")):
            base.append("description TEXT")
        if any(w in description.lower() for w in ("url", "link", "website")):
            base.append("url TEXT")
        if "title" in description.lower():
            base.insert(1, "title TEXT NOT NULL")
        return base

    @staticmethod
    def _generate_create_table_sql(table: str, description: str, slug: str) -> str:
        cols = ["    id          INTEGER PRIMARY KEY AUTOINCREMENT", "    name        TEXT NOT NULL"]
        if "description" in description.lower() or "detail" in description.lower():
            cols.append("    description TEXT")
        if "url" in description.lower() or "link" in description.lower():
            cols.append("    url         TEXT")
        if "title" in description.lower():
            cols.insert(1, "    title       TEXT NOT NULL")
        return f"CREATE TABLE IF NOT EXISTS {table} (\n" + ",\n".join(cols) + "\n);"

    @staticmethod
    def _infer_request_body(description: str, slug: str) -> dict[str, str]:
        body: dict[str, str] = {"name": "string (required)"}
        if "description" in description.lower():
            body["description"] = "string (optional)"
        if "url" in description.lower():
            body["url"] = "string (optional)"
        if "title" in description.lower():
            body["title"] = "string (required)"
        return body

    @staticmethod
    def _infer_validation(description: str, slug: str) -> dict[str, list[str]]:
        rules: dict[str, list[str]] = {"name": ["required", "non-empty after strip", "type: string"]}
        if "description" in description.lower():
            rules["description"] = ["optional", "type: string"]
        if "url" in description.lower():
            rules["url"] = ["optional", "type: string"]
        return rules
