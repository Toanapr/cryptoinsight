"""WebSocket gateway: one ``/ws`` connection per client, multiplexed by channel.

Client to server: ``{"action": "subscribe" | "unsubscribe", "channel": "<name>"}``.
Server to client, always: ``{"channel": <name or null>, "type": "<kind>", "data": <any>}``.
Confirmations use ``type`` ``subscribed`` / ``unsubscribed`` with ``data`` null; errors use
``type`` ``error`` with ``data`` ``{"message": "..."}``.

Other modules push data with :func:`broadcast`, which reaches only the clients subscribed
to that channel in this process.
"""

import asyncio
import json
import re
from typing import Any, Literal

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ValidationError

router = APIRouter()

MAX_CHANNEL_LENGTH = 200
_SEGMENT = r"[^:\s]+"
_CHANNEL_PATTERN = re.compile(
    rf"(?:candles|leaderboard):{_SEGMENT}:{_SEGMENT}:{_SEGMENT}"
    rf"|search:{_SEGMENT}"
    rf"|news:{_SEGMENT}"
)


def is_valid_channel(channel: str) -> bool:
    """True for ``candles:{exchange}:{symbol}:{timeframe}``, ``search:{run_id}``,
    ``leaderboard:{exchange}:{symbol}:{timeframe}`` and ``news:{coin}``."""
    return len(channel) <= MAX_CHANNEL_LENGTH and _CHANNEL_PATTERN.fullmatch(channel) is not None


class ClientMessage(BaseModel):
    action: Literal["subscribe", "unsubscribe"]
    channel: str


class ServerMessage(BaseModel):
    channel: str | None
    type: str
    data: Any = None


class _Client:
    """One open connection and the channels it is subscribed to (hashable by identity)."""

    def __init__(self, websocket: WebSocket) -> None:
        self.websocket = websocket
        self.channels: set[str] = set()

    async def send(self, message: ServerMessage) -> None:
        await self.websocket.send_text(message.model_dump_json())


class _SubscriptionRegistry:
    """In-process map from channel name to subscribed clients."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[_Client]] = {}

    def add(self, client: _Client, channel: str) -> None:
        self._subscribers.setdefault(channel, set()).add(client)
        client.channels.add(channel)

    def remove(self, client: _Client, channel: str) -> None:
        subscribers = self._subscribers.get(channel)
        if subscribers is not None:
            subscribers.discard(client)
            if not subscribers:
                del self._subscribers[channel]
        client.channels.discard(channel)

    def remove_client(self, client: _Client) -> None:
        for channel in list(client.channels):
            self.remove(client, channel)

    def subscribers(self, channel: str) -> list[_Client]:
        return list(self._subscribers.get(channel, ()))


_registry = _SubscriptionRegistry()


async def broadcast(channel: str, message_type: str, data: Any = None) -> int:
    """Send ``{"channel", "type": message_type, "data"}`` to every subscriber of ``channel``.

    ``data`` may be any JSON-serialisable value or Pydantic model. Must be awaited on the
    ``api`` event loop. Clients whose send fails are unsubscribed. Returns how many clients
    received the message.
    """
    clients = _registry.subscribers(channel)
    if not clients:
        return 0
    text = ServerMessage(channel=channel, type=message_type, data=data).model_dump_json()
    results = await asyncio.gather(
        *(client.websocket.send_text(text) for client in clients), return_exceptions=True
    )
    delivered = 0
    for client, result in zip(clients, results, strict=True):
        if isinstance(result, BaseException):
            _registry.remove_client(client)
        else:
            delivered += 1
    return delivered


def _error(channel: str | None, message: str) -> ServerMessage:
    return ServerMessage(channel=channel, type="error", data={"message": message})


def _channel_hint(text: str) -> str | None:
    """Best-effort channel from an invalid message, so the error can name it."""
    try:
        raw = json.loads(text)
    except ValueError:
        return None
    if isinstance(raw, dict):
        channel = raw.get("channel")
        if isinstance(channel, str) and len(channel) <= MAX_CHANNEL_LENGTH:
            return channel
    return None


async def _handle_text(client: _Client, text: str) -> None:
    try:
        message = ClientMessage.model_validate_json(text)
    except ValidationError:
        await client.send(
            _error(
                _channel_hint(text),
                'expected {"action": "subscribe" | "unsubscribe", "channel": "<name>"}',
            )
        )
        return

    if not is_valid_channel(message.channel):
        await client.send(_error(message.channel, f"unknown channel: {message.channel}"))
        return

    if message.action == "subscribe":
        _registry.add(client, message.channel)
        await client.send(ServerMessage(channel=message.channel, type="subscribed"))
    else:
        _registry.remove(client, message.channel)
        await client.send(ServerMessage(channel=message.channel, type="unsubscribed"))


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    client = _Client(websocket)
    try:
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break
            text = message.get("text")
            if text is None:
                await client.send(_error(None, "messages must be JSON text frames"))
                continue
            await _handle_text(client, text)
    except WebSocketDisconnect:
        pass
    finally:
        _registry.remove_client(client)
