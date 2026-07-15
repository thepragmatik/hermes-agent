"""trafilatura web content extraction — plugin form.

Subclasses :class:`agent.web_search_provider.WebSearchProvider`. Provides
offline, local HTML→Markdown extraction using the trafilatura library.
No API key required. Search-only backends (ddgs, searxng) can pair
with this provider for search+extract without any paid service.

Config keys this provider responds to::

    web:
      extract_backend: "trafilatura"

No env vars required.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

import httpx
from agent.web_search_provider import WebSearchProvider

logger = logging.getLogger(__name__)

_USER_AGENT = (
    "Mozilla/5.0 (compatible; HermesAgent/1.0; "
    "+https://hermes-agent.nousresearch.com)"
)
_HTTP_TIMEOUT_S = 30


class TrafilaturaWebSearchProvider(WebSearchProvider):
    """Local content extraction via trafilatura — no API key needed."""

    @property
    def name(self) -> str:
        return "trafilatura"

    @property
    def display_name(self) -> str:
        return "trafilatura (local HTML extraction)"

    def is_available(self) -> bool:
        """Return True when the trafilatura package is importable."""
        try:
            import trafilatura  # noqa: F401
            return True
        except ImportError:
            return False

    def supports_search(self) -> bool:
        return False

    def supports_extract(self) -> bool:
        return True

    def extract(self, urls: List[str], **kwargs: Any) -> List[Dict[str, Any]]:
        """Fetch each URL and extract clean Markdown content via trafilatura.

        Args:
            urls: List of URL strings to extract.
            **kwargs: Forward-compat (format, char_limit, include_raw).

        Returns:
            List of dicts, one per URL, matching the
            ``web_search_provider.WebSearchProvider`` result contract.
        """
        import urllib.parse

        results: List[Dict[str, Any]] = []
        for url in urls:
            try:
                parsed = urllib.parse.urlparse(url)
                if parsed.scheme not in ("http", "https"):
                    results.append({
                        "url": url,
                        "title": "",
                        "content": "",
                        "error": f"Unsupported URL scheme: {parsed.scheme}",
                    })
                    continue

                # Fetch the page
                resp = httpx.get(
                    url,
                    headers={"User-Agent": _USER_AGENT},
                    timeout=_HTTP_TIMEOUT_S,
                    follow_redirects=True,
                )
                resp.raise_for_status()
                raw_html = resp.text

                # Extract via trafilatura
                from trafilatura import extract

                title = extract(
                    raw_html,
                    output_format="txt",
                    include_links=False,
                    include_images=False,
                    include_tables=False,
                    favor_precision=True,
                )
                title = (title or "").strip().split("\n")[0][:200]

                content = extract(
                    raw_html,
                    output_format="markdown",
                    include_links=True,
                    include_images=False,
                    include_tables=True,
                    favor_recall=True,
                )

                results.append({
                    "url": url,
                    "title": title,
                    "content": content or "",
                    "raw_content": content or "",
                    "metadata": {},
                })

            except httpx.HTTPStatusError as exc:
                logger.warning("HTTP error fetching %s: %s", url, exc)
                results.append({
                    "url": url,
                    "title": "",
                    "content": "",
                    "error": f"HTTP {exc.response.status_code} fetching URL",
                })
            except httpx.RequestError as exc:
                logger.warning("Network error fetching %s: %s", url, exc)
                results.append({
                    "url": url,
                    "title": "",
                    "content": "",
                    "error": f"Network error: {exc}",
                })
            except Exception as exc:
                logger.warning("Extraction error for %s: %s", url, exc)
                results.append({
                    "url": url,
                    "title": "",
                    "content": "",
                    "error": f"Extraction failed: {exc}",
                })

        return results

    def get_setup_schema(self) -> Dict[str, Any]:
        return {
            "name": "trafilatura",
            "badge": "free · no key · local extraction",
            "tag": (
                "Local HTML→Markdown extraction via trafilatura — "
                "no API key needed, works offline"
            ),
            "env_vars": [],
        }
