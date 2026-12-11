"""Search contracts: the state of a search run and leaderboard rows."""

from typing import Annotated, Literal, Self

from pydantic import Field, FiniteFloat, NonNegativeInt, PositiveInt, model_validator

from app.contracts.backtest import Metrics
from app.contracts.market import ContractModel, DatasetRef
from app.contracts.strategy import StrategyId

__all__ = ["LeaderboardEntry", "SearchRun", "SearchStatus", "StopConditions"]

SearchStatus = Literal["idle", "running", "paused", "stopped", "completed"]


class StopConditions(ContractModel):
    """The run stops when any configured condition is met; at least one is required."""

    max_candidates: PositiveInt | None = None
    time_limit_seconds: PositiveInt | None = None
    no_improvement: PositiveInt | None = Field(
        default=None, description="Stop after this many candidates without a better score"
    )

    @model_validator(mode="after")
    def _check_any(self) -> Self:
        conditions = (self.max_candidates, self.time_limit_seconds, self.no_improvement)
        if all(c is None for c in conditions):
            raise ValueError("at least one stop condition is required")
        return self


class SearchRun(ContractModel):
    id: Annotated[str, Field(min_length=1)]
    generator: Annotated[str, Field(min_length=1)]
    dataset: DatasetRef
    strategy_ids: Annotated[list[StrategyId], Field(min_length=1)]
    stop_conditions: StopConditions
    status: SearchStatus
    candidates_tested: NonNegativeInt = 0
    failed_jobs: NonNegativeInt = 0
    in_flight: list[str] = Field(
        default_factory=list, description="Labels of candidates currently running"
    )
    best_score: FiniteFloat | None = None
    best_experiment_id: str | None = None
    elapsed_ms: NonNegativeInt = 0
    stop_reason: str | None = None

    @model_validator(mode="after")
    def _check_counts(self) -> Self:
        if self.failed_jobs > self.candidates_tested:
            raise ValueError("failed_jobs cannot exceed candidates_tested")
        return self


class LeaderboardEntry(ContractModel):
    rank: PositiveInt
    experiment_id: Annotated[str, Field(min_length=1)]
    label: str
    metrics: Metrics
    score: FiniteFloat
