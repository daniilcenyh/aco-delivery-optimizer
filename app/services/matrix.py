"""Travel time matrix computation service."""

from __future__ import annotations

import logging
from typing import Literal

import httpx
import numpy as np

from app.config import Settings, get_settings
from app.models import ComputeMatrixRequest, LocationSchema
from app.utils.geometry import euclidean_distance_m, travel_time_seconds

logger = logging.getLogger(__name__)


def compute_euclidean_matrix(
    locations: list[LocationSchema],
    speed_kmh: float,
) -> np.ndarray:
    """Build travel time matrix from coordinates using euclidean distance."""
    n = len(locations)
    matrix = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            dist = euclidean_distance_m(
                locations[i].latitude,
                locations[i].longitude,
                locations[j].latitude,
                locations[j].longitude,
            )
            matrix[i, j] = travel_time_seconds(dist, speed_kmh)
    return matrix


async def fetch_osrm_matrix(
    locations: list[LocationSchema],
    settings: Settings,
) -> np.ndarray | None:
    """
    Fetch duration matrix from OSRM table service.

    Returns None if OSRM is unavailable.
    """
    coords = ";".join(f"{loc.longitude},{loc.latitude}" for loc in locations)
    url = f"{settings.osrm_base_url}/table/v1/driving/{coords}"
    params = {"annotations": "duration"}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            durations = data.get("durations")
            if not durations:
                return None
            return np.array(durations, dtype=np.float64)
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        logger.warning("OSRM request failed: %s", exc)
        return None


async def compute_travel_matrix(
    request: ComputeMatrixRequest,
    settings: Settings | None = None,
) -> tuple[np.ndarray, Literal["euclidean", "osrm"]]:
    """Compute travel time matrix, optionally via OSRM."""
    settings = settings or get_settings()
    speed = request.speed_kmh or settings.default_speed_kmh

    if request.use_osrm:
        osrm_matrix = await fetch_osrm_matrix(request.locations, settings)
        if osrm_matrix is not None:
            return osrm_matrix, "osrm"

    return compute_euclidean_matrix(request.locations, speed), "euclidean"


def build_matrix_from_request(
    depot_lat: float,
    depot_lon: float,
    orders: list[dict],
    travel_matrix: list[list[float]] | None,
    speed_kmh: float,
) -> np.ndarray:
    """Build or validate travel matrix for optimization request."""
    n = len(orders) + 1

    if travel_matrix is not None:
        matrix = np.array(travel_matrix, dtype=np.float64)
        if matrix.shape != (n, n):
            raise ValueError(f"travel_matrix must be {n}x{n}")
        return matrix

    locations = [
        LocationSchema(id=0, latitude=depot_lat, longitude=depot_lon),
    ]
    sorted_orders = sorted(orders, key=lambda o: o["id"])
    for order in sorted_orders:
        locations.append(
            LocationSchema(
                id=order["id"],
                latitude=order["latitude"],
                longitude=order["longitude"],
            )
        )
    return compute_euclidean_matrix(locations, speed_kmh)
