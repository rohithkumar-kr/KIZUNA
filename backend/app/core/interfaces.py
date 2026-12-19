"""Public contracts for the core foundation module (M1).

Other backend modules must import typed schemas and protocols from this file
rather than from internal implementation modules.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager
from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

Environment = Literal["development", "testing", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
DependencyState = Literal["healthy", "unhealthy", "not_configured"]


class ErrorDetail(BaseModel):
    """Machine-readable error detail matching BP §6 error contract."""

    model_config = ConfigDict(frozen=True)

    code: str = Field(..., min_length=1, description="Stable machine-readable error code.")
    message: str = Field(..., min_length=1, description="Safe human-readable message.")
    request_id: str = Field(..., min_length=1, description="Correlation request identifier.")


class ErrorEnvelope(BaseModel):
    """Canonical error response envelope used across every API endpoint."""

    model_config = ConfigDict(frozen=True)

    error: ErrorDetail


class RequestContext(BaseModel):
    """Per-request correlation metadata carried across middleware and logging."""

    model_config = ConfigDict(frozen=True)

    request_id: str
    method: str | None = None
    path: str | None = None


class DependencyCheck(BaseModel):
    """Observed status of a single runtime dependency."""

    model_config = ConfigDict(frozen=True)

    state: DependencyState
    latency_ms: float | None = None
    detail: str | None = None


class HealthResponse(BaseModel):
    """Response payload for health endpoints."""

    model_config = ConfigDict(frozen=True)

    status: Literal["ok", "degraded", "unhealthy"]
    service: str
    version: str
    environment: Environment
    checks: dict[str, DependencyState] = Field(default_factory=dict)


class DetailedHealthResponse(HealthResponse):
    """Readiness payload including per-dependency probe metadata."""

    details: dict[str, DependencyCheck] = Field(default_factory=dict)


class FoundationMetaResponse(BaseModel):
    """Minimal versioned API foundation info under /api/v1."""

    model_config = ConfigDict(frozen=True)

    name: str
    version: str
    api_prefix: str
    environment: Environment
    module: str = "M1"


@runtime_checkable
class CoreLoggerProtocol(Protocol):
    """Minimal structured logger contract exposed by core."""

    def info(self, msg: str, *args: object, **kwargs: object) -> None: ...
    def warning(self, msg: str, *args: object, **kwargs: object) -> None: ...
    def error(self, msg: str, *args: object, **kwargs: object) -> None: ...


@runtime_checkable
class DatabaseSessionProviderProtocol(Protocol):
    """Generic async session context provider (M2 adds models/RLS atop this)."""

    def session(self) -> AbstractAsyncContextManager[object]: ...
    def is_configured(self) -> bool: ...
    async def check_connectivity(self) -> DependencyCheck: ...
    async def close(self) -> None: ...


@runtime_checkable
class CoreServiceProtocol(Protocol):
    """Public service protocol for M1 core foundation."""

    async def get_liveness(self) -> HealthResponse: ...
    async def get_readiness(self) -> DetailedHealthResponse: ...
    def get_meta(self) -> FoundationMetaResponse: ...
    def iter_dependency_names(self) -> AsyncIterator[str]: ...
