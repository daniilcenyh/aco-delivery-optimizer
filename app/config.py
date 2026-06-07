"""Application and ACO algorithm configuration."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API
    app_name: str = "ACO Route Optimization API"
    debug: bool = False
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    # Redis
    redis_url: str = "redis://redis:6379/0"
    cache_ttl_seconds: int = 3600
    use_redis: bool = True

    # Celery
    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"
    async_order_threshold: int = 50
    sync_timeout_seconds: float = 30.0

    # ACO parameters (Chapter 2)
    n_ants: int = 20
    alpha: float = 1.0
    beta: float = 2.0
    gamma: float = 2.0
    rho: float = 0.5
    max_iterations: int = 200
    stagnation_limit: int = 30
    tau_0: float = 0.01
    Q: float = 1.0

    # Travel matrix defaults
    default_speed_kmh: float = 10.0
    osrm_base_url: str = "http://router.project-osrm.org"
    use_osrm: bool = False


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
