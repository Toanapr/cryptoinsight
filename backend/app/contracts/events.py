"""Domain events exchanged between processes over Redis pub/sub.

Every event shares one envelope: ``type`` (the event name), ``occurred_at`` (UTC epoch
milliseconds) and a typed ``payload``. Each event travels on its own Redis channel,
built by :func:`event_channel`.
"""

import time
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, TypeAdapter, model_validator

from app.contracts.backtest import ExperimentStatus, Metrics
from app.contracts.market import (
    Candle,
    ContractModel,
    Exchange,
    Sha256Hex,
    Symbol,
    Timeframe,
    TimestampMs,
)
from app.contracts.news import SentimentResult
from app.contracts.search import LeaderboardEntry, SearchRun

EVENT_CHANNEL_PREFIX = "events:"

Id = Annotated[str, Field(min_length=1)]


def now_ms() -> int:
    """Current UTC time as integer epoch milliseconds."""
    return time.time_ns() // 1_000_000


def event_channel(event_type: str) -> str:
    """Redis pub/sub channel carrying events of ``event_type``, e.g. ``events:CandleClosed``."""
    return f"{EVENT_CHANNEL_PREFIX}{event_type}"


class Event[P: BaseModel](BaseModel, frozen=True):
    """Shared envelope. Concrete events fix ``type`` to a literal and ``payload`` to a model.

    Events are immutable facts, so the envelope is frozen; that also lets each subclass narrow
    ``type`` to a literal. It mirrors ``ContractModel``'s strictness on unknown fields
    instead of inheriting it, because a frozen class cannot extend a mutable one.
    """

    model_config = ConfigDict(extra="forbid")

    type: str
    occurred_at: TimestampMs = Field(default_factory=now_ms)
    payload: P

    @classmethod
    def event_type(cls) -> str:
        """The ``type`` value of a concrete event class."""
        default = cls.model_fields["type"].default
        if not isinstance(default, str):
            raise TypeError(f"{cls.__name__} does not declare a fixed event type")
        return default

    def channel(self) -> str:
        """Redis channel this event is published on."""
        return event_channel(self.type)


# Payloads that are not a shared contract type on their own.


class StrategyGeneratedPayload(ContractModel):
    search_run_id: Id
    spec_hash: Sha256Hex


class BacktestStartedPayload(ContractModel):
    job_id: Id
    spec_hash: Sha256Hex


class BacktestCompletedPayload(ContractModel):
    """Outcome of one backtest job: metrics on success, an error message on failure."""

    job_id: Id
    experiment_id: Id
    status: ExperimentStatus
    num_trades: NonNegativeInt
    metrics: Metrics | None = None
    error: str | None = None

    @model_validator(mode="after")
    def _check_outcome(self) -> Self:
        if self.status == "failed":
            if not self.error:
                raise ValueError("a failed backtest needs an error")
            if self.metrics is not None:
                raise ValueError("a failed backtest has no metrics")
        elif self.error is not None:
            raise ValueError("a completed backtest has no error")
        return self


class StrategyEvaluatedPayload(ContractModel):
    experiment_id: Id
    metrics: Metrics


class LeaderboardUpdatedPayload(ContractModel):
    exchange: Exchange
    symbol: Symbol
    timeframe: Timeframe
    entries: list[LeaderboardEntry]


class NewsCollectedPayload(ContractModel):
    news_id: Sha256Hex


# Concrete events. The ``type`` string equals the class name.


class CandleUpdated(Event[Candle], frozen=True):
    """A candle that is still forming."""

    type: Literal["CandleUpdated"] = "CandleUpdated"


class CandleClosed(Event[Candle], frozen=True):
    """A candle that has closed."""

    type: Literal["CandleClosed"] = "CandleClosed"


class StrategyGenerated(Event[StrategyGeneratedPayload], frozen=True):
    type: Literal["StrategyGenerated"] = "StrategyGenerated"


class BacktestStarted(Event[BacktestStartedPayload], frozen=True):
    type: Literal["BacktestStarted"] = "BacktestStarted"


class BacktestCompleted(Event[BacktestCompletedPayload], frozen=True):
    type: Literal["BacktestCompleted"] = "BacktestCompleted"


class StrategyEvaluated(Event[StrategyEvaluatedPayload], frozen=True):
    type: Literal["StrategyEvaluated"] = "StrategyEvaluated"


class LeaderboardUpdated(Event[LeaderboardUpdatedPayload], frozen=True):
    type: Literal["LeaderboardUpdated"] = "LeaderboardUpdated"


class SearchStatusChanged(Event[SearchRun], frozen=True):
    type: Literal["SearchStatusChanged"] = "SearchStatusChanged"


class NewsCollected(Event[NewsCollectedPayload], frozen=True):
    type: Literal["NewsCollected"] = "NewsCollected"


class SentimentAnalyzed(Event[SentimentResult], frozen=True):
    type: Literal["SentimentAnalyzed"] = "SentimentAnalyzed"


type AnyEvent = Annotated[
    CandleUpdated
    | CandleClosed
    | StrategyGenerated
    | BacktestStarted
    | BacktestCompleted
    | StrategyEvaluated
    | LeaderboardUpdated
    | SearchStatusChanged
    | NewsCollected
    | SentimentAnalyzed,
    Field(discriminator="type"),
]

_any_event_adapter: TypeAdapter[AnyEvent] = TypeAdapter(AnyEvent)


def parse_event(raw: str | bytes) -> AnyEvent:
    """Decode a JSON message from an ``events:*`` channel into its concrete event class.

    Raises ``pydantic.ValidationError`` for malformed JSON, unknown types or bad payloads.
    """
    return _any_event_adapter.validate_json(raw)
