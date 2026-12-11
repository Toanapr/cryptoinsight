"""Interface for news sources (RSS, HTTP APIs, crawlers)."""

from typing import Protocol

from app.contracts.news import NewsItem


class NewsProvider(Protocol):
    def fetch(self) -> list[NewsItem]:
        """Return the latest items from the source, normalised to `NewsItem`."""
        ...
