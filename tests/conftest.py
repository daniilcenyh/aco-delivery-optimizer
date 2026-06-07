"""Pytest configuration and shared fixtures."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.dependencies import get_app_settings, get_cache_service
from app.main import create_app
from app.services.cache import CacheService


@pytest.fixture
def test_settings() -> Settings:
    """Deterministic settings for tests."""
    return Settings(
        use_redis=False,
        n_ants=5,
        max_iterations=30,
        stagnation_limit=10,
        default_speed_kmh=36.0,
    )


@pytest.fixture
def cache_service(test_settings: Settings) -> CacheService:
    """In-memory cache for tests."""
    service = CacheService(test_settings)
    service.clear()
    return service


@pytest.fixture
def client(test_settings: Settings, cache_service: CacheService) -> TestClient:
    """FastAPI test client with overridden dependencies."""
    app = create_app()

    def override_settings() -> Settings:
        return test_settings

    def override_cache() -> CacheService:
        return cache_service

    app.dependency_overrides[get_settings] = override_settings
    app.dependency_overrides[get_cache_service] = override_cache
    app.dependency_overrides[get_app_settings] = override_settings

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def small_graph_matrix():
    """5-node travel time matrix (depot + 4 orders) in seconds."""
    return [
        [0, 120, 180, 90, 150],
        [120, 0, 60, 100, 80],
        [180, 60, 0, 140, 70],
        [90, 100, 140, 0, 110],
        [150, 80, 70, 110, 0],
    ]


@pytest.fixture
def optimize_payload(small_graph_matrix):
    """Sample optimization request with 4 orders."""
    return {
        "depot": {"id": 0, "latitude": 55.751244, "longitude": 37.618423},
        "orders": [
            {
                "id": 1,
                "latitude": 55.752244,
                "longitude": 37.619423,
                "service_time": 300,
                "priority": 10,
                "mandatory": True,
            },
            {
                "id": 2,
                "latitude": 55.753244,
                "longitude": 37.620423,
                "service_time": 200,
                "priority": 5,
                "mandatory": False,
            },
            {
                "id": 3,
                "latitude": 55.750244,
                "longitude": 37.617423,
                "service_time": 250,
                "priority": 8,
                "mandatory": True,
            },
            {
                "id": 4,
                "latitude": 55.754244,
                "longitude": 37.621423,
                "service_time": 180,
                "priority": 3,
                "mandatory": False,
            },
        ],
        "time_limit": 3600,
        "travel_matrix": small_graph_matrix,
    }
