"""Core foundation service implementing CoreServiceProtocol (M1)."""

from __future__ import annotations

from collections.abc import AsyncIterator

from app.core.config import AppSettings
from app.core.health import build_liveness_response, build_readiness_response
from app.core.interfaces import (
    CoreServiceProtocol,
    DatabaseSessionProviderProtocol,
    DetailedHealthResponse,
    FoundationMetaResponse,
    HealthResponse,
)


class CoreService(CoreServiceProtocol):
    """Concrete M1 foundation service."""

    def __init__(
        self,
        settings: AppSettings,
        db_manager: DatabaseSessionProviderProtocol,
    ) -> None:
        self._settings = settings
        self._db_manager = db_manager

    async def get_liveness(self) -> HealthResponse:
        return await build_liveness_response(self._settings)

    async def get_readiness(self) -> DetailedHealthResponse:
        return await build_readiness_response(self._settings, self._db_manager)

    def get_meta(self) -> FoundationMetaResponse:
        return FoundationMetaResponse(
            name=self._settings.app_name,
            version=self._settings.app_version,
            api_prefix=self._settings.api_v1_prefix,
            environment=self._settings.environment,
        )

    async def iter_dependency_names(self) -> AsyncIterator[str]:
        for name in ("database", "redis", "minio"):
            yield name
