"""Contract tests: JSON round trips, spec hashing and validation invariants."""

import json
from typing import Any

import pandas as pd
import pytest
from pydantic import BaseModel, ValidationError

from app.contracts.backtest import BacktestJob, ExperimentResult, Metrics, Trade
from app.contracts.market import Candle, DatasetRef
from app.contracts.news import NewsItem, SentimentResult
from app.contracts.overlay import Overlay, OverlayPoint, OverlaySpec
from app.contracts.search import LeaderboardEntry, SearchRun, StopConditions
from app.contracts.strategy import (
    CombinerSpec,
    ParamSpec,
    Signal,
    StrategyContext,
    StrategyMeta,
    StrategySpec,
    spec_hash,
)

SHA = "a" * 64

DATASET = DatasetRef(
    exchange="binance",
    symbol="BTCUSDT",
    timeframe="1h",
    start_time=1788220800000,
    end_time=1796083200000,
)


def leaf(**params: int | float) -> StrategySpec:
    return StrategySpec(strategy_id="ma_crossover", strategy_version="1", params=params)


LEAF = leaf(fast_period=20, slow_period=50)
COMPOSITE = StrategySpec(
    combiner=CombinerSpec(type="weighted", weights=[0.4, 0.6], threshold=0.3),
    children=[
        LEAF,
        StrategySpec(
            combiner=CombinerSpec(type="majority"),
            children=[
                StrategySpec(strategy_id="rsi", strategy_version="1", params={"period": 14}),
                StrategySpec(
                    strategy_id="bollinger", strategy_version="1", params={"std_dev": 2.5}
                ),
            ],
        ),
    ],
)
METRICS = Metrics(
    total_return=0.12,
    max_drawdown=-0.08,
    win_rate=0.55,
    num_trades=40,
    profit_factor=1.4,
    sharpe=1.1,
)


SAMPLES: list[BaseModel] = [
    Candle(
        exchange="binance",
        symbol="BTCUSDT",
        timeframe="1m",
        open_time=1796083200000,
        open=97000.5,
        high=97100.0,
        low=96950.25,
        close=97050.0,
        volume=12.345,
        is_closed=True,
    ),
    DATASET,
    ParamSpec(name="std_dev", type="float", min=1.5, max=3.0, default=2.0),
    StrategyMeta(
        id="ma_crossover",
        version="1",
        name="MA Crossover",
        category="trend",
        params=[
            ParamSpec(name="fast_period", type="int", min=5, max=50, default=20),
            ParamSpec(name="slow_period", type="int", min=20, max=200, default=50),
        ],
        overlays=[OverlaySpec(kind="line", pane="price", label="SMA fast")],
    ),
    LEAF,
    COMPOSITE,
    Overlay(
        kind="line",
        pane="price",
        label="SMA",
        points=[OverlayPoint(time=1, value=None), OverlayPoint(time=2, value=100.5)],
    ),
    Overlay(
        kind="band",
        pane="price",
        label="Bollinger",
        points=[OverlayPoint(time=1, value=100.0, upper=110.0, lower=90.0)],
    ),
    Overlay(
        kind="zone",
        pane="price",
        label="Support",
        points=[OverlayPoint(time=1, upper=95.0, lower=94.0)],
    ),
    Overlay(
        kind="marker",
        pane="price",
        label="Signals",
        points=[
            OverlayPoint(time=1, value=100.0, text="BUY"),
            OverlayPoint(time=5, value=104.0, text="SELL"),
        ],
    ),
    Trade(
        entry_time=1,
        entry_price=100.0,
        exit_time=2,
        exit_price=105.0,
        side="long",
        pnl_pct=0.05,
    ),
    METRICS,
    Metrics(total_return=0.0, max_drawdown=0.0, win_rate=0.0, num_trades=0),
    BacktestJob(job_id="job-1", spec=COMPOSITE, spec_hash=spec_hash(COMPOSITE), dataset=DATASET),
    ExperimentResult(
        experiment_id="exp-1",
        spec=LEAF,
        spec_hash=spec_hash(LEAF),
        dataset=DATASET,
        status="completed",
        metrics=METRICS,
        score=61.5,
        code_version="9bd0bae",
        duration_ms=812,
        created_at=1796083200000,
    ),
    ExperimentResult(
        experiment_id="exp-2",
        spec=LEAF,
        spec_hash=spec_hash(LEAF),
        dataset=DATASET,
        status="failed",
        error="no candles",
        code_version="9bd0bae",
        duration_ms=3,
        created_at=1796083200000,
    ),
    SearchRun(
        id="run-1",
        generator="random",
        dataset=DATASET,
        strategy_ids=["ma_crossover", "rsi"],
        stop_conditions=StopConditions(max_candidates=100, time_limit_seconds=600),
        status="running",
        candidates_tested=10,
        failed_jobs=1,
        in_flight=["MA(20,50) + RSI(14)"],
        best_score=61.5,
        best_experiment_id="exp-1",
        elapsed_ms=4500,
    ),
    LeaderboardEntry(rank=1, experiment_id="exp-1", label="MA(20,50)", metrics=METRICS, score=61.5),
    NewsItem(
        id=SHA,
        title="Bitcoin rallies",
        content="Summary",
        source="CoinDesk",
        url="https://example.com/news/1",
        published_at=1796083200000,
        crawled_at=1796083260000,
        related_coins=["BTC"],
    ),
    SentimentResult(
        news_id=SHA,
        label="positive",
        score=0.93,
        model_version="finbert-1",
        analyzed_at=1796083270000,
    ),
]


@pytest.mark.parametrize("model", SAMPLES, ids=lambda m: type(m).__name__)
def test_json_round_trip(model: BaseModel) -> None:
    restored = type(model).model_validate_json(model.model_dump_json())
    assert restored == model
    assert restored.model_dump_json() == model.model_dump_json()


def test_signal_serialises_as_plain_string() -> None:
    assert json.dumps([Signal.BUY, Signal.SELL, Signal.HOLD]) == '["BUY", "SELL", "HOLD"]'


def test_dataset_key() -> None:
    assert DATASET.key() == "binance:BTCUSDT:1h:1788220800000:1796083200000"


# spec_hash


def test_spec_hash_is_lowercase_sha256_hex() -> None:
    digest = spec_hash(LEAF)
    assert len(digest) == 64
    assert digest == digest.lower()
    int(digest, 16)


def test_spec_hash_ignores_key_order() -> None:
    a = StrategySpec.model_validate_json(
        '{"strategy_id":"ma_crossover","strategy_version":"1",'
        '"params":{"fast_period":20,"slow_period":50}}'
    )
    b = StrategySpec.model_validate_json(
        '{"params":{"slow_period":50,"fast_period":20},'
        '"strategy_version":"1","strategy_id":"ma_crossover"}'
    )
    assert spec_hash(a) == spec_hash(b)


def test_spec_hash_ignores_key_order_in_nested_specs() -> None:
    reordered: dict[str, Any] = json.loads(COMPOSITE.model_dump_json())
    reordered = {
        "children": [dict(reversed(list(c.items()))) for c in reordered["children"]],
        "combiner": dict(reversed(list(reordered["combiner"].items()))),
    }
    assert spec_hash(StrategySpec.model_validate(reordered)) == spec_hash(COMPOSITE)


def test_spec_hash_differs_for_different_params() -> None:
    assert spec_hash(leaf(fast_period=20, slow_period=50)) != spec_hash(
        leaf(fast_period=21, slow_period=50)
    )


def test_spec_hash_differs_for_different_version_or_strategy() -> None:
    base = spec_hash(LEAF)
    other_version = StrategySpec(
        strategy_id="ma_crossover", strategy_version="2", params=LEAF.params
    )
    other_id = StrategySpec(strategy_id="rsi", strategy_version="1", params=LEAF.params)
    assert spec_hash(other_version) != base
    assert spec_hash(other_id) != base


def test_spec_hash_differs_for_different_children_order() -> None:
    a = StrategySpec(combiner=CombinerSpec(type="majority"), children=[LEAF, leaf(fast_period=5)])
    b = StrategySpec(combiner=CombinerSpec(type="majority"), children=[leaf(fast_period=5), LEAF])
    assert spec_hash(a) != spec_hash(b)


def test_spec_hash_treats_integral_float_as_int() -> None:
    assert spec_hash(leaf(fast_period=20)) == spec_hash(leaf(fast_period=20.0))
    assert spec_hash(leaf(std_dev=2.5)) != spec_hash(leaf(std_dev=2))


def test_spec_hash_same_for_omitted_and_explicit_defaults() -> None:
    omitted = StrategySpec.model_validate({"strategy_id": "rsi", "strategy_version": "1"})
    explicit = StrategySpec.model_validate(
        {
            "strategy_id": "rsi",
            "strategy_version": "1",
            "params": {},
            "combiner": None,
            "children": None,
        }
    )
    assert spec_hash(omitted) == spec_hash(explicit)


def test_spec_hash_ignores_majority_weights_and_threshold() -> None:
    plain = StrategySpec(combiner=CombinerSpec(type="majority"), children=[LEAF])
    noisy = StrategySpec.model_validate(
        {
            "combiner": {"type": "majority", "weights": [3.0], "threshold": 0.5},
            "children": [LEAF.model_dump()],
        }
    )
    assert noisy.combiner == CombinerSpec(type="majority")
    assert spec_hash(noisy) == spec_hash(plain)


def test_spec_hash_survives_round_trip() -> None:
    restored = StrategySpec.model_validate_json(COMPOSITE.model_dump_json())
    assert spec_hash(restored) == spec_hash(COMPOSITE)


# StrategySpec invariants


@pytest.mark.parametrize(
    "data",
    [
        pytest.param({}, id="empty"),
        pytest.param({"strategy_id": "rsi"}, id="leaf-without-version"),
        pytest.param(
            {"strategy_id": "rsi", "strategy_version": "1", "children": []},
            id="leaf-with-children",
        ),
        pytest.param(
            {"strategy_id": "rsi", "strategy_version": "1", "combiner": {"type": "majority"}},
            id="both-leaf-and-composite",
        ),
        pytest.param({"combiner": {"type": "majority"}, "children": []}, id="no-children"),
        pytest.param({"combiner": {"type": "majority"}}, id="missing-children"),
        pytest.param(
            {
                "combiner": {"type": "majority"},
                "children": [{"strategy_id": "rsi", "strategy_version": "1"}],
                "params": {"period": 14},
            },
            id="composite-with-params",
        ),
        pytest.param(
            {"strategy_id": "rsi", "strategy_version": "1", "params": {"period": True}},
            id="bool-param",
        ),
        pytest.param(
            {"strategy_id": "rsi", "strategy_version": "1", "params": {"period": "14"}},
            id="string-param",
        ),
        pytest.param(
            {"strategy_id": "rsi", "strategy_version": "1", "param": {"period": 14}},
            id="unknown-field",
        ),
        pytest.param({"strategy_id": "RSI", "strategy_version": "1"}, id="bad-strategy-id"),
    ],
)
def test_invalid_spec_nodes_are_rejected(data: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        StrategySpec.model_validate(data)


def test_weighted_weights_must_match_children() -> None:
    with pytest.raises(ValidationError, match="one entry per child"):
        StrategySpec(
            combiner=CombinerSpec(type="weighted", weights=[1.0], threshold=0.5),
            children=[LEAF, leaf(fast_period=5)],
        )


@pytest.mark.parametrize(
    "combiner",
    [
        pytest.param({"type": "weighted", "threshold": 0.5}, id="missing-weights"),
        pytest.param({"type": "weighted", "weights": [1.0]}, id="missing-threshold"),
        pytest.param({"type": "weighted", "weights": [1.0], "threshold": 0}, id="threshold-zero"),
        pytest.param({"type": "weighted", "weights": [1.0], "threshold": 1.5}, id="threshold-high"),
        pytest.param({"type": "weighted", "weights": [-1.0], "threshold": 0.5}, id="negative"),
        pytest.param({"type": "weighted", "weights": [0.0], "threshold": 0.5}, id="all-zero"),
        pytest.param({"type": "average"}, id="unknown-type"),
    ],
)
def test_invalid_combiners_are_rejected(combiner: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        CombinerSpec.model_validate(combiner)


def test_threshold_upper_bound_is_inclusive() -> None:
    assert CombinerSpec(type="weighted", weights=[1.0], threshold=1).threshold == 1


def test_spec_is_immutable() -> None:
    with pytest.raises(ValidationError):
        LEAF.strategy_id = "rsi"  # type: ignore[misc]  # asserting the frozen config


# Other invariants


def test_dataset_range_must_be_increasing() -> None:
    with pytest.raises(ValidationError):
        DatasetRef(exchange="binance", symbol="BTCUSDT", timeframe="1h", start_time=5, end_time=5)


@pytest.mark.parametrize(
    "field,value",
    [("timeframe", "3h"), ("symbol", "btc/usdt"), ("exchange", "Binance"), ("start_time", -1)],
)
def test_dataset_rejects_bad_values(field: str, value: Any) -> None:
    data = DATASET.model_dump() | {field: value}
    with pytest.raises(ValidationError):
        DatasetRef.model_validate(data)


@pytest.mark.parametrize(
    "data",
    [
        pytest.param({"type": "int", "min": 1, "max": 10, "default": 2.5}, id="int-with-float"),
        pytest.param({"type": "float", "min": 1.0, "max": 3.0, "default": 4.0}, id="out-of-range"),
        pytest.param({"type": "float", "min": 3.0, "max": 1.0, "default": 2.0}, id="min-above-max"),
    ],
)
def test_invalid_param_specs_are_rejected(data: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        ParamSpec.model_validate({"name": "period"} | data)


def test_meta_rejects_duplicate_param_names() -> None:
    param = ParamSpec(name="period", type="int", min=1, max=10, default=5)
    with pytest.raises(ValidationError, match="unique"):
        StrategyMeta(
            id="rsi",
            version="1",
            name="RSI",
            category="momentum",
            params=[param, param],
            overlays=[],
        )


def test_meta_rejects_unknown_category() -> None:
    with pytest.raises(ValidationError):
        StrategyMeta.model_validate(
            {
                "id": "x",
                "version": "1",
                "name": "X",
                "category": "other",
                "params": [],
                "overlays": [],
            }
        )


@pytest.mark.parametrize(
    "kind,point",
    [
        pytest.param("line", {"time": 1, "value": 1.0, "upper": 2.0}, id="line-with-upper"),
        pytest.param("band", {"time": 1, "value": 1.0, "text": "BUY"}, id="band-with-text"),
        pytest.param("zone", {"time": 1, "upper": 2.0, "value": 1.0}, id="zone-with-value"),
        pytest.param("marker", {"time": 1, "value": 1.0, "text": "HOLD"}, id="marker-bad-text"),
        pytest.param("marker", {"time": 1, "text": "BUY"}, id="marker-without-price"),
        pytest.param(
            "marker", {"time": 1, "value": 1.0, "lower": 0.5, "text": "BUY"}, id="marker-lower"
        ),
    ],
)
def test_overlay_rejects_fields_unused_by_kind(kind: str, point: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        Overlay.model_validate({"kind": kind, "pane": "price", "label": "x", "points": [point]})


def test_overlay_points_must_be_sorted() -> None:
    with pytest.raises(ValidationError, match="sorted"):
        Overlay(
            kind="line",
            pane="separate",
            label="RSI",
            points=[OverlayPoint(time=2, value=1.0), OverlayPoint(time=2, value=2.0)],
        )
    same_time_markers = Overlay(
        kind="marker",
        pane="price",
        label="Signals",
        points=[
            OverlayPoint(time=2, value=1.0, text="BUY"),
            OverlayPoint(time=2, value=1.0, text="SELL"),
        ],
    )
    assert len(same_time_markers.points) == 2


def test_overlay_rejects_non_finite_values() -> None:
    with pytest.raises(ValidationError):
        OverlayPoint(time=1, value=float("nan"))


def test_trade_exit_not_before_entry() -> None:
    with pytest.raises(ValidationError):
        Trade(entry_time=2, entry_price=1.0, exit_time=1, exit_price=1.0, side="long", pnl_pct=0.0)


@pytest.mark.parametrize(
    "change",
    [{"max_drawdown": 0.1}, {"win_rate": 1.5}, {"num_trades": -1}, {"total_return": float("inf")}],
)
def test_metrics_rejects_bad_values(change: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        Metrics.model_validate(METRICS.model_dump() | change)


def test_job_rejects_mismatched_spec_hash() -> None:
    with pytest.raises(ValidationError, match="spec_hash"):
        BacktestJob(job_id="j", spec=LEAF, spec_hash=SHA, dataset=DATASET)


@pytest.mark.parametrize(
    "change",
    [
        pytest.param({"status": "failed"}, id="failed-without-error"),
        pytest.param({"status": "failed", "error": "boom"}, id="failed-with-metrics"),
        pytest.param({"error": "boom"}, id="completed-with-error"),
        pytest.param({"status": "running"}, id="unknown-status"),
        pytest.param({"spec_hash": SHA}, id="mismatched-hash"),
    ],
)
def test_experiment_status_invariants(change: dict[str, Any]) -> None:
    completed = next(
        s for s in SAMPLES if isinstance(s, ExperimentResult) and s.status == "completed"
    )
    with pytest.raises(ValidationError):
        ExperimentResult.model_validate(completed.model_dump() | change)


def test_stop_conditions_need_at_least_one() -> None:
    with pytest.raises(ValidationError, match="at least one"):
        StopConditions()


def test_search_run_rejects_unknown_status_and_bad_counts() -> None:
    run = next(s for s in SAMPLES if isinstance(s, SearchRun))
    with pytest.raises(ValidationError):
        SearchRun.model_validate(run.model_dump() | {"status": "failed"})
    with pytest.raises(ValidationError):
        SearchRun.model_validate(run.model_dump() | {"failed_jobs": 11})


def test_sentiment_rejects_unknown_label_and_score_range() -> None:
    base = {"news_id": SHA, "model_version": "m", "analyzed_at": 0}
    with pytest.raises(ValidationError):
        SentimentResult.model_validate(base | {"label": "bullish", "score": 0.5})
    with pytest.raises(ValidationError):
        SentimentResult.model_validate(base | {"label": "positive", "score": 1.5})


# StrategyContext


def candle_frame(times: list[int]) -> pd.DataFrame:
    frame = pd.DataFrame(
        {"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 10.0},
        index=pd.Index(times, name="open_time"),
    )
    return frame


def test_context_accepts_candle_table() -> None:
    context = StrategyContext(candles=candle_frame([1, 2, 3]), timeframe="1h", params={"period": 3})
    assert list(context.candles.index) == [1, 2, 3]


@pytest.mark.parametrize(
    "frame",
    [
        pytest.param(candle_frame([1, 2]).rename_axis("time"), id="wrong-index-name"),
        pytest.param(candle_frame([1, 2]).drop(columns="close"), id="missing-column"),
        pytest.param(candle_frame([2, 1]), id="unsorted"),
        pytest.param(candle_frame([1, 1]), id="duplicate"),
    ],
)
def test_context_rejects_bad_candle_table(frame: pd.DataFrame) -> None:
    with pytest.raises(ValidationError):
        StrategyContext(candles=frame, timeframe="1h", params={})
