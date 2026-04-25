"""
Web search module.

Supports two backends:
  - SerpAPI  (SERPAPI_KEY)
  - Google Custom Search API  (GOOGLE_CSE_KEY + GOOGLE_CSE_CX)

Usage:
    from modules.web_search import WebSearcher
    searcher = WebSearcher()
    results = searcher.search("生成AI 最新トレンド 2025", num=10)
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

import requests

import config


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str
    source: str = ""
    published_date: str = ""
    position: int = 0
    extra: dict = field(default_factory=dict)


class WebSearchError(Exception):
    pass


class WebSearcher:
    """
    Unified web search client.
    Auto-detects available API key (SerpAPI first, then Google CSE).
    """

    def __init__(self):
        if config.SERPAPI_KEY:
            self._backend = "serpapi"
        elif config.GOOGLE_CSE_KEY and config.GOOGLE_CSE_CX:
            self._backend = "google_cse"
        else:
            raise WebSearchError(
                "検索APIキーが設定されていません。"
                " .env に SERPAPI_KEY または GOOGLE_CSE_KEY+GOOGLE_CSE_CX を設定してください。"
            )

    # ── Public ──────────────────────────────────────────────────────────────

    def search(
        self,
        query: str,
        num: int = 10,
        lang: str = "ja",
        country: str = "jp",
        retry: int = 3,
        retry_delay: float = 2.0,
        crawlable_only: bool = False,
        prioritize_crawlable: bool = True,
    ) -> list[SearchResult]:
        """
        Execute a web search and return a list of SearchResult objects.

        Args:
            query: Search query string.
            num: Number of results to retrieve (max 10 for Google CSE free tier).
            lang: Language code (e.g. "ja", "en").
            country: Country code (e.g. "jp", "us").
            retry: Number of retry attempts on transient errors.
            retry_delay: Seconds to wait between retries (doubles each attempt).
            crawlable_only: If True, return only results from the crawlable allowlist.
            prioritize_crawlable: If True, sort results so crawlable high-value sites appear first.

        Returns:
            List of SearchResult objects.
        """
        from modules.crawlable_sites import filter_crawlable, sort_by_priority

        for attempt in range(1, retry + 1):
            try:
                if self._backend == "serpapi":
                    results = self._search_serpapi(query, num, lang, country)
                else:
                    results = self._search_google_cse(query, num, lang, country)

                if crawlable_only:
                    results = filter_crawlable(results)
                if prioritize_crawlable:
                    results = sort_by_priority(results)
                return results
            except WebSearchError:
                raise
            except Exception as exc:
                if attempt == retry:
                    raise WebSearchError(f"検索に失敗しました: {exc}") from exc
                time.sleep(retry_delay * attempt)
        return []

    # ── Private: SerpAPI ─────────────────────────────────────────────────────

    def _search_serpapi(
        self, query: str, num: int, lang: str, country: str
    ) -> list[SearchResult]:
        params = {
            "api_key": config.SERPAPI_KEY,
            "engine": "google",
            "q": query,
            "num": num,
            "hl": lang,
            "gl": country,
        }
        resp = requests.get("https://serpapi.com/search", params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        if "error" in data:
            raise WebSearchError(f"SerpAPI エラー: {data['error']}")

        results: list[SearchResult] = []
        for i, item in enumerate(data.get("organic_results", []), start=1):
            results.append(
                SearchResult(
                    title=item.get("title", ""),
                    url=item.get("link", ""),
                    snippet=item.get("snippet", ""),
                    source=item.get("source", ""),
                    published_date=item.get("date", ""),
                    position=i,
                    extra={
                        "displayed_link": item.get("displayed_link", ""),
                        "rich_snippet": item.get("rich_snippet", {}),
                    },
                )
            )
        return results

    # ── Private: Google Custom Search API ────────────────────────────────────

    def _search_google_cse(
        self, query: str, num: int, lang: str, country: str
    ) -> list[SearchResult]:
        # Google CSE free tier: max 10 per request
        num = min(num, 10)
        params = {
            "key": config.GOOGLE_CSE_KEY,
            "cx": config.GOOGLE_CSE_CX,
            "q": query,
            "num": num,
            "lr": f"lang_{lang}",
            "gl": country,
        }
        resp = requests.get(
            "https://www.googleapis.com/customsearch/v1",
            params=params,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        if "error" in data:
            raise WebSearchError(
                f"Google CSE エラー: {data['error'].get('message', data['error'])}"
            )

        results: list[SearchResult] = []
        for i, item in enumerate(data.get("items", []), start=1):
            pagemap = item.get("pagemap", {})
            metatags = pagemap.get("metatags", [{}])[0]
            results.append(
                SearchResult(
                    title=item.get("title", ""),
                    url=item.get("link", ""),
                    snippet=item.get("snippet", "").replace("\n", " "),
                    source=item.get("displayLink", ""),
                    published_date=metatags.get(
                        "article:published_time",
                        metatags.get("og:updated_time", ""),
                    ),
                    position=i,
                    extra={
                        "image": (
                            pagemap.get("cse_image", [{}])[0].get("src", "")
                            if pagemap.get("cse_image")
                            else ""
                        ),
                    },
                )
            )
        return results
