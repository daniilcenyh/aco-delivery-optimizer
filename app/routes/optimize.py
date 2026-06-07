"""Route optimization and matrix computation endpoints."""

from __future__ import annotations

import logging

from celery.result import AsyncResult
from fastapi import APIRouter, Depends, HTTPException, status

from app.celery_app import celery_app, optimize_route_task
from app.config import Settings
from app.dependencies import get_app_settings, get_cache_service
from app.models import (
    ComputeMatrixRequest,
    ComputeMatrixResponse,
    OptimizeAsyncResponse,
    OptimizeRequest,
    OptimizeSuccessResponse,
    OptimizeTaskResponse,
)
from app.services.cache import CacheService
from app.services.matrix import compute_travel_matrix
from app.services.optimization import MandatoryInfeasibleError, run_optimization_cached

logger = logging.getLogger(__name__)
router = APIRouter(tags=["optimization"])


@router.post(
    "/optimize",
    response_model=OptimizeSuccessResponse | OptimizeAsyncResponse,
    responses={
        422: {"description": "Validation error or infeasible mandatory orders"},
    },
)
async def optimize_route(
    request: OptimizeRequest,
    settings: Settings = Depends(get_app_settings),
    cache: CacheService = Depends(get_cache_service),
) -> OptimizeSuccessResponse | OptimizeAsyncResponse:
    """
    Run ACO route optimization.

    For <= 50 orders: synchronous response.
    For > 50 orders: async task with task_id (requires Celery worker).
    """
    use_async = len(request.orders) > settings.async_order_threshold

    if use_async:
        task = optimize_route_task.delay(request.model_dump())
        return OptimizeAsyncResponse(
            task_id=task.id,
            message=(
                f"Optimization queued for {len(request.orders)} orders. "
                f"Poll GET /optimize/{task.id} for result."
            ),
        )

    try:
        return run_optimization_cached(request, settings, cache)
    except MandatoryInfeasibleError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "mandatory_infeasible",
                "message": str(exc),
                "estimated_minimum_time": exc.estimated_time,
            },
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.get(
    "/optimize/{task_id}",
    response_model=OptimizeTaskResponse,
)
async def get_optimize_result(task_id: str) -> OptimizeTaskResponse:
    """Retrieve result of an async optimization task."""
    result = AsyncResult(task_id, app=celery_app)

    if result.state == "PENDING":
        return OptimizeTaskResponse(status="pending", task_id=task_id)
    if result.state == "FAILURE":
        return OptimizeTaskResponse(
            status="failure",
            task_id=task_id,
            error=str(result.result),
        )
    if result.state == "SUCCESS":
        return OptimizeTaskResponse(
            status="success",
            task_id=task_id,
            result=OptimizeSuccessResponse.model_validate(result.result),
        )

    return OptimizeTaskResponse(status="pending", task_id=task_id)


@router.post("/compute_matrix", response_model=ComputeMatrixResponse)
async def compute_matrix(
    request: ComputeMatrixRequest,
    settings: Settings = Depends(get_app_settings),
) -> ComputeMatrixResponse:
    """Compute travel time matrix from geographic coordinates."""
    matrix, method = await compute_travel_matrix(request, settings)
    return ComputeMatrixResponse(
        matrix=matrix.tolist(),
        method=method,
        size=len(request.locations),
    )
