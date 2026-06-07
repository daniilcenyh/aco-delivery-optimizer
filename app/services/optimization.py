"""Optimization business logic."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

from app.config import Settings
from app.models import (
    OptimizeRequest,
    OptimizeSuccessResponse,
    RouteResult,
)
from app.optimizer import (
    AntColonyOptimizer,
    validate_mandatory_feasibility,
)
from app.services.cache import CacheService
from app.services.matrix import build_matrix_from_request

logger = logging.getLogger(__name__)


class MandatoryInfeasibleError(Exception):
    """Raised when mandatory orders cannot fit in time limit."""

    def __init__(self, message: str, estimated_time: float) -> None:
        super().__init__(message)
        self.estimated_time = estimated_time


def run_optimization(
    request: OptimizeRequest,
    settings: Settings,
) -> OptimizeSuccessResponse:
    """Execute ACO optimization synchronously."""
    travel_matrix = build_matrix_from_request(
        depot_lat=request.depot.latitude,
        depot_lon=request.depot.longitude,
        orders=[o.model_dump() for o in request.orders],
        travel_matrix=request.travel_matrix,
        speed_kmh=settings.default_speed_kmh,
    )

    arrays = _prepare_arrays(request, travel_matrix)

    feasible, _, error_msg = validate_mandatory_feasibility(
        arrays["travel_matrix"],
        arrays["service_times"],
        arrays["mandatory"],
        request.time_limit,
    )
    if not feasible:
        raise MandatoryInfeasibleError(
            error_msg or "Mandatory orders infeasible",
            _estimate_mandatory_time(arrays),
        )

    optimizer = AntColonyOptimizer(
        travel_matrix=arrays["travel_matrix"],
        service_times=arrays["service_times"],
        priorities=arrays["priorities"],
        mandatory=arrays["mandatory"],
        time_limit=request.time_limit,
        order_id_map=arrays["order_id_map"],
        settings=settings,
    )
    result = optimizer.optimize()

    return OptimizeSuccessResponse(
        route=RouteResult(
            sequence=result.sequence,
            total_time=result.total_time,
            total_priority=result.total_priority,
            visited_orders=result.visited_orders,
            mandatory_fulfilled=result.mandatory_fulfilled,
            optional_visited=result.optional_visited,
        ),
        fitness=result.fitness,
        iterations=result.iterations,
        execution_time_ms=result.execution_time_ms,
    )


def run_optimization_cached(
    request: OptimizeRequest,
    settings: Settings,
    cache: CacheService,
) -> OptimizeSuccessResponse:
    """Run optimization with result caching."""
    cache_payload = request.model_dump()
    cache_key = CacheService.make_key("optimize", cache_payload)

    cached = cache.get(cache_key)
    if cached is not None:
        logger.info("Cache hit for optimization request")
        return OptimizeSuccessResponse.model_validate(cached)

    result = run_optimization(request, settings)
    cache.set(cache_key, result.model_dump())
    return result


def _prepare_arrays(
    request: OptimizeRequest,
    travel_matrix: np.ndarray,
) -> dict[str, Any]:
    """Build numpy arrays aligned with travel matrix indices."""
    n_nodes = len(request.orders) + 1
    service_times = np.zeros(n_nodes, dtype=np.float64)
    priorities = np.zeros(n_nodes, dtype=np.float64)
    mandatory = np.zeros(n_nodes, dtype=bool)
    order_id_map = [request.depot.id]

    sorted_orders = sorted(request.orders, key=lambda o: o.id)
    for idx, order in enumerate(sorted_orders, start=1):
        service_times[idx] = order.service_time
        priorities[idx] = order.priority
        mandatory[idx] = order.mandatory
        order_id_map.append(order.id)

    return {
        "travel_matrix": travel_matrix,
        "service_times": service_times,
        "priorities": priorities,
        "mandatory": mandatory,
        "order_id_map": order_id_map,
    }


def _estimate_mandatory_time(arrays: dict[str, Any]) -> float:
    mandatory_indices = [
        i for i in range(1, len(arrays["mandatory"])) if arrays["mandatory"][i]
    ]
    if not mandatory_indices:
        return 0.0
    total = 0.0
    current = 0
    matrix = arrays["travel_matrix"]
    service = arrays["service_times"]
    for node in mandatory_indices:
        total += matrix[current, node] + service[node]
        current = node
    total += matrix[current, 0]
    return total
