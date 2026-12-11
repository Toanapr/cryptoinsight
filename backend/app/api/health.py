"""Health endpoint reporting PostgreSQL, Redis and RQ worker status."""

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from redis import Redis
from redis.exceptions import RedisError
from rq import Worker
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.db import engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["health"])

_redis = Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2)


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    postgres: bool
    redis: bool
    workers: int


def get_engine() -> Engine:
    return engine


def get_redis() -> Redis:
    return _redis


def _postgres_ok(db_engine: Engine) -> bool:
    try:
        with db_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.warning("PostgreSQL health check failed", exc_info=True)
        return False
    return True


def _redis_ok(client: Redis) -> bool:
    try:
        return bool(client.ping())
    except RedisError:
        logger.warning("Redis health check failed", exc_info=True)
        return False


def _worker_count(client: Redis) -> int:
    try:
        return Worker.count(connection=client)
    except RedisError:
        logger.warning("Counting RQ workers failed", exc_info=True)
        return 0


# Sync handler: FastAPI runs it in a thread pool, so blocking I/O does not stall the loop.
@router.get("/health")
def health(
    db_engine: Annotated[Engine, Depends(get_engine)],
    client: Annotated[Redis, Depends(get_redis)],
) -> HealthResponse:
    postgres = _postgres_ok(db_engine)
    redis_up = _redis_ok(client)
    workers = _worker_count(client) if redis_up else 0
    healthy = postgres and redis_up and workers > 0
    return HealthResponse(
        status="ok" if healthy else "degraded",
        postgres=postgres,
        redis=redis_up,
        workers=workers,
    )
