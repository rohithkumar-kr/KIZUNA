"""M1 baseline HTTP security helpers and headers middleware.

NOTE: Authentication, registration, login, JWT handling, and RBAC belong
strictly to M14 and are NOT implemented here.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

_SAFE_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._\-]{1,128}$")


def sanitize_request_id(header_value: str | None) -> str:
    """Reuse caller-supplied X-Request-ID only when syntactically safe."""
    if header_value and _SAFE_REQUEST_ID_RE.match(header_value.strip()):
        return header_value.strip()
    return str(uuid.uuid4())


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach conservative baseline HTTP security headers to all responses."""

    def __init__(self, app: ASGIApp, *, is_production: bool = False) -> None:
        super().__init__(app)
        self._is_production = is_production

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if self._is_production:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response
