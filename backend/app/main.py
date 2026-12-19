"""FastAPI application factory for KIZUNA (M1 — Application Foundation)."""

from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import AppSettings, get_settings
from app.core.db_session import DatabaseSessionManager
from app.core.errors import register_exception_handlers
from app.core.interfaces import (
    CoreServiceProtocol,
    DetailedHealthResponse,
    ErrorEnvelope,
    FoundationMetaResponse,
    HealthResponse,
)
from app.core.logging import configure_logging, reset_request_id, set_request_id
from app.core.security import SecurityHeadersMiddleware, sanitize_request_id
from app.core.service import CoreService
from app.core.telemetry import TelemetryRegistry

logger = logging.getLogger("kizuna.api")


def get_core_service(request: Request) -> CoreServiceProtocol:
    """FastAPI dependency returning the app-scoped CoreService."""
    service: CoreServiceProtocol = request.app.state.core_service
    return service


def create_app(settings: AppSettings | None = None) -> FastAPI:
    """Create and configure a KIZUNA FastAPI application instance."""
    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)

    database_url = (
        app_settings.database_url.get_secret_value() if app_settings.database_url else None
    )
    db_manager = DatabaseSessionManager(
        database_url,
        timeout_seconds=app_settings.readiness_timeout_seconds,
    )
    telemetry = TelemetryRegistry(
        service_name=app_settings.otel_service_name,
        otel_enabled=app_settings.otel_enabled,
    )
    core_service = CoreService(settings=app_settings, db_manager=db_manager)

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI) -> AsyncIterator[None]:
        telemetry.initialize_tracing()
        logger.info(
            "application_starting",
            extra={
                "service": app_settings.app_name,
                "version": app_settings.app_version,
                "environment": app_settings.environment,
                "db_configured": db_manager.is_configured(),
            },
        )
        try:
            yield
        finally:
            logger.info("application_shutting_down")
            await db_manager.close()
            telemetry.shutdown_tracing()

    app = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        description="KIZUNA modular monolith API — M1 Application Foundation.",
        lifespan=lifespan,
        responses={
            400: {"model": ErrorEnvelope},
            404: {"model": ErrorEnvelope},
            422: {"model": ErrorEnvelope},
            500: {"model": ErrorEnvelope},
        },
    )

    app.state.settings = app_settings
    app.state.db_manager = db_manager
    app.state.telemetry = telemetry
    app.state.core_service = core_service

    # Middleware order: outer CORS + security headers + request correlation/metrics
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=app_settings.cors_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(
        SecurityHeadersMiddleware,
        is_production=app_settings.environment == "production",
    )

    @app.middleware("http")
    async def request_context_and_metrics_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = sanitize_request_id(request.headers.get("X-Request-ID"))
        request.state.request_id = request_id
        token = set_request_id(request_id)
        started = time.perf_counter()
        response_status = status.HTTP_500_INTERNAL_SERVER_ERROR
        try:
            response = await call_next(request)
            response_status = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            duration = time.perf_counter() - started
            route_obj = request.scope.get("route")
            route_path = getattr(route_obj, "path", request.url.path)
            telemetry.record_request(
                method=request.method,
                route=route_path,
                status_code=response_status,
                duration_seconds=duration,
            )
            logger.info(
                "http_request",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "route": route_path,
                    "status_code": response_status,
                    "duration_ms": round(duration * 1000.0, 2),
                },
            )
            reset_request_id(token)

    register_exception_handlers(app)

    # Operational endpoints (root level per BP §6 / M0 api-conventions.md)
    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health(service: CoreServiceProtocol = Depends(get_core_service)) -> HealthResponse:
        """Liveness endpoint confirming the API process is running."""
        return await service.get_liveness()

    @app.get("/health/live", response_model=HealthResponse, tags=["Health"])
    async def health_live(
        service: CoreServiceProtocol = Depends(get_core_service),
    ) -> HealthResponse:
        """Explicit liveness probe (always checks process only)."""
        return await service.get_liveness()

    @app.get(
        "/health/ready",
        response_model=DetailedHealthResponse,
        tags=["Health"],
        responses={503: {"model": DetailedHealthResponse}},
    )
    async def health_ready(
        service: CoreServiceProtocol = Depends(get_core_service),
    ) -> Response:
        """Readiness probe reporting real dependency checks honestly."""
        readiness = await service.get_readiness()
        http_status = (
            status.HTTP_503_SERVICE_UNAVAILABLE
            if readiness.status == "unhealthy"
            else status.HTTP_200_OK
        )
        return JSONResponse(status_code=http_status, content=readiness.model_dump())

    @app.get("/metrics", tags=["Health"])
    async def metrics() -> Response:
        """Prometheus exposition format metrics endpoint."""
        payload, content_type = telemetry.render_metrics()
        return Response(content=payload, media_type=content_type)

    # Versioned API router foundation (/api/v1)
    v1_router = APIRouter(prefix=app_settings.api_v1_prefix)

    @v1_router.get("/meta", response_model=FoundationMetaResponse, tags=["Foundation"])
    async def foundation_meta(
        service: CoreServiceProtocol = Depends(get_core_service),
    ) -> FoundationMetaResponse:
        """Minimal M1 foundation metadata confirming /api/v1 routing works."""
        return service.get_meta()

    app.include_router(v1_router)
    return app


app = create_app()
