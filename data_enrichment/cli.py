"""CLI for the data enrichment pipeline.

Designed to be driven by Claude Code:
  1. `crawl`  — fetch from web APIs / generate templates
  2. `apply`  — apply filled templates (institutes, job_sectors)
  3. `verify` — auto-approve crawled data (Claude Code reviews first)
  4. `insert` — write verified data to DB
  5. `run`    — full pipeline (crawl + verify + insert)
"""
from __future__ import annotations

import argparse
import logging
import shutil

from data_enrichment.config import TEMP_DIR
from data_enrichment.pipeline import EnrichmentPipeline, get_status

RESOURCE_TYPES = ["books", "institutes", "job_sectors"]


def cmd_crawl(args):
    pipe = EnrichmentPipeline(
        resource_type=args.resource,
        stages=["crawl"],
        batch_size=args.batch_size,
        resume=args.resume,
    )
    result = pipe.run()
    _print_result(result)


def cmd_apply(args):
    """Apply filled template for institutes/job_sectors."""
    pipe = EnrichmentPipeline(
        resource_type=args.resource,
        stages=["apply"],
        resume=True,
    )
    result = pipe.run()
    _print_result(result)


def cmd_verify(args):
    pipe = EnrichmentPipeline(
        resource_type=args.resource,
        stages=["verify"],
        resume=True,
    )
    result = pipe.run()
    _print_result(result)


def cmd_insert(args):
    pipe = EnrichmentPipeline(
        resource_type=args.resource,
        stages=["insert"],
        resume=True,
    )
    result = pipe.run()
    _print_result(result)


def cmd_run(args):
    if args.resource == "all":
        for rtype in RESOURCE_TYPES:
            print(f"\n{'='*60}")
            print(f"  Running pipeline: {rtype}")
            print(f"{'='*60}")
            _run_single(rtype, args.batch_size, args.resume)
        return
    _run_single(args.resource, args.batch_size, args.resume)


def _run_single(resource: str, batch_size: int | None, resume: bool):
    # For books: crawl + verify + insert
    # For institutes/job_sectors: crawl generates template (Claude Code fills it)
    # then apply + verify + insert
    if resource == "books":
        stages = ["crawl", "verify", "insert"]
    else:
        stages = ["crawl"]  # generates template, Claude Code fills it next

    pipe = EnrichmentPipeline(
        resource_type=resource,
        stages=stages,
        batch_size=batch_size,
        resume=resume,
    )
    result = pipe.run()
    _print_result(result)


def cmd_status(args):
    status = get_status()
    print("\n  Data Enrichment Status")
    print("  " + "=" * 50)
    for rtype, info in status.items():
        print(f"\n  [{rtype}]")
        for k, v in info.items():
            print(f"    {k:>12}: {v}")
    print()


def cmd_reset(args):
    rtype = args.resource
    if rtype == "all":
        if TEMP_DIR.exists():
            shutil.rmtree(TEMP_DIR)
            TEMP_DIR.mkdir(parents=True, exist_ok=True)
            (TEMP_DIR / ".gitkeep").touch()
        print("Reset all enrichment data.")
        return

    for suffix in ("_data.json", "_progress.json", "_template.json", "_review.json"):
        path = TEMP_DIR / f"{rtype}{suffix}"
        if path.exists():
            path.unlink()
    print(f"Reset enrichment data for: {rtype}")


def _print_result(result: dict):
    print(f"\n  Pipeline Result: {result['resource_type']}")
    print("  " + "-" * 40)
    print(f"    Total:       {result['total']}")
    print(f"    Crawled:     {result['crawled']}")
    print(f"    Verified:    {result['verified']}")
    print(f"    Rejected:    {result['rejected']}")
    print(f"    No Data:     {result.get('no_data', 0)}")
    print(f"    Inserted:    {result['inserted']}")
    print(f"    Pending:     {result.get('pending', 0)}")
    if result.get("interrupted"):
        print("    (interrupted — progress saved)")
    print()


def main():
    parser = argparse.ArgumentParser(
        prog="data_enrichment",
        description="CareerPath data enrichment pipeline (driven by Claude Code)",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable debug logging"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # crawl
    p_crawl = sub.add_parser("crawl", help="Crawl web APIs / generate templates")
    p_crawl.add_argument("resource", choices=RESOURCE_TYPES)
    p_crawl.add_argument("--batch-size", type=int, default=None)
    p_crawl.add_argument("--resume", action="store_true", default=True)
    p_crawl.add_argument("--no-resume", dest="resume", action="store_false")
    p_crawl.set_defaults(func=cmd_crawl)

    # apply (for templates filled by Claude Code)
    p_apply = sub.add_parser("apply", help="Apply filled template (institutes/jobs)")
    p_apply.add_argument("resource", choices=["institutes", "job_sectors"])
    p_apply.set_defaults(func=cmd_apply)

    # verify
    p_verify = sub.add_parser("verify", help="Approve crawled data for insertion")
    p_verify.add_argument("resource", choices=RESOURCE_TYPES)
    p_verify.set_defaults(func=cmd_verify)

    # insert
    p_insert = sub.add_parser("insert", help="Insert verified data into DB")
    p_insert.add_argument("resource", choices=RESOURCE_TYPES)
    p_insert.set_defaults(func=cmd_insert)

    # run (full pipeline)
    p_run = sub.add_parser("run", help="Run full pipeline")
    p_run.add_argument("resource", choices=RESOURCE_TYPES + ["all"])
    p_run.add_argument("--batch-size", type=int, default=None)
    p_run.add_argument("--resume", action="store_true", default=True)
    p_run.add_argument("--no-resume", dest="resume", action="store_false")
    p_run.set_defaults(func=cmd_run)

    # status
    p_status = sub.add_parser("status", help="Show enrichment progress")
    p_status.set_defaults(func=cmd_status)

    # reset
    p_reset = sub.add_parser("reset", help="Clear temp data and start fresh")
    p_reset.add_argument("resource", choices=RESOURCE_TYPES + ["all"])
    p_reset.set_defaults(func=cmd_reset)

    args = parser.parse_args()

    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    args.func(args)


if __name__ == "__main__":
    main()
