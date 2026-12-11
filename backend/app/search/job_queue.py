"""Interface for the queue that hands backtest jobs to workers."""

from typing import Literal, Protocol

from app.contracts.backtest import BacktestJob

QUEUE_NAME = "backtest"
"""Name of the RQ queue that backtest workers listen on."""

type JobStatus = Literal["queued", "started", "finished", "failed", "not_found"]


class JobQueue(Protocol):
    def enqueue(self, job: BacktestJob) -> None:
        """Put ``job`` on the backtest queue; it is tracked by ``job.job_id``."""
        ...

    def status(self, job_id: str) -> JobStatus:
        """Current state of a job; ``not_found`` when the queue no longer knows it."""
        ...
