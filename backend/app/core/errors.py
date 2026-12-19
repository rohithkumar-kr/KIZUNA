"""Standardized error hierarchy and FastAPI exception handlers (M1).

Matches BP §6 canonical error envelope:
    {"error": {"code": "...", "message": "...", "request_id": "..."}}
"""

from __future__ import annotations

import logging
import uuid
from typing import cast

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.interfaces import ErrorDetail, ErrorEnvelope
from app.core.logging import get_request_id

logger = logging.getLogger("kizuna.errors")


class AppError(Exception):
    """Base application exception mapped to the canonical error envelope."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class ValidationAppError(AppError):
    """Raised when domain or input validation fails."""

    def __init__(self, message: str, *, code: str = "VALIDATION_ERROR") -> None:
        super().__init__(
            code=code,
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str = "Resource not found.", *, code: str = "NOT_FOUND") -> None:
        super().__init__(code=code, message=message, status_code=status.HTTP_404_NOT_FOUND)


class DependencyUnavailableError(AppError):
    """Raised when a required backend dependency is unavailable."""

    def __init__(
        self,
        message: str = "Service dependency is temporarily unavailable.",
        *,
        code: str = "DEPENDENCY_UNAVAILABLE",
    ) -> None:
        super().__init__(
            code=code,
            message=message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


def _resolve_request_id(request: Request) -> str:
    state_id = getattr(request.state, "request_id", None)
    if isinstance(state_id, str) and state_id:
        return state_id
    ctx_id = get_request_id()
    if ctx_id:
        return ctx_id
    return str(uuid.uuid4())


def build_error_response(
    *,
    request: Request,
    status_code: int,
    code: str,
    message: str,
) -> JSONResponse:
    """Create a JSONResponse formatted with the canonical ErrorEnvelope."""
    request_id = _resolve_request_id(request)
    envelope = ErrorEnvelope(
        error=ErrorDetail(code=code, message=message, request_id=request_id)
    )
    return JSONResponse(
        status_code=status_code,
        content=envelope.model_dump(),
        headers={"X-Request-ID": request_id},
    )


_HTTP_CODE_MAP: dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "FILE_TOO_LARGE",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    500: "INTERNAL_ERROR",
    502: "BAD_GATEWAY",
    503: "DEPENDENCY_UNAVAILABLE",
}


async def _handle_app_error(request: Request, exc: Exception) -> JSONResponse:
    app_exc = cast(AppError, exc)
    logger.warning(
        "application_error",
        extra={"error_code": app_exc.code, "status_code": app_exc.status_code},
    )
    return build_error_response(
        request=request,
        status_code=app_exc.status_code,
        code=app_exc.code,
        message=app_exc.message,
    )


async def _handle_http_exception(request: Request, exc: Exception) -> JSONResponse:
    http_exc = cast(StarletteHTTPException, exc)
    code = _HTTP_CODE_MAP.get(http_exc.status_code, f"HTTP_{http_exc.status_code}")
    message = http_exc.detail if isinstance(http_exc.detail, str) else "Request failed."
    return build_error_response(
        request=request,
        status_code=http_exc.status_code,
        code=code,
        message=message,
    )


async def _handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    val_exc = cast(RequestValidationError, exc)
    first = val_exc.errors()[0] if val_exc.errors() else None
    if first is not None:
        loc = ".".join(str(part) for part in first.get("loc", ()))
        msg = str(first.get("msg", "Invalid request input."))
        message = f"Validation failed at '{loc}': {msg}" if loc else f"Validation failed: {msg}"
    else:
        message = "Request validation failed."
    logger.info("validation_error", extra={"error_count": len(val_exc.errors())})
    return build_error_response(
        request=request,
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="VALIDATION_ERROR",
        message=message,
    )


async def _handle_unhandled_exception(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "unhandled_exception",
        exc_info=(type(exc), exc, exc.__traceback__),
        extra={"path": request.url.path, "method": request.method},
    )
    return build_error_response(
        request=request,
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        code="INTERNAL_ERROR",
        message="An unexpected internal error occurred.",
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach canonical M1 exception handlers to a FastAPI application."""
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(Exception, _handle_unhandled_exception)
