"""Base crawler with shared HTTP session, rate-limiting, and retry logic."""
from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod

import requests

from data_enrichment.config import (
    CRAWL_DELAY_SECONDS,
    MAX_RETRIES,
    REQUEST_TIMEOUT,
    RETRY_BACKOFF_BASE,
)


class BaseCrawler(ABC):
    def __init__(self, delay: float = CRAWL_DELAY_SECONDS):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": "CareerPath-DataEnrichment/1.0"}
        )
        self.log = logging.getLogger(f"enrichment.crawler.{self.__class__.__name__}")

    @abstractmethod
    def crawl_batch(self, items: list) -> list:
        """Crawl a batch of items. Return the same items with crawled fields populated."""

    def _get_json(self, url: str, params: dict | None = None) -> dict | None:
        """GET request with retries and exponential backoff."""
        for attempt in range(MAX_RETRIES):
            try:
                resp = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT)
                if resp.status_code == 429:
                    wait = RETRY_BACKOFF_BASE ** (attempt + 1)
                    self.log.warning("Rate limited, waiting %ds", wait)
                    time.sleep(wait)
                    continue
                resp.raise_for_status()
                return resp.json()
            except requests.RequestException as exc:
                wait = RETRY_BACKOFF_BASE ** (attempt + 1)
                self.log.warning("Request failed (attempt %d): %s", attempt + 1, exc)
                if attempt < MAX_RETRIES - 1:
                    time.sleep(wait)
        return None

    def _rate_limit(self):
        time.sleep(self.delay)
