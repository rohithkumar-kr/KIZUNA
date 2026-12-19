"""Structured JSON logging with request correlation and secret redaction (M1)."""

from __future__ import annotations

import json
import logging
import re
import sys
from contextvars import ContextVar, Token
from datetime import UTC, datetime
from typing import Any

REDACTED = "[REDACTED]"

_REQUEST_ID_CTX: ContextVar[str | None] = ContextVar("kizuna_request_id", default=None)

_SENSITIVE_KEYS = frozenset(
    {
        "password",
        "passwd",
        "secret",
        "token",
        "access_token",
        "refresh_token",
        "api_key",
        "apikey",
        "authorization",
        "cookie",
        "set-cookie",
        "database_url",
        "redis_url",
        "dsn",
        "credentials",
    }
)

_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9._\-+/=]+", re.IGNORECASE)
_URL_CRED_RE = re.compile(r"([a-zA-Z][a-zA-Z0-9+.\-]*://[^:/\s]+:)([^@\s/]+)(@)")


def set_request_id(request_id: str | None) -> Token[str | None]:
    """Bind the active request correlation ID to the current async context."""
    return _REQUEST_ID_CTX.set(request_id)


def reset_request_id(token: Token[str | None]) -> None:
    """Restore previous request correlation ID context."""
    _REQUEST_ID_CTX.reset(token)


def get_request_id() -> str | None:
    """Return the active request correlation ID, if bound."""
    return _REQUEST_ID_CTX.get()


def redact_string(value: str) -> str:
    """Mask inline Bearer tokens and URL-embedded passwords."""
    masked = _BEARER_RE.sub(rf"\1{REDACTED}", value)
    return _URL_CRED_RE.sub(rf"\1{REDACTED}\3", masked)


def redact_value(value: Any, *, key: str | None = None) -> Any:
    """Recursively redact sensitive keys and inline credential patterns."""
    if key is not None and any(token in key.lower() for token in _SENSITIVE_KEYS):
        return REDACTED
    if isinstance(value, dict):
        return {str(k): redact_value(v, key=str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact_value(item) for item in value]
    if isinstance(value, str):
        return redact_string(value)
    return value


_STANDARD_RECORD_ATTRS = frozenset(
    logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys()
) | {
    "message",
    "asctime",
}


class JsonLogFormatter(logging.Formatter):
    """Formats log records as single-line structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_string(record.getMessage()),
            "request_id": getattr(record, "request_id", None) or get_request_id(),
        }

        extra_fields = {
            key: value
            for key, value in record.__dict__.items()
            if key not in _STANDARD_RECORD_ATTRS and key != "request_id"
        }
        if extra_fields:
            payload["extra"] = redact_value(extra_fields)

        if record.exc_info:
            payload["exception"] = redact_string(self.formatException(record.exc_info))

        return json.dumps(payload, default=str, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    """Configure root structured JSON logging safely and idempotently."""
    root_logger = logging.getLogger()
    root_logger.setLevel(level.upper())

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())

    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    for noisy_logger in ("uvicorn.access",):
        logging.getLogger(noisy_logger).handlers.clear()
        logging.getLogger(noisy_logger).propagate = True
