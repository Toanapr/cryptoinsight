"""Interface for sentiment models that label a news item."""

from typing import Protocol

from app.contracts.news import NewsItem, SentimentResult


class SentimentAnalyzer(Protocol):
    def analyze(self, item: NewsItem) -> SentimentResult:
        """Label one news item as positive, neutral or negative with a score."""
        ...
