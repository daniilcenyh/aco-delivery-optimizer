"""Geometric utilities for distance and travel time computation."""

from __future__ import annotations

import math

EARTH_RADIUS_M = 6_371_000


def haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two WGS84 coordinates in meters."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_M * c


def euclidean_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Approximate planar distance in meters using local equirectangular projection."""
    lat_mid = math.radians((lat1 + lat2) / 2)
    x = math.radians(lon2 - lon1) * math.cos(lat_mid) * EARTH_RADIUS_M
    y = math.radians(lat2 - lat1) * EARTH_RADIUS_M
    return math.hypot(x, y)


def travel_time_seconds(distance_m: float, speed_kmh: float) -> float:
    """Convert distance to travel time in seconds at given average speed."""
    if speed_kmh <= 0:
        raise ValueError("speed_kmh must be positive")
    speed_mps = speed_kmh * 1000 / 3600
    return distance_m / speed_mps
