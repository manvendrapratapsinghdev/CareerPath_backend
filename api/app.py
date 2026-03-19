"""Thin shim – keeps `from api.app import app` working for run.py and the Flask CLI."""
from api import app  # noqa: F401
