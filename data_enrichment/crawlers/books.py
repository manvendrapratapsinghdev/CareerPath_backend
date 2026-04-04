"""Book crawler using Google Books API with Open Library fallback."""
from __future__ import annotations

import urllib.parse

from data_enrichment.config import (
    GOOGLE_BOOKS_API,
    GOOGLE_BOOKS_API_KEY,
    OPEN_LIBRARY_SEARCH_API,
)
from data_enrichment.crawlers.base import BaseCrawler
from data_enrichment.models import BookEnrichment, _now


class BookCrawler(BaseCrawler):

    def crawl_batch(self, items: list[BookEnrichment]) -> list[BookEnrichment]:
        for item in items:
            if item.status not in ("pending",):
                continue
            self._crawl_single(item)
            self._rate_limit()
        return items

    def _crawl_single(self, item: BookEnrichment) -> None:
        # Try Open Library first (fully free, no rate limits)
        result = self._search_open_library(item.title, item.author)
        if result and result.get("description"):
            item.url = result.get("url")
            item.description = result.get("description")
            item.source_api = "open_library"
            item.status = "crawled"
            item.crawled_at = _now()
            self.log.info("Open Library: %s", item.title)
            return

        # Fallback to Google Books (needs API key for reliable access)
        gb_result = self._search_google_books(item.title, item.author) if GOOGLE_BOOKS_API_KEY else None
        if gb_result:
            item.url = gb_result.get("url") or (result or {}).get("url")
            item.description = gb_result.get("description")
            item.source_api = "google_books"
            item.status = "crawled"
            item.crawled_at = _now()
            self.log.info("Google Books: %s", item.title)
            return

        # Open Library URL-only (no description but at least has a link)
        if result and result.get("url"):
            item.url = result.get("url")
            item.description = result.get("description")
            item.source_api = "open_library"
            item.status = "crawled"
            item.crawled_at = _now()
            self.log.info("Open Library (URL only): %s", item.title)
            return

        item.status = "no_data"
        self.log.warning("No data found: %s", item.title)

    def _search_google_books(self, title: str, author: str | None) -> dict | None:
        query = f"intitle:{title}"
        if author:
            # Use first author name for better matching
            first_author = author.split(",")[0].split("&")[0].strip()
            query += f"+inauthor:{first_author}"

        params = {"q": query, "maxResults": 1}
        if GOOGLE_BOOKS_API_KEY:
            params["key"] = GOOGLE_BOOKS_API_KEY
        data = self._get_json(GOOGLE_BOOKS_API, params=params)
        if not data or data.get("totalItems", 0) == 0:
            return None

        items = data.get("items", [])
        if not items:
            return None

        info = items[0].get("volumeInfo", {})
        url = info.get("infoLink") or info.get("canonicalVolumeLink")
        description = info.get("description")

        if not url and not description:
            return None

        return {"url": url, "description": description}

    def _search_open_library(self, title: str, author: str | None) -> dict | None:
        params = {"title": title, "limit": 1}
        if author:
            params["author"] = author.split(",")[0].split("&")[0].strip()

        data = self._get_json(OPEN_LIBRARY_SEARCH_API, params=params)
        if not data or data.get("numFound", 0) == 0:
            return None

        docs = data.get("docs", [])
        if not docs:
            return None

        doc = docs[0]
        key = doc.get("key", "")  # e.g. /works/OL12345W
        url = f"https://openlibrary.org{key}" if key else None

        # Fetch description from the works API (search results rarely include it)
        description = None
        if key:
            works_data = self._get_json(f"https://openlibrary.org{key}.json")
            if works_data:
                desc = works_data.get("description")
                if isinstance(desc, dict):
                    description = desc.get("value")
                elif isinstance(desc, str):
                    description = desc

        # Fallback: first_sentence from search results
        if not description:
            first_sentence = doc.get("first_sentence")
            if isinstance(first_sentence, list) and first_sentence:
                description = first_sentence[0]
            elif isinstance(first_sentence, str):
                description = first_sentence

        # Fallback: subjects
        if not description:
            subjects = doc.get("subject", [])[:5]
            if subjects:
                description = f"Covers topics: {', '.join(subjects)}."

        if not url and not description:
            return None

        return {"url": url, "description": description}
