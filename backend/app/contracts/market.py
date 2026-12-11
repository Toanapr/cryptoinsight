"""Market data contracts and the primitive aliases every contract module shares.

All timestamps are UTC epoch milliseconds. Prices and volumes are ``float``.
"""

from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    StringConstraints,
    model_validator,
)

__all__ = [
    "Candle",
    "ContractModel",
    "DatasetRef",
    "Exchange",
    "Price",
    "Sha256Hex",
    "Symbol",
    "Timeframe",
    "TimestampMs",
]


class ContractModel(BaseModel):
    """Base for every shared contract: unknown fields are rejected so a typo never passes."""

    model_config = ConfigDict(extra="forbid")


TimestampMs = Annotated[int, Field(ge=0, description="UTC epoch milliseconds")]

# Lowercase exchange id, e.g. "binance". Kept open so a second exchange needs no contract change.
Exchange = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]

# Concatenated pair in upper case, e.g. "BTCUSDT".
Symbol = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9]+$")]

Timeframe = Literal["1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d"]

# Lowercase hex SHA-256 digest, used for spec hashes and news ids.
Sha256Hex = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]

Price = Annotated[FiniteFloat, Field(gt=0)]


class Candle(ContractModel):
    exchange: Exchange
    symbol: Symbol
    timeframe: Timeframe
    open_time: TimestampMs
    open: Price
    high: Price
    low: Price
    close: Price
    volume: Annotated[FiniteFloat, Field(ge=0)]
    is_closed: bool


class DatasetRef(ContractModel):
    """A candle range of one market. Immutable because experiments are identified by it."""

    model_config = ConfigDict(frozen=True)

    exchange: Exchange
    symbol: Symbol
    timeframe: Timeframe
    start_time: TimestampMs
    end_time: TimestampMs

    @model_validator(mode="after")
    def _check_range(self) -> Self:
        if self.start_time >= self.end_time:
            raise ValueError("start_time must be earlier than end_time")
        return self

    def key(self) -> str:
        """Canonical identifier shared by every module: ``exchange:symbol:timeframe:start:end``."""
        return f"{self.exchange}:{self.symbol}:{self.timeframe}:{self.start_time}:{self.end_time}"
