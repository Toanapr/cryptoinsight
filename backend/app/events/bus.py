"""Event bus interfaces.

Events travel over Redis pub/sub, one channel per event type (see
``app.contracts.events.event_channel``). Two shapes exist: a blocking bus for the RQ
worker and other synchronous code, and an asyncio bus for the ``api`` process.
"""

from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from app.contracts.events import Event

type EventHandler[E] = Callable[[E], None]
type AsyncEventHandler[E] = Callable[[E], Awaitable[None]]


class EventBus(Protocol):
    """Blocking event bus, used by the worker."""

    def publish(self, event: Event[Any]) -> None:
        """Publish ``event`` on its type's channel."""
        ...

    def subscribe[E: Event[Any]](self, event_type: type[E], handler: EventHandler[E]) -> None:
        """Call ``handler`` with every event of ``event_type`` published from now on."""
        ...


class AsyncEventBus(Protocol):
    """Asyncio event bus, used by the ``api`` process."""

    async def publish(self, event: Event[Any]) -> None:
        """Publish ``event`` on its type's channel."""
        ...

    async def subscribe[E: Event[Any]](
        self, event_type: type[E], handler: AsyncEventHandler[E]
    ) -> None:
        """Await ``handler`` with every event of ``event_type`` published from now on."""
        ...
