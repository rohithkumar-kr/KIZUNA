"""API smoke, error envelope, request ID, CORS, and lifespan tests (M1)."""

from __future__ import annotations

import pytest
from fastapi import Query
from httpx import ASGITransport, AsyncClient

from app.core.config import AppSettings
from app.core.errors import AppError, NotFoundError
from app.core.security import sanitize_request_id
from app.main import create_app


def _make_settings(**overrides: object) -> AppSettings:
    params: dict[str, object] = {"environment": "testing", "otel_enabled": False}
    params.update(overrides)
    return AppSettings(_env_file=None, **params)  # type: ignore[call-arg, arg-type]


def test_sanitize_request_id() -> None:
    assert sanitize_request_id("req-123_abc.1") == "req-123_abc.1"
    generated = sanitize_request_id("bad header\nwith injection")
    assert generated != "bad header\nwith injection"
    assert len(generated) == 36


async def test_health_meta_metrics_and_request_id() -> None:
    app = create_app(_make_settings())
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/health", headers={"X-Request-ID": "trace-001"})
            assert resp.status_code == 200
            assert resp.headers["X-Request-ID"] == "trace-001"
            assert resp.headers["X-Content-Type-Options"] == "nosniff"
            assert resp.headers["X-Frame-Options"] == "DENY"
            assert resp.json()["status"] == "ok"

            meta = await client.get("/api/v1/meta")
            assert meta.status_code == 200
            assert meta.json()["api_prefix"] == "/api/v1"
            assert meta.json()["module"] == "M1"

            metrics = await client.get("/metrics")
            assert metrics.status_code == 200
            assert "kizuna_http_requests_total" in metrics.text


async def test_standardized_error_envelopes() -> None:
    app = create_app(_make_settings())

    @app.get("/_test/app-error")
    async def trigger_app_error() -> None:
        raise NotFoundError("Sample missing resource.", code="SAMPLE_NOT_FOUND")

    @app.get("/_test/custom-error")
    async def trigger_custom_error() -> None:
        raise AppError(code="CUSTOM_FAIL", message="Custom domain failure.", status_code=400)

    @app.get("/_test/validate")
    async def trigger_validation(limit: int = Query(..., ge=1, le=100)) -> dict[str, int]:
        return {"limit": limit}

    @app.get("/_test/boom")
    async def trigger_unhandled() -> None:
        raise RuntimeError("sensitive internal traceback detail")

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r_404 = await client.get("/does-not-exist", headers={"X-Request-ID": "err-404"})
        assert r_404.status_code == 404
        assert r_404.json()["error"]["code"] == "NOT_FOUND"
        assert r_404.json()["error"]["request_id"] == "err-404"

        r_app = await client.get("/_test/app-error")
        assert r_app.status_code == 404
        assert r_app.json()["error"]["code"] == "SAMPLE_NOT_FOUND"

        r_custom = await client.get("/_test/custom-error")
        assert r_custom.status_code == 400
        assert r_custom.json()["error"]["code"] == "CUSTOM_FAIL"

        r_val = await client.get("/_test/validate?limit=999")
        assert r_val.status_code == 422
        assert r_val.json()["error"]["code"] == "VALIDATION_ERROR"
        assert "request_id" in r_val.json()["error"]

        r_500 = await client.get("/_test/boom", headers={"X-Request-ID": "err-500"})
        assert r_500.status_code == 500
        body = r_500.json()
        assert body == {
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected internal error occurred.",
                "request_id": "err-500",
            }
        }
        assert "sensitive internal traceback" not in r_500.text


async def test_cors_and_production_hsts_header() -> None:
    app = create_app(
        _make_settings(
            environment="production",
            cors_origins=["https://kizuna.example.com"],
        )
    )
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        preflight = await client.options(
            "/api/v1/meta",
            headers={
                "Origin": "https://kizuna.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == "https://kizuna.example.com"

        resp = await client.get("/health", headers={"Origin": "https://evil.example.com"})
        assert "access-control-allow-origin" not in resp.headers
        assert "strict-transport-security" in resp.headers


@pytest.mark.asyncio
async def test_readiness_honestly_reports_not_configured() -> None:
    app = create_app(_make_settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        ready = await client.get("/health/ready")
        assert ready.status_code == 200
        body = ready.json()
        assert body["status"] == "degraded"
        assert body["checks"] == {
            "database": "not_configured",
            "redis": "not_configured",
            "minio": "not_configured",
        }
