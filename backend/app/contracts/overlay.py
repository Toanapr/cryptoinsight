"""Chart overlay contracts produced by strategies and drawn by the frontend.

Field usage per ``kind`` (any other field of a point must be null):

- ``line``: ``value``.
- ``band``: ``upper``, ``lower`` and ``value`` for the middle line.
- ``zone``: ``upper``, ``lower``.
- ``marker``: ``value`` is the price and ``text`` is ``BUY`` or ``SELL``; both required.

Null values in series kinds mark gaps, for example an indicator warm-up period.
"""

from typing import Annotated, Literal, Self

from pydantic import Field, FiniteFloat, model_validator

from app.contracts.market import ContractModel, TimestampMs

__all__ = ["Overlay", "OverlayKind", "OverlayPane", "OverlayPoint", "OverlaySpec"]

OverlayKind = Literal["line", "band", "zone", "marker"]
OverlayPane = Literal["price", "separate"]

_POINT_FIELDS = ("value", "upper", "lower", "text")
_USED_FIELDS: dict[str, frozenset[str]] = {
    "line": frozenset({"value"}),
    "band": frozenset({"value", "upper", "lower"}),
    "zone": frozenset({"upper", "lower"}),
    "marker": frozenset({"value", "text"}),
}
_MARKER_TEXTS = frozenset({"BUY", "SELL"})


class OverlayPoint(ContractModel):
    time: TimestampMs
    value: FiniteFloat | None = None
    upper: FiniteFloat | None = None
    lower: FiniteFloat | None = None
    text: str | None = None


class OverlaySpec(ContractModel):
    """What a strategy will draw, declared up front in ``StrategyMeta``."""

    kind: OverlayKind
    pane: OverlayPane
    label: Annotated[str, Field(min_length=1)]


class Overlay(OverlaySpec):
    """A drawn overlay: points are ordered by time (strictly increasing except for markers)."""

    points: list[OverlayPoint]

    @model_validator(mode="after")
    def _check_points(self) -> Self:
        used = _USED_FIELDS[self.kind]
        for point in self.points:
            for field in _POINT_FIELDS:
                if field not in used and getattr(point, field) is not None:
                    raise ValueError(f"{self.kind} overlay points must not set {field}")
            if self.kind == "marker" and (point.value is None or point.text not in _MARKER_TEXTS):
                raise ValueError("marker points need a value and text BUY or SELL")

        times = [point.time for point in self.points]
        if self.kind == "marker":
            ordered = all(a <= b for a, b in zip(times, times[1:], strict=False))
        else:
            ordered = all(a < b for a, b in zip(times, times[1:], strict=False))
        if not ordered:
            raise ValueError("overlay points must be sorted by time")
        return self
