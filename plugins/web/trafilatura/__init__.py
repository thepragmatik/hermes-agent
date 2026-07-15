"""trafilatura web extraction plugin — bundled, auto-loaded.

Backed by the ``trafilatura`` Python package. No API key required.
Provides local HTML→Markdown content extraction without any external
API call. Pairs naturally with search-only providers (ddgs, searxng).
"""

from __future__ import annotations

from plugins.web.trafilatura.provider import TrafilaturaWebSearchProvider


def register(ctx) -> None:
    """Register the trafilatura provider with the plugin context."""
    ctx.register_web_search_provider(TrafilaturaWebSearchProvider())
