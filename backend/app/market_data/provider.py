"""Interface for exchange market data sources (Binance today, OKX later)."""

from collections.abc import AsyncIterator
from typing import Protocol

from app.contracts.market import Candle, DatasetRef, Symbol, Timeframe


class MarketDataProvider(Protocol):
    """One exchange's candle feed, used from async code in the ``api`` process.

    Every returned `Candle` carries the provider's own ``exchange`` id, so callers never
    hard-code exchange names.
    """

    async def fetch_candles(self, dataset: DatasetRef) -> list[Candle]:
        """Closed historical candles covering ``dataset``, ordered by ``open_time`` ascending.

        Raises ``ValueError`` when ``dataset.exchange`` is not this provider's exchange.
        """
        ...

    def stream_candles(self, symbol: Symbol, timeframe: Timeframe) -> AsyncIterator[Candle]:
        """Live candles for one market: forming updates (``is_closed=False``) then the close.

        Implement as an ``async def`` generator; iteration ends only when the consumer stops
        or the provider gives up reconnecting, in which case it raises.
        """
        ...
