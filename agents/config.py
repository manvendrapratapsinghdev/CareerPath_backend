"""
Project intelligence — single source of truth for the agent system.

ProjectConfig wraps all codebase knowledge: paths, schema, routes, naming
conventions, and pipeline settings. Every agent imports from here.
"""

from __future__ import annotations

import os
import pathlib
from dataclasses import dataclass, field
from typing import Any


# ── Root paths ───────────────────────────────────────────────────────────────
PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
API_DIR = PROJECT_ROOT / "api"
BLUEPRINTS_DIR = API_DIR / "blueprints"
DB_DIR = PROJECT_ROOT / "db"
DATA_DIR = PROJECT_ROOT / "data"
TEMPLATES_DIR = pathlib.Path(__file__).resolve().parent / "templates"


# ── Skill profile ───────────────────────────────────────────────────────────
PROJECT_SKILL_PROFILE = {
    "framework": "Flask",
    "server_type": "WSGI",
    "async_usage": "none",
    "architecture_pattern": "blueprint-per-entity (flat, no service/repository layer)",
    "orm": "none — raw sqlite3 with sqlite3.Row",
    "database": "SQLite",
    "db_path": str(DB_DIR / "career_path.db"),
    "migration_tool": "manual Python scripts (db/init_db.py, db/migrate_schema.py)",
    "auth_type": "JWT (PyJWT, HS256, 24h expiry, Bearer header)",
    "schema_validation": "manual (no Marshmallow/Pydantic)",
    "testing_framework": "none",
}


# ── Database schema ─────────────────────────────────────────────────────────
DB_TABLES = {
    "streams": {
        "columns": ["id INTEGER PK", "slug TEXT UNIQUE", "name TEXT", "intro TEXT"],
    },
    "career_nodes": {
        "columns": [
            "id INTEGER PK", "slug TEXT UNIQUE", "stream_id INTEGER FK→streams",
            "parent_id INTEGER FK→career_nodes (self)", "name TEXT", "intro TEXT",
        ],
    },
    "books": {
        "columns": ["id INTEGER PK", "title TEXT", "author TEXT", "url TEXT", "description TEXT"],
    },
    "institutes": {
        "columns": ["id INTEGER PK", "name TEXT", "city TEXT", "website TEXT", "description TEXT"],
    },
    "job_sectors": {
        "columns": ["id INTEGER PK", "name TEXT", "description TEXT"],
    },
    "node_books": {"columns": ["node_id FK→career_nodes", "book_id FK→books"], "type": "junction"},
    "node_institutes": {"columns": ["node_id FK→career_nodes", "institute_id FK→institutes"], "type": "junction"},
    "node_job_sectors": {"columns": ["node_id FK→career_nodes", "job_sector_id FK→job_sectors"], "type": "junction"},
}


# ── API route map ────────────────────────────────────────────────────────────
API_ROUTES = {
    "public": {
        "GET /api/health": "resources.py",
        "GET /api/streams": "streams.py",
        "GET /api/streams/<id>": "streams.py",
        "GET /api/streams/<id>/nodes": "nodes.py",
        "GET /api/nodes/<id>": "nodes.py",
        "GET /api/nodes/<id>/children": "nodes.py",
        "GET /api/nodes/<id>/details": "nodes.py",
        "GET /api/books": "resources.py",
        "GET /api/institutes": "resources.py",
        "GET /api/job_sectors": "resources.py",
    },
    "admin": {
        "POST /api/admin/login": "auth.py",
        "GET /api/admin/verify": "auth.py",
        "POST /api/admin/streams": "streams.py",
        "PUT /api/admin/streams/<id>": "streams.py",
        "DELETE /api/admin/streams/<id>": "streams.py",
        "GET /api/admin/nodes": "nodes.py",
        "GET /api/admin/nodes/leaves": "nodes.py",
        "POST /api/admin/nodes": "nodes.py",
        "PUT /api/admin/nodes/<id>": "nodes.py",
        "DELETE /api/admin/nodes/<id>": "nodes.py",
        "GET /api/admin/nodes/<id>/assignments": "nodes.py",
        "PUT /api/admin/nodes/<id>/assignments": "nodes.py",
        "GET /api/admin/books": "books.py",
        "POST /api/admin/books": "books.py",
        "PUT /api/admin/books/<id>": "books.py",
        "DELETE /api/admin/books/<id>": "books.py",
        "GET /api/admin/institutes": "institutes.py",
        "POST /api/admin/institutes": "institutes.py",
        "PUT /api/admin/institutes/<id>": "institutes.py",
        "DELETE /api/admin/institutes/<id>": "institutes.py",
        "GET /api/admin/job_sectors": "sectors.py",
        "POST /api/admin/job_sectors": "sectors.py",
        "PUT /api/admin/job_sectors/<id>": "sectors.py",
        "DELETE /api/admin/job_sectors/<id>": "sectors.py",
    },
}


# ── Naming conventions ──────────────────────────────────────────────────────
NAMING = {
    "tables": "snake_case plural",
    "columns": "snake_case",
    "functions": "snake_case (verb_noun: admin_create_node)",
    "json_keys": "snake_case",
    "blueprint_names": "<scope>_<entity> (public_nodes, admin_books)",
    "modules": "snake_case",
    "junction_tables": "node_<entity_plural>",
}


# ── Hotspots ─────────────────────────────────────────────────────────────────
HOTSPOTS = [
    {"file": "api/blueprints/admin/nodes.py", "lines": 311, "reason": "largest file, handles CRUD + assignments"},
    {"file": "api/blueprints/public/nodes.py", "lines": 149, "reason": "recursive tree traversal"},
]


# ── ProjectConfig (unified access) ──────────────────────────────────────────

@dataclass
class ProjectConfig:
    """All project intelligence in one place."""

    project_root: pathlib.Path = PROJECT_ROOT
    api_dir: pathlib.Path = API_DIR
    blueprints_dir: pathlib.Path = BLUEPRINTS_DIR
    db_dir: pathlib.Path = DB_DIR
    skill_profile: dict[str, Any] = field(default_factory=lambda: PROJECT_SKILL_PROFILE)
    db_tables: dict[str, Any] = field(default_factory=lambda: DB_TABLES)
    api_routes: dict[str, Any] = field(default_factory=lambda: API_ROUTES)
    naming: dict[str, str] = field(default_factory=lambda: NAMING)
    hotspots: list[dict] = field(default_factory=lambda: HOTSPOTS)

    # Pipeline settings
    review_max_loops: int = 3
    qa_max_loops: int = 3

    @classmethod
    def load(cls) -> ProjectConfig:
        return cls()
