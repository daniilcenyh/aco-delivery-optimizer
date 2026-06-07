"""FastAPI dependency injection."""

from functools import lru_cache

from app.config import Settings, get_settings
from app.services.cache import CacheService


@lru_cache
def get_cache_service() -> CacheService:
    """Return singleton cache service."""
    return CacheService()


def get_app_settings() -> Settings:
    """Dependency for settings."""
    return get_settings()
