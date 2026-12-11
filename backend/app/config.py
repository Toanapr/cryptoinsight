"""Application settings read from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration.

    Defaults target services published on localhost by docker compose, so tests and
    tools also run from the host. Containers override them through the environment.
    """

    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:lab@localhost:5432/cryptoinsight"
    redis_url: str = "redis://localhost:6379/0"


settings = Settings()
