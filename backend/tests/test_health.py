"""Health endpoint tests against real PostgreSQL and Redis.

Run inside `docker compose exec api pytest`, on the host while the compose services are
up, or in CI where PostgreSQL and Redis run as service containers.
"""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from redis import Redis
from rq import Worker
from sqlalchemy import create_engine

from app.api.health import get_engine, get_redis
from app.config import settings
from app.main import app

# Nothing listens on port 1, so connections are refused immediately.
UNREACHABLE_POSTGRES = "postgresql+psycopg://postgres:lab@127.0.0.1:1/cryptoinsight"
UNREACHABLE_REDIS = "redis://127.0.0.1:1/0"


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def registered_worker() -> Iterator[Worker]:
    """Register a real RQ worker in Redis so the endpoint has one to count."""
    connection = Redis.from_url(settings.redis_url)
    worker = Worker(["backtest"], connection=connection, name=f"test-{uuid4().hex}")
    worker.register_birth()
    try:
        yield worker
    finally:
        worker.register_death()
        connection.close()


def test_health_reports_ok_when_all_dependencies_are_up(
    client: TestClient, registered_worker: Worker
) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["postgres"] is True
    assert body["redis"] is True
    assert body["workers"] >= 1
    assert body["status"] == "ok"


def test_health_counts_each_registered_worker(client: TestClient) -> None:
    before = client.get("/api/health").json()["workers"]
    connection = Redis.from_url(settings.redis_url)
    worker = Worker(["backtest"], connection=connection, name=f"test-{uuid4().hex}")
    worker.register_birth()
    try:
        during = client.get("/api/health").json()["workers"]
    finally:
        worker.register_death()
        connection.close()

    assert during == before + 1


def test_health_reports_degraded_when_postgres_is_unreachable(client: TestClient) -> None:
    app.dependency_overrides[get_engine] = lambda: create_engine(UNREACHABLE_POSTGRES)

    body = client.get("/api/health").json()

    assert body["postgres"] is False
    assert body["redis"] is True
    assert body["status"] == "degraded"


def test_health_reports_degraded_when_redis_is_unreachable(client: TestClient) -> None:
    app.dependency_overrides[get_redis] = lambda: Redis.from_url(UNREACHABLE_REDIS)

    body = client.get("/api/health").json()

    assert body == {"status": "degraded", "postgres": True, "redis": False, "workers": 0}
