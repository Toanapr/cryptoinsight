"""RQ worker entry point, run as ``python -m app.worker``.

Each process registers one worker in RQ's worker registry under a unique random name,
so several replicas can run side by side and be counted by the health endpoint.
"""

import logging

from redis import Redis
from rq import Queue, Worker

from app.config import settings
from app.search.job_queue import QUEUE_NAME


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    connection = Redis.from_url(settings.redis_url)
    worker = Worker([Queue(QUEUE_NAME, connection=connection)], connection=connection)
    worker.work()


if __name__ == "__main__":
    main()
