"""Honest liveness and dependency readiness probes (M1).

Dependencies that are not configured are reported as ``not_configured`` —
never falsely reported as ``healthy``.
"""

from __future__ import annotations

import asyncio
import time
from typing import Literal

import httpx
from redis.asyncio import Redis

from app.core.config import AppSettings
from app.core.interfaces import (
    DatabaseSessionProviderProtocol,
    DependencyCheck,
    DependencyState,
    DetailedHealthResponse,
    HealthResponse,
)


async def check_redis_connectivity(
    redis_url: str | None,
    *,
    timeout_seconds: float = 2.0,
) -> DependencyCheck:
    """Probe Redis using a real PING command when configured."""
    if not redis_url:
        return DependencyCheck(state="not_configured", detail="KIZUNA_REDIS_URL is not set.")
    started = time.perf_counter()
    client: Redis | None = None
    try:
        client = Redis.from_url(
            redis_url,
            socket_connect_timeout=timeout_seconds,
            socket_timeout=timeout_seconds,
        )
        async with asyncio.timeout(timeout_seconds):
            await client.ping()
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return DependencyCheck(state="healthy", latency_ms=latency_ms)
    except Exception as exc:  # noqa: BLE001
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return DependencyCheck(
            state="unhealthy",
            latency_ms=latency_ms,
            detail=f"{type(exc).__name__}: connectivity check failed.",
        )
    finally:
        if client is not None:
            await client.aclose()


async def check_minio_connectivity(
    minio_endpoint: str | None,
    *,
    timeout_seconds: float = 2.0,
) -> DependencyCheck:
    """Probe MinIO liveness endpoint when configured."""
    if not minio_endpoint:
        return DependencyCheck(state="not_configured", detail="KIZUNA_MINIO_ENDPOINT is not set.")
    probe_url = f"{minio_endpoint.rstrip('/')}/minio/health/live"
    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            resp = await client.get(probe_url)
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        if resp.status_code == 200:
            return DependencyCheck(state="healthy", latency_ms=latency_ms)
        return DependencyCheck(
            state="unhealthy",
            latency_ms=latency_ms,
            detail=f"Unexpected HTTP {resp.status_code} from MinIO health endpoint.",
        )
    except Exception as exc:  # noqa: BLE001
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return DependencyCheck(
            state="unhealthy",
            latency_ms=latency_ms,
            detail=f"{type(exc).__name__}: connectivity check failed.",
        )


def compute_overall_status(
    checks: dict[str, DependencyState],
) -> Literal["ok", "degraded", "unhealthy"]:
    """Aggregate dependency states honestly without masking failures."""
    if not checks:
        return "ok"
    states = set(checks.values())
    if "unhealthy" in states:
        return "unhealthy"
    if states == {"not_configured"}:
        return "degraded"
    if "not_configured" in states:
        return "degraded"
    return "ok"


async def build_liveness_response(settings: AppSettings) -> HealthResponse:
    """Return process liveness without probing external services."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        checks={},
    )


async def build_readiness_response(
    settings: AppSettings,
    db_manager: DatabaseSessionProviderProtocol,
) -> DetailedHealthResponse:
    """Probe all configured backing dependencies concurrently."""
    redis_url = settings.redis_url.get_secret_value() if settings.redis_url else None
    db_check, redis_check, minio_check = await asyncio.gather(
        db_manager.check_connectivity(),
        check_redis_connectivity(redis_url, timeout_seconds=settings.readiness_timeout_seconds),
        check_minio_connectivity(
            settings.minio_endpoint, timeout_seconds=settings.readiness_timeout_seconds
        ),
    )
    details: dict[str, DependencyCheck] = {
        "database": db_check,
        "redis": redis_check,
        "minio": minio_check,
    }
    checks: dict[str, DependencyState] = {name: item.state for name, item in details.items()}
    return DetailedHealthResponse(
        status=compute_overall_status(checks),
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        checks=checks,
        details=details,
    )
