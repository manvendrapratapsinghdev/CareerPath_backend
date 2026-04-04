"""
CareerPath Multi-Agent Development Pipeline

A 7-agent orchestration system with strict gating and retry loops:
  RequirementAgent → TaskBreakdownAgent → Developer → Review → QA → Commit

Usage:
    python -m agents run "Add exams CRUD with public listing and admin management"
    python -m agents plan "Add scholarships feature"
    python -m agents status
"""

from agents.pipeline import TeamLead
from agents.config import ProjectConfig

__all__ = ["TeamLead", "ProjectConfig"]
__version__ = "2.0.0"
