"""Interfaces every strategy and combiner implements.

A strategy only reads its ``StrategyContext``; it never touches the database, Redis or an
exchange. Signals are a ``pandas.Series`` of ``Signal`` values with exactly the same index
(``open_time``, same length and order) as ``context.candles``.
"""

from collections.abc import Sequence
from typing import Protocol

import pandas as pd

from app.contracts.overlay import Overlay
from app.contracts.strategy import StrategyContext, StrategyMeta

__all__ = ["Combiner", "Strategy"]


class Strategy(Protocol):
    def meta(self) -> StrategyMeta: ...

    def analyze(self, context: StrategyContext) -> pd.Series:
        """Return one ``Signal`` per candle, indexed like ``context.candles``."""
        ...

    def overlays(self, context: StrategyContext) -> list[Overlay]: ...


class Combiner(Protocol):
    def combine(self, signals: Sequence[pd.Series]) -> pd.Series:
        """Merge equally indexed signal series (one per child, in child order) into one."""
        ...
