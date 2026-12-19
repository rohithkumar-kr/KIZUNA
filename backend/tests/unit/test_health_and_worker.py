"""Tests for honest readiness aggregation, mocked failures, and Celery bootstrap (M1)."""

from __future__ import annotations

from httpx import ASGITransport, AsyncClient

from app.core.config import AppSettings
from app.core.health import compute_overall_status
from app.core.interfaces import DependencyCheck
from app.main import create_app
from app.worker import create_celery_app


def test_compute_overall_status() -> None:
    assert compute_overall_status({}) == "ok"
    assert (
        compute_overall_status({"database": "healthy", "redis": "healthy", "minio": "healthy"})
        == "ok"
    )
    assert (
        compute_overall_status(
            {"database": "healthy", "redis": "not_configured", "minio": "healthy"}
        )
        == "degraded"
    )
    assert (
        compute_overall_status(
            {"database": "unhealthy", "redis": "healthy", "minio": "healthy"}
        )
        == "unhealthy"
    )


async def test_readiness_returns_503_when_dependency_unhealthy(monkeypatch: object) -> None:
    from app.core import health as health_mod

    settings = AppSettings(
        _env_file=None,  # type: ignore[call-arg]
        environment="testing",
        otel_enabled=False,
        database_url="postgresql+asyncpg://user:pass@127.0.0.1:59999/none",  # type: ignore[arg-type]
        readiness_timeout_seconds=0.3,
    )
    app = create_app(settings)

    async def fake_ok(*_args: object, **_kwargs: object) -> DependencyCheck:
        return DependencyCheck(state="healthy", latency_ms=1.0)

    monkeypatch.setattr(health_mod, "check_redis_connectivity", fake_ok)  # type: ignore[attr-defined]
    monkeypatch.setattr(health_mod, "check_minio_connectivity", fake_ok)  # type: ignore[attr-defined]

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/health/ready")
            assert resp.status_code == 503
            body = resp.json()
            assert body["status"] == "unhealthy"
            assert body["checks"]["database"] == "unhealthy"
            assert body["checks"]["redis"] == "healthy"
            assert body["checks"]["minio"] == "healthy"


def test_celery_worker_bootstrap_has_no_future_module_tasks() -> None:
    settings = AppSettings(_env_file=None, environment="testing")  # type: ignore[call-arg]
    celery_app = create_celery_app(settings)
    custom_tasks = [name for name in celery_app.tasks if not name.startswith("celery.")]
    assert custom_tasks == []
    assert celery_app.conf.task_serializer == "json"
    assert celery_app.conf.enable_utc is True
