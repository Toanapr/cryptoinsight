"""Strategy contracts: signals, self-description, run context and the spec tree with its hash."""

from __future__ import annotations

import hashlib
import json
from enum import StrEnum
from typing import Annotated, Any, Literal, Self

import pandas as pd
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    StrictInt,
    StringConstraints,
    model_validator,
)

from app.contracts.market import ContractModel, Timeframe
from app.contracts.overlay import OverlaySpec

__all__ = [
    "CANDLE_COLUMNS",
    "CombinerSpec",
    "CombinerType",
    "ParamName",
    "ParamSpec",
    "ParamType",
    "ParamValue",
    "Params",
    "Signal",
    "StrategyCategory",
    "StrategyContext",
    "StrategyId",
    "StrategyMeta",
    "StrategySpec",
    "StrategyVersion",
    "spec_hash",
]


class Signal(StrEnum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


StrategyCategory = Literal["trend", "momentum", "volatility", "structure", "information"]
StrategyId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]
StrategyVersion = Annotated[str, StringConstraints(pattern=r"^\S+$")]
ParamName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]
# Strict so that booleans and numeric strings are rejected instead of coerced.
ParamValue = StrictInt | Annotated[float, Field(strict=True, allow_inf_nan=False)]
ParamType = Literal["int", "float"]
Params = dict[ParamName, ParamValue]
CombinerType = Literal["majority", "weighted"]

CANDLE_COLUMNS: tuple[str, ...] = ("open", "high", "low", "close", "volume")


class ParamSpec(ContractModel):
    """One tunable parameter: its name, type, inclusive range and default."""

    name: ParamName
    type: ParamType
    min: ParamValue
    max: ParamValue
    default: ParamValue

    @model_validator(mode="after")
    def _check_range(self) -> Self:
        values = (self.min, self.max, self.default)
        if self.type == "int" and not all(isinstance(v, int) for v in values):
            raise ValueError(f"int parameter {self.name} needs int min, max and default")
        if not self.min <= self.default <= self.max:
            raise ValueError(f"parameter {self.name} needs min <= default <= max")
        return self


class StrategyMeta(ContractModel):
    id: StrategyId
    version: StrategyVersion
    name: Annotated[str, Field(min_length=1)]
    category: StrategyCategory
    params: list[ParamSpec]
    overlays: list[OverlaySpec]

    @model_validator(mode="after")
    def _check_unique_params(self) -> Self:
        names = [p.name for p in self.params]
        if len(names) != len(set(names)):
            raise ValueError("parameter names must be unique")
        return self


class StrategyContext(BaseModel):
    """Everything a strategy may read. In-process only, never serialised.

    ``candles`` is a DataFrame indexed by ``open_time`` (UTC ms, strictly increasing) with at
    least the columns in ``CANDLE_COLUMNS``.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True, extra="forbid", frozen=True)

    candles: pd.DataFrame
    timeframe: Timeframe
    params: Params

    @model_validator(mode="after")
    def _check_candles(self) -> Self:
        frame = self.candles
        if frame.index.name != "open_time":
            raise ValueError("candles must be indexed by open_time")
        missing = [c for c in CANDLE_COLUMNS if c not in frame.columns]
        if missing:
            raise ValueError(f"candles are missing columns: {', '.join(missing)}")
        if not (frame.index.is_unique and frame.index.is_monotonic_increasing):
            raise ValueError("candles open_time must be strictly increasing")
        return self


class CombinerSpec(ContractModel):
    """How a composite node merges the signals of its children.

    ``weighted`` needs ``weights`` (aligned with the children) and ``threshold`` in (0, 1].
    ``majority`` uses neither; any given value is dropped so equivalent specs hash the same.
    """

    model_config = ConfigDict(frozen=True)

    type: CombinerType
    weights: list[Annotated[FiniteFloat, Field(ge=0)]] | None = None
    threshold: Annotated[FiniteFloat, Field(gt=0, le=1)] | None = None

    @model_validator(mode="before")
    @classmethod
    def _drop_unused_for_majority(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get("type") == "majority":
            return {k: v for k, v in data.items() if k not in ("weights", "threshold")}
        return data

    @model_validator(mode="after")
    def _check_weighted(self) -> Self:
        if self.type == "weighted":
            if self.weights is None or self.threshold is None:
                raise ValueError("weighted combiner needs weights and threshold")
            if sum(self.weights) <= 0:
                raise ValueError("weighted combiner needs at least one positive weight")
        return self


class StrategySpec(ContractModel):
    """A strategy tree node. Immutable because experiments are identified by its hash.

    A leaf sets ``strategy_id``, ``strategy_version`` and ``params``.
    A composite sets ``combiner`` and a non-empty ``children`` list, and leaves the leaf
    fields unset (``params`` empty).
    """

    model_config = ConfigDict(frozen=True)

    strategy_id: StrategyId | None = None
    strategy_version: StrategyVersion | None = None
    params: Params = Field(default_factory=dict)
    combiner: CombinerSpec | None = None
    children: list[StrategySpec] | None = None

    @property
    def is_leaf(self) -> bool:
        return self.combiner is None

    @model_validator(mode="after")
    def _check_node(self) -> Self:
        if self.combiner is None:
            if self.strategy_id is None or self.strategy_version is None:
                raise ValueError("a leaf needs strategy_id and strategy_version")
            if self.children is not None:
                raise ValueError("a leaf must not have children")
            return self

        if self.strategy_id is not None or self.strategy_version is not None or self.params:
            raise ValueError("a composite must not set strategy_id, strategy_version or params")
        if not self.children:
            raise ValueError("a composite needs at least one child")
        weights = self.combiner.weights
        if weights is not None and len(weights) != len(self.children):
            raise ValueError("weights must have one entry per child")
        return self


def _canonical(value: Any) -> Any:
    """Normalise JSON data so equal numbers serialise identically (``20.0`` becomes ``20``)."""
    if isinstance(value, dict):
        return {k: _canonical(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_canonical(v) for v in value]
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def spec_hash(spec: StrategySpec) -> str:
    """SHA-256 (lowercase hex) of the key-sorted canonical JSON of ``spec``.

    Canonical form:

    - Keys sorted at every level, compact separators, ASCII output.
    - Unset optional fields (null) are omitted, so a field left out and a field given as
      null hash the same, and adding a new optional field later keeps existing hashes.
    - Fields with a non-null default (``params`` = ``{}``) are always present, so omitting
      them or spelling out the default hashes the same.
    - Integral floats are written as integers: a parameter ``20`` and ``20.0`` hash the same.
    - ``majority`` combiners carry no weights or threshold (dropped on validation).
    - Children order is significant; weights are hashed as given (not normalised).

    Strategy parameter defaults from ``StrategyMeta`` are not filled in here: a spec with
    ``params`` ``{}`` and one listing the defaults explicitly hash differently. Producers of
    specs should resolve defaults before hashing.
    """
    data = _canonical(spec.model_dump(mode="json", exclude_none=True))
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()
