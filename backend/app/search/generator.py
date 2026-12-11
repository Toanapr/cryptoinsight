"""Interface for components that propose strategy candidates during a search run."""

from collections.abc import Sequence
from typing import Protocol

from app.contracts.backtest import ExperimentResult
from app.contracts.strategy import StrategySpec


class StrategyGenerator(Protocol):
    def propose(self, n: int) -> list[StrategySpec]:
        """Return up to ``n`` new candidate specs to backtest."""
        ...

    def feedback(self, results: Sequence[ExperimentResult]) -> None:
        """Receive finished experiments so later proposals can use their outcome."""
        ...
