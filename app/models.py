"""Pydantic request/response schemas for the optimization API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class DepotSchema(BaseModel):
    """Depot (start/end point) coordinates."""

    id: int = Field(default=0, ge=0)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class OrderSchema(BaseModel):
    """Delivery order with location, service time and priority."""

    id: int = Field(..., ge=1)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    service_time: float = Field(..., ge=0, description="Service time in seconds")
    priority: int = Field(..., ge=1, le=10)
    mandatory: bool = False

    @field_validator("service_time")
    @classmethod
    def validate_service_time(cls, value: float) -> float:
        if value < 0:
            raise ValueError("service_time must be non-negative")
        return value


class OptimizeRequest(BaseModel):
    """Input payload for route optimization."""

    depot: DepotSchema
    orders: list[OrderSchema] = Field(..., min_length=0, max_length=500)
    time_limit: float = Field(..., gt=0, description="Shift time limit in seconds")
    travel_matrix: list[list[float]] | None = None

    @model_validator(mode="after")
    def validate_travel_matrix(self) -> OptimizeRequest:
        if self.travel_matrix is None:
            return self

        n = len(self.orders) + 1
        if len(self.travel_matrix) != n:
            raise ValueError(
                f"travel_matrix must be {n}x{n}, got {len(self.travel_matrix)} rows"
            )
        for row in self.travel_matrix:
            if len(row) != n:
                raise ValueError(f"Each travel_matrix row must have {n} columns")
            if any(value < 0 for value in row):
                raise ValueError("travel_matrix values must be non-negative")
        return self

    @model_validator(mode="after")
    def validate_unique_order_ids(self) -> OptimizeRequest:
        ids = [order.id for order in self.orders]
        if len(ids) != len(set(ids)):
            raise ValueError("order ids must be unique")
        return self


class RouteResult(BaseModel):
    """Optimized route details."""

    sequence: list[int]
    total_time: float
    total_priority: int
    visited_orders: list[int]
    mandatory_fulfilled: list[int]
    optional_visited: list[int]


class OptimizeSuccessResponse(BaseModel):
    """Successful optimization response."""

    status: Literal["success"] = "success"
    route: RouteResult
    fitness: float
    iterations: int
    execution_time_ms: float


class OptimizeAsyncResponse(BaseModel):
    """Response when optimization is queued asynchronously."""

    status: Literal["pending"] = "pending"
    task_id: str
    message: str = "Optimization task queued"


class OptimizeTaskResponse(BaseModel):
    """Response for async task status polling."""

    status: Literal["pending", "success", "failure"]
    task_id: str
    result: OptimizeSuccessResponse | None = None
    error: str | None = None


class LocationSchema(BaseModel):
    """Geographic point for matrix computation."""

    id: int = Field(..., ge=0)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class ComputeMatrixRequest(BaseModel):
    """Request to build a travel time matrix from coordinates."""

    locations: list[LocationSchema] = Field(..., min_length=2, max_length=200)
    speed_kmh: float = Field(default=10.0, gt=0)
    use_osrm: bool = False


class ComputeMatrixResponse(BaseModel):
    """Travel time matrix response."""

    matrix: list[list[float]]
    method: Literal["euclidean", "osrm"]
    size: int


class HealthResponse(BaseModel):
    """Health check response."""

    status: Literal["ok"] = "ok"
    version: str
    redis: bool
