"""Backtest contracts: trades, metrics, queued jobs and stored experiment results."""

from typing import Annotated, Literal, Self

from pydantic import Field, FiniteFloat, NonNegativeInt, model_validator

from app.contracts.market import ContractModel, DatasetRef, Price, Sha256Hex, TimestampMs
from app.contracts.strategy import StrategySpec, spec_hash

__all__ = [
    "BacktestJob",
    "ExperimentResult",
    "ExperimentStatus",
    "Metrics",
    "Trade",
    "TradeSide",
]

TradeSide = Literal["long", "short"]
ExperimentStatus = Literal["completed", "failed"]


def _check_spec_hash(spec: StrategySpec, value: str) -> None:
    if spec_hash(spec) != value:
        raise ValueError("spec_hash does not match spec")


class Trade(ContractModel):
    entry_time: TimestampMs
    entry_price: Price
    exit_time: TimestampMs
    exit_price: Price
    side: TradeSide
    pnl_pct: FiniteFloat = Field(description="Ratio, 0.05 means +5%")

    @model_validator(mode="after")
    def _check_order(self) -> Self:
        if self.exit_time < self.entry_time:
            raise ValueError("exit_time must not be earlier than entry_time")
        return self


class Metrics(ContractModel):
    """Ratios, not percentages. Optional metrics are null when undefined."""

    total_return: FiniteFloat
    max_drawdown: Annotated[FiniteFloat, Field(le=0)]
    win_rate: Annotated[FiniteFloat, Field(ge=0, le=1)]
    num_trades: NonNegativeInt
    profit_factor: Annotated[FiniteFloat, Field(ge=0)] | None = None
    sharpe: FiniteFloat | None = None


class BacktestJob(ContractModel):
    job_id: Annotated[str, Field(min_length=1)]
    search_run_id: str | None = Field(default=None, description="Null when started from the API")
    spec: StrategySpec
    spec_hash: Sha256Hex
    dataset: DatasetRef

    @model_validator(mode="after")
    def _check_hash(self) -> Self:
        _check_spec_hash(self.spec, self.spec_hash)
        return self


class ExperimentResult(ContractModel):
    """Outcome of one backtest. ``failed`` carries an ``error`` and no metrics or score."""

    experiment_id: Annotated[str, Field(min_length=1)]
    spec: StrategySpec
    spec_hash: Sha256Hex
    dataset: DatasetRef
    status: ExperimentStatus
    error: str | None = None
    metrics: Metrics | None = None
    score: FiniteFloat | None = None
    code_version: Annotated[str, Field(min_length=1)]
    duration_ms: NonNegativeInt
    created_at: TimestampMs

    @model_validator(mode="after")
    def _check_status(self) -> Self:
        _check_spec_hash(self.spec, self.spec_hash)
        if self.status == "failed":
            if not self.error:
                raise ValueError("a failed experiment needs an error")
            if self.metrics is not None or self.score is not None:
                raise ValueError("a failed experiment has no metrics or score")
        elif self.error is not None:
            raise ValueError("a completed experiment has no error")
        return self
