"""Tests for structured JSON logging, correlation IDs, and secret redaction (M1)."""

from __future__ import annotations

import json
import logging

from app.core.logging import (
    REDACTED,
    JsonLogFormatter,
    redact_string,
    redact_value,
    reset_request_id,
    set_request_id,
)


def test_redact_string_masks_bearer_and_url_passwords() -> None:
    raw = "Auth Bearer eyJhbGciOiJIUzI1NiJ9.abc.def connecting to postgresql://admin:s3cr3t@db:5432/app"
    masked = redact_string(raw)
    assert "eyJhbGciOiJIUzI1NiJ9" not in masked
    assert "s3cr3t" not in masked
    assert masked.count(REDACTED) == 2


def test_redact_value_handles_nested_sensitive_keys() -> None:
    data = {
        "user": "alice",
        "password": "my-password",
        "nested": {
            "access_token": "tok_123",
            "items": ["Bearer secret-token", "safe-value"],
        },
    }
    clean = redact_value(data)
    assert clean["user"] == "alice"
    assert clean["password"] == REDACTED
    assert clean["nested"]["access_token"] == REDACTED
    assert "secret-token" not in clean["nested"]["items"][0]
    assert clean["nested"]["items"][1] == "safe-value"


def test_json_formatter_includes_request_id_and_redacts_secrets() -> None:
    formatter = JsonLogFormatter()
    token = set_request_id("req-abc-123")
    try:
        record = logging.LogRecord(
            name="kizuna.test",
            level=logging.INFO,
            pathname=__file__,
            lineno=10,
            msg="Connecting with Bearer my-jwt-token",
            args=(),
            exc_info=None,
        )
        record.api_key = "sk-live-secret"
        output = formatter.format(record)
    finally:
        reset_request_id(token)

    parsed = json.loads(output)
    assert parsed["level"] == "INFO"
    assert parsed["logger"] == "kizuna.test"
    assert parsed["request_id"] == "req-abc-123"
    assert "my-jwt-token" not in parsed["message"]
    assert parsed["extra"]["api_key"] == REDACTED
    assert "timestamp" in parsed
