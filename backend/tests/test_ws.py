from collections.abc import Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.api.ws import _registry, broadcast, is_valid_channel, router

CANDLES = "candles:binance:BTCUSDT:1m"
NEWS = "news:BTC"


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as test_client:
        yield test_client


def _broadcast(client: TestClient, channel: str, message_type: str, data: Any = None) -> int:
    """Run ``broadcast`` on the event loop that serves the test client's websockets."""
    assert client.portal is not None
    return client.portal.call(broadcast, channel, message_type, data)


def test_subscribe_and_unsubscribe_are_confirmed(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"action": "subscribe", "channel": CANDLES})
        assert ws.receive_json() == {"channel": CANDLES, "type": "subscribed", "data": None}

        ws.send_json({"action": "unsubscribe", "channel": CANDLES})
        assert ws.receive_json() == {"channel": CANDLES, "type": "unsubscribed", "data": None}

        assert _broadcast(client, CANDLES, "candle", {"close": 1.0}) == 0


def test_broadcast_reaches_only_subscribers_of_the_channel(client: TestClient) -> None:
    with client.websocket_connect("/ws") as candles_ws, client.websocket_connect("/ws") as news_ws:
        candles_ws.send_json({"action": "subscribe", "channel": CANDLES})
        candles_ws.receive_json()
        news_ws.send_json({"action": "subscribe", "channel": NEWS})
        news_ws.receive_json()

        assert _broadcast(client, CANDLES, "candle", {"close": 42.5}) == 1
        assert candles_ws.receive_json() == {
            "channel": CANDLES,
            "type": "candle",
            "data": {"close": 42.5},
        }

        # If the news client had received the candle, it would read it here first.
        assert _broadcast(client, NEWS, "news", [1, 2]) == 1
        assert news_ws.receive_json() == {"channel": NEWS, "type": "news", "data": [1, 2]}


def test_broadcast_serialises_pydantic_models(client: TestClient) -> None:
    class Point(BaseModel):
        time: int
        value: float

    with client.websocket_connect("/ws") as ws:
        ws.send_json({"action": "subscribe", "channel": "search:run-1"})
        ws.receive_json()

        _broadcast(client, "search:run-1", "point", [Point(time=1, value=2.0)])
        assert ws.receive_json()["data"] == [{"time": 1, "value": 2.0}]


def test_disconnect_removes_subscriptions(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"action": "subscribe", "channel": CANDLES})
        ws.receive_json()
        ws.send_json({"action": "subscribe", "channel": NEWS})
        ws.receive_json()

    # Closing the socket must drop every subscription it held.
    assert _registry.subscribers(CANDLES) == []
    assert _registry.subscribers(NEWS) == []


@pytest.mark.parametrize(
    ("raw", "expected_channel"),
    [
        ("not json", None),
        ("[1, 2]", None),
        ('{"action": "subscribe"}', None),
        ('{"action": "publish", "channel": "news:BTC"}', "news:BTC"),
        ('{"action": "subscribe", "channel": 7}', None),
    ],
)
def test_malformed_messages_get_an_error_and_keep_the_connection(
    client: TestClient, raw: str, expected_channel: str | None
) -> None:
    with client.websocket_connect("/ws") as ws:
        ws.send_text(raw)
        reply = ws.receive_json()
        assert reply["type"] == "error"
        assert reply["channel"] == expected_channel
        assert isinstance(reply["data"]["message"], str)

        ws.send_json({"action": "subscribe", "channel": NEWS})
        assert ws.receive_json()["type"] == "subscribed"


def test_binary_frames_get_an_error(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        ws.send_bytes(b"\x00\x01")
        assert ws.receive_json() == {
            "channel": None,
            "type": "error",
            "data": {"message": "messages must be JSON text frames"},
        }


def test_unknown_channel_is_rejected_and_not_subscribed(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"action": "subscribe", "channel": "prices:BTC"})
        reply = ws.receive_json()
        assert reply["type"] == "error"
        assert reply["channel"] == "prices:BTC"
        assert _registry.subscribers("prices:BTC") == []


@pytest.mark.parametrize(
    ("channel", "valid"),
    [
        ("candles:binance:BTCUSDT:1m", True),
        ("leaderboard:binance:BTCUSDT:4h", True),
        ("search:3f2a", True),
        ("news:BTC", True),
        ("candles:binance:BTCUSDT", False),
        ("news:", False),
        ("news:BTC:extra", False),
        ("search:a b", False),
        ("search:" + "x" * 300, False),
        ("", False),
    ],
)
def test_channel_names(channel: str, valid: bool) -> None:
    assert is_valid_channel(channel) is valid
