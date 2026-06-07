"""Integration tests for API endpoints."""

from unittest.mock import AsyncMock, patch

import numpy as np
import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoint:
    def test_health_returns_ok(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "version" in data


class TestOptimizeEndpoint:
    def test_optimize_success(self, client: TestClient, optimize_payload: dict) -> None:
        response = client.post("/optimize", json=optimize_payload)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["route"]["sequence"][0] == 0
        assert data["route"]["sequence"][-1] == 0
        assert data["route"]["total_time"] <= optimize_payload["time_limit"]
        assert 1 in data["route"]["mandatory_fulfilled"]
        assert 3 in data["route"]["mandatory_fulfilled"]
        assert data["iterations"] > 0

    def test_optimize_infeasible_mandatory(self, client: TestClient, optimize_payload: dict) -> None:
        payload = {**optimize_payload, "time_limit": 100}
        response = client.post("/optimize", json=payload)
        assert response.status_code == 422
        detail = response.json()["detail"]
        assert detail["error"] == "mandatory_infeasible"

    def test_optimize_invalid_service_time(self, client: TestClient, optimize_payload: dict) -> None:
        payload = optimize_payload.copy()
        payload["orders"] = [
            {**optimize_payload["orders"][0], "service_time": -10},
            *optimize_payload["orders"][1:],
        ]
        response = client.post("/optimize", json=payload)
        assert response.status_code == 422

    def test_optimize_invalid_matrix_size(self, client: TestClient, optimize_payload: dict) -> None:
        payload = {**optimize_payload, "travel_matrix": [[0, 1], [1, 0]]}
        response = client.post("/optimize", json=payload)
        assert response.status_code == 422

    def test_optimize_cache_hit(
        self, client: TestClient, optimize_payload: dict, cache_service
    ) -> None:
        r1 = client.post("/optimize", json=optimize_payload)
        r2 = client.post("/optimize", json=optimize_payload)
        assert r1.status_code == 200
        assert r2.status_code == 200
        assert r1.json() == r2.json()

    def test_optimize_without_matrix(self, client: TestClient, optimize_payload: dict) -> None:
        payload = {k: v for k, v in optimize_payload.items() if k != "travel_matrix"}
        response = client.post("/optimize", json=payload)
        assert response.status_code == 200
        assert response.json()["status"] == "success"

    def test_optimize_async_for_large_order_count(
        self, client: TestClient, optimize_payload: dict, test_settings
    ) -> None:
        test_settings.async_order_threshold = 2
        orders = []
        for i in range(3):
            orders.append(
                {
                    "id": i + 1,
                    "latitude": 55.75 + i * 0.001,
                    "longitude": 37.61 + i * 0.001,
                    "service_time": 100,
                    "priority": 5,
                    "mandatory": i == 0,
                }
            )
        payload = {
            "depot": optimize_payload["depot"],
            "orders": orders,
            "time_limit": 10000,
        }

        with patch("app.routes.optimize.optimize_route_task") as mock_task:
            mock_result = AsyncMock()
            mock_result.id = "test-task-123"
            mock_task.delay.return_value = mock_result

            response = client.post("/optimize", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "pending"
            assert data["task_id"] == "test-task-123"


class TestComputeMatrixEndpoint:
    def test_compute_matrix_euclidean(self, client: TestClient) -> None:
        payload = {
            "locations": [
                {"id": 0, "latitude": 55.75, "longitude": 37.61},
                {"id": 1, "latitude": 55.76, "longitude": 37.62},
                {"id": 2, "latitude": 55.77, "longitude": 37.63},
            ],
            "speed_kmh": 36.0,
            "use_osrm": False,
        }
        response = client.post("/compute_matrix", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["method"] == "euclidean"
        assert data["size"] == 3
        assert len(data["matrix"]) == 3
        assert data["matrix"][0][0] == 0

    @pytest.mark.asyncio
    async def test_osrm_fallback_to_euclidean(self, client: TestClient) -> None:
        payload = {
            "locations": [
                {"id": 0, "latitude": 55.75, "longitude": 37.61},
                {"id": 1, "latitude": 55.76, "longitude": 37.62},
            ],
            "use_osrm": True,
        }
        with patch(
            "app.services.matrix.fetch_osrm_matrix",
            new=AsyncMock(return_value=None),
        ):
            response = client.post("/compute_matrix", json=payload)
            assert response.status_code == 200
            assert response.json()["method"] == "euclidean"
