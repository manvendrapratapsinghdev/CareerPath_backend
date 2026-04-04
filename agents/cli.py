"""
CLI for the multi-agent development pipeline.

Usage:
    python -m agents run "Add exams CRUD with public listing and admin management"
    python -m agents plan "Add scholarships CRUD"
    python -m agents status
    python -m agents resume
    python -m agents validate
    python -m agents profile
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys

from agents.config import PROJECT_ROOT, PROJECT_SKILL_PROFILE, HOTSPOTS, ProjectConfig
from agents.pipeline import TeamLead, PipelineError
from agents.state import PipelineState


def cmd_run(args):
    """Full pipeline execution."""
    lead = TeamLead()
    try:
        result = lead.run(args.feature)
        _print_result(result)
    except PipelineError as e:
        print(f"\n  ✗ Pipeline FAILED: {e}\n")
        sys.exit(1)


def cmd_plan(args):
    """Dry-run: requirement + task breakdown only."""
    lead = TeamLead()
    result = lead.plan(args.feature)

    if "error" in result:
        print(f"\n  ✗ Plan failed: {result['error']}\n")
        sys.exit(1)

    print("\n  === PLAN ===\n")

    req = result.get("requirement", {})
    print(f"  Feature: {req.get('title', 'Unknown')}")
    print(f"  Entity: {req.get('entity_name', '?')} → {req.get('entity_plural', '?')}")
    print()

    print("  Functional Requirements:")
    for r in req.get("functional_requirements", []):
        print(f"    - {r}")

    print()
    print("  Acceptance Criteria:")
    for c in req.get("acceptance_criteria", []):
        print(f"    - {c}")

    print()
    print("  Edge Cases:")
    for e in req.get("edge_cases", []):
        print(f"    - {e}")

    print()
    print(f"  Tasks ({result.get('task_count', 0)}):")
    for t in result.get("tasks", []):
        deps = f" (depends: {', '.join(t.get('depends_on', []))})" if t.get("depends_on") else ""
        print(f"    [{t.get('priority', '?')}] {t.get('title', '?')}{deps}")
        for f in t.get("files_to_create", []):
            print(f"      + {f}")
        for f in t.get("files_to_modify", []):
            print(f"      ~ {f}")

    print()


def cmd_status(args):
    """Show current pipeline state."""
    if not PipelineState.exists():
        print("\n  No active pipeline.\n")
        return

    state = PipelineState.load()
    summary = state.summary()

    print("\n  === PIPELINE STATUS ===\n")
    for k, v in summary.items():
        print(f"    {k:>20}: {v}")

    if state.atomic_tasks:
        print("\n  Tasks:")
        for t in state.atomic_tasks:
            tid = t.get("id", "?")
            ts = state.task_states.get(tid, {})
            status = ts.get("status", "pending")
            review = ts.get("review_status", "-")
            qa = ts.get("qa_status", "-")
            commit = ts.get("commit_hash", "-")
            icon = "✓" if status == "committed" else "✗" if status == "failed" else "○"
            print(f"    {icon} {t.get('title', '?')}")
            print(f"      status={status} review={review} qa={qa} commit={commit}")

    print()


def cmd_resume(args):
    """Resume an interrupted pipeline."""
    if not PipelineState.exists():
        print("\n  No pipeline state to resume.\n")
        sys.exit(1)

    state = PipelineState.load()
    lead = TeamLead()
    try:
        result = lead.run(state.feature_description, resume=True)
        _print_result(result)
    except PipelineError as e:
        print(f"\n  ✗ Pipeline FAILED: {e}\n")
        sys.exit(1)


def cmd_validate(args):
    """Run validation checks on the codebase."""
    print("\n  Running validation...\n")

    # Lint
    for tool in ["ruff check .", "flake8 --max-line-length=120 ."]:
        try:
            result = subprocess.run(
                tool.split(), capture_output=True, text=True,
                cwd=str(PROJECT_ROOT), timeout=30,
            )
            print(f"  {tool.split()[0]}: {'PASS' if result.returncode == 0 else 'ISSUES'}")
            if result.stdout.strip():
                for line in result.stdout.strip().split("\n")[:10]:
                    print(f"    {line}")
            break
        except FileNotFoundError:
            continue

    print()


def cmd_profile(args):
    """Show project skill profile."""
    print("\n  === PROJECT SKILL PROFILE ===\n")
    for k, v in PROJECT_SKILL_PROFILE.items():
        print(f"    {k:>25}: {v}")

    print("\n  === HOTSPOTS ===\n")
    for h in HOTSPOTS:
        print(f"    {h['file']} ({h['lines']} lines) — {h['reason']}")

    print()


def cmd_reset(args):
    """Clear pipeline state."""
    state = PipelineState()
    state.reset()
    print("  Pipeline state cleared.\n")


def _print_result(result: dict):
    print("\n  === PIPELINE RESULT ===\n")
    for k, v in result.items():
        print(f"    {k:>20}: {v}")
    print()


def main():
    parser = argparse.ArgumentParser(
        prog="agents",
        description="CareerPath multi-agent development pipeline",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Debug logging")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Run full pipeline for a feature")
    p_run.add_argument("feature", help="Feature description in natural language")
    p_run.set_defaults(func=cmd_run)

    p_plan = sub.add_parser("plan", help="Dry-run: requirement + breakdown only")
    p_plan.add_argument("feature", help="Feature description")
    p_plan.set_defaults(func=cmd_plan)

    p_status = sub.add_parser("status", help="Show pipeline status")
    p_status.set_defaults(func=cmd_status)

    p_resume = sub.add_parser("resume", help="Resume interrupted pipeline")
    p_resume.set_defaults(func=cmd_resume)

    p_validate = sub.add_parser("validate", help="Run validation on codebase")
    p_validate.set_defaults(func=cmd_validate)

    p_profile = sub.add_parser("profile", help="Show project skill profile")
    p_profile.set_defaults(func=cmd_profile)

    p_reset = sub.add_parser("reset", help="Clear pipeline state")
    p_reset.set_defaults(func=cmd_reset)

    args = parser.parse_args()

    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s │ %(name)-28s │ %(levelname)-7s │ %(message)s",
        datefmt="%H:%M:%S",
    )

    args.func(args)


if __name__ == "__main__":
    main()
