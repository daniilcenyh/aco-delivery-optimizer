"""Health check endpoints."""

from fastapi import APIRouter, Depends

from app import __version__
from app.dependencies import get_cache_service
from app.models import HealthResponse
from app.services.cache import CacheService

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(
    cache: CacheService = Depends(get_cache_service),
) -> HealthResponse:
    """Return API health status."""
    return HealthResponse(
        status="ok",
        version=__version__,
        redis=cache.is_redis_available,
    )
