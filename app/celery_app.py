"""Celery application and async optimization tasks."""

from __future__ import annotations

import json
import logging

from celery import Celery

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

celery_app = Celery(
    "aco_optimizer",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    result_expires=3600,
)


@celery_app.task(name="optimize_route", bind=True)
def optimize_route_task(self, request_data: dict) -> dict:
    """Celery task wrapper for route optimization."""
    from app.models import OptimizeRequest
    from app.services.optimization import run_optimization

    request = OptimizeRequest.model_validate(request_data)
    result = run_optimization(request, settings)
    return result.model_dump()


def is_celery_available() -> bool:
    """Check if Celery broker is reachable."""
    try:
        celery_app.control.inspect().ping()
        return True
    except Exception:  # noqa: BLE001
        return False
