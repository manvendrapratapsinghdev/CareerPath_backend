"""
Data Enrichment Pipeline for CareerPath

Crawls web APIs for book/institute/job-sector metadata,
verifies quality with Claude AI, and inserts into SQLite.

Usage:
    python -m data_enrichment run books
    python -m data_enrichment status
"""
