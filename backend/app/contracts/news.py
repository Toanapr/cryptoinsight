"""News contracts: collected items and their sentiment."""

from typing import Annotated, Literal

from pydantic import Field, FiniteFloat, StringConstraints

from app.contracts.market import ContractModel, Sha256Hex, TimestampMs

__all__ = ["Coin", "NewsItem", "SentimentLabel", "SentimentResult"]

# Upper-case coin ticker, e.g. "BTC".
Coin = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9]+$")]
SentimentLabel = Literal["positive", "neutral", "negative"]


class NewsItem(ContractModel):
    id: Sha256Hex = Field(description="SHA-256 of the normalised URL")
    title: Annotated[str, Field(min_length=1)]
    content: str
    source: Annotated[str, Field(min_length=1)]
    url: Annotated[str, StringConstraints(pattern=r"^https?://\S+$")]
    published_at: TimestampMs
    crawled_at: TimestampMs
    related_coins: list[Coin]


class SentimentResult(ContractModel):
    news_id: Sha256Hex
    label: SentimentLabel
    score: Annotated[FiniteFloat, Field(ge=0, le=1, description="Probability of label")]
    model_version: Annotated[str, Field(min_length=1)]
    analyzed_at: TimestampMs
