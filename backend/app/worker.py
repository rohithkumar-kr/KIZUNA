"""Minimal Celery 5 worker bootstrap (M1 foundation only).

NOTE: Document ingestion, chunking, embedding, indexing, graph extraction,
and evaluation tasks belong to M3–M16 and are NOT registered here.
"""

from __future__ import annotations

import logging

from celery import Celery

from app.core.config import AppSettings, get_settings
from app.core.logging import configure_logging

logger = logging.getLogger("kizuna.worker")


def create_celery_app(settings: AppSettings | None = None) -> Celery:
    """Create a configured Celery application without future-module tasks."""
    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)

    broker_url = app_settings.effective_celery_broker_url() or "memory://"
    backend_url = app_settings.effective_celery_result_backend() or "cache+memory://"

    celery_app = Celery(
        "kizuna",
        broker=broker_url,
        backend=backend_url,
    )
    celery_app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
        task_track_started=True,
        broker_connection_retry_on_startup=True,
    )
    logger.info(
        "celery_app_initialized",
        extra={
            "environment": app_settings.environment,
            "broker_configured": app_settings.effective_celery_broker_url() is not None,
        },
    )
    return celery_app


celery_app = create_celery_app()
