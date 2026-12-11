import pytest
from pydantic import ValidationError

from app.contracts.backtest import Metrics
from app.contracts.events import (
    BacktestCompleted,
    BacktestCompletedPayload,
    BacktestStarted,
    BacktestStartedPayload,
    CandleClosed,
    CandleUpdated,
    Event,
    LeaderboardUpdated,
    LeaderboardUpdatedPayload,
    NewsCollected,
    NewsCollectedPayload,
    SearchStatusChanged,
    SentimentAnalyzed,
    StrategyEvaluated,
    StrategyEvaluatedPayload,
    StrategyGenerated,
    StrategyGeneratedPayload,
    event_channel,
    now_ms,
    parse_event,
)
from app.contracts.market import Candle, DatasetRef
from app.contracts.news import SentimentResult
from app.contracts.search import LeaderboardEntry, SearchRun, StopConditions

HASH = "a" * 64
CANDLE = Candle(
    exchange="binance",
    symbol="BTCUSDT",
    timeframe="1m",
    open_time=1_765_000_000_000,
    open=100.0,
    high=110.0,
    low=95.0,
    close=105.5,
    volume=12.25,
    is_closed=False,
)
METRICS = Metrics(total_return=0.12, max_drawdown=-0.05, win_rate=0.6, num_trades=10, sharpe=1.4)
DATASET = DatasetRef(
    exchange="binance",
    symbol="BTCUSDT",
    timeframe="1h",
    start_time=1_700_000_000_000,
    end_time=1_760_000_000_000,
)

ALL_EVENTS: list[Event] = [
    CandleUpdated(payload=CANDLE),
    CandleClosed(payload=CANDLE.model_copy(update={"is_closed": True})),
    StrategyGenerated(payload=StrategyGeneratedPayload(search_run_id="run-1", spec_hash=HASH)),
    BacktestStarted(payload=BacktestStartedPayload(job_id="job-1", spec_hash=HASH)),
    BacktestCompleted(
        payload=BacktestCompletedPayload(
            job_id="job-1",
            experiment_id="exp-1",
            status="completed",
            num_trades=10,
            metrics=METRICS,
        )
    ),
    BacktestCompleted(
        payload=BacktestCompletedPayload(
            job_id="job-2",
            experiment_id="exp-2",
            status="failed",
            num_trades=0,
            error="not enough candles",
        )
    ),
    StrategyEvaluated(payload=StrategyEvaluatedPayload(experiment_id="exp-1", metrics=METRICS)),
    LeaderboardUpdated(
        payload=LeaderboardUpdatedPayload(
            exchange="binance",
            symbol="BTCUSDT",
            timeframe="1h",
            entries=[
                LeaderboardEntry(
                    rank=1, experiment_id="exp-1", label="ema_cross", metrics=METRICS, score=0.8
                )
            ],
        )
    ),
    SearchStatusChanged(
        payload=SearchRun(
            id="run-1",
            generator="random",
            dataset=DATASET,
            strategy_ids=["ema_cross"],
            stop_conditions=StopConditions(max_candidates=50),
            status="running",
            candidates_tested=3,
            in_flight=["ema_cross(9, 21)"],
        )
    ),
    NewsCollected(payload=NewsCollectedPayload(news_id=HASH)),
    SentimentAnalyzed(
        payload=SentimentResult(
            news_id=HASH,
            label="positive",
            score=0.91,
            model_version="finbert-1",
            analyzed_at=1_765_000_000_000,
        )
    ),
]


def test_every_event_type_is_covered() -> None:
    assert {event.type for event in ALL_EVENTS} == {
        "CandleUpdated",
        "CandleClosed",
        "StrategyGenerated",
        "BacktestStarted",
        "BacktestCompleted",
        "StrategyEvaluated",
        "LeaderboardUpdated",
        "SearchStatusChanged",
        "NewsCollected",
        "SentimentAnalyzed",
    }


@pytest.mark.parametrize("event", ALL_EVENTS, ids=lambda event: event.type)
def test_event_round_trips_through_json(event: Event) -> None:
    decoded = parse_event(event.model_dump_json())
    assert type(decoded) is type(event)
    assert decoded == event
    assert decoded.model_dump_json() == event.model_dump_json()


@pytest.mark.parametrize("event", ALL_EVENTS, ids=lambda event: event.type)
def test_event_type_and_channel(event: Event) -> None:
    assert type(event).event_type() == event.type
    assert event.channel() == f"events:{event.type}"


def test_envelope_shape() -> None:
    before = now_ms()
    event = NewsCollected(payload=NewsCollectedPayload(news_id=HASH))
    assert before <= event.occurred_at <= now_ms()
    assert event.model_dump() == {
        "type": "NewsCollected",
        "occurred_at": event.occurred_at,
        "payload": {"news_id": HASH},
    }


def test_event_channel() -> None:
    assert event_channel("CandleClosed") == "events:CandleClosed"
    assert event_channel(CandleClosed.event_type()) == "events:CandleClosed"


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        '{"type": "Unknown", "occurred_at": 1, "payload": {}}',
        '{"type": "NewsCollected", "occurred_at": 1, "payload": {"news_id": "short"}}',
        '{"type": "NewsCollected", "occurred_at": 1, "payload": {}}',
    ],
)
def test_parse_event_rejects_invalid_messages(raw: str) -> None:
    with pytest.raises(ValidationError):
        parse_event(raw)


def test_type_cannot_be_changed() -> None:
    with pytest.raises(ValidationError):
        NewsCollected.model_validate(
            {"type": "CandleClosed", "occurred_at": 1, "payload": {"news_id": HASH}}
        )


@pytest.mark.parametrize(
    "fields",
    [
        {"status": "failed", "num_trades": 0},
        {"status": "failed", "num_trades": 0, "error": "boom", "metrics": METRICS},
        {"status": "completed", "num_trades": 1, "error": "boom"},
    ],
)
def test_backtest_completed_rejects_inconsistent_outcome(fields: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        BacktestCompletedPayload.model_validate(
            {"job_id": "job-1", "experiment_id": "exp-1", **fields}
        )
