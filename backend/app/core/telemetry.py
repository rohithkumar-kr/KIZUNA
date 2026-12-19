"""OpenTelemetry initialization and Prometheus metrics registry (M1)."""

from __future__ import annotations

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)


class TelemetryRegistry:
    """App-scoped Prometheus metrics and OpenTelemetry provider wrapper."""

    def __init__(self, *, service_name: str = "kizuna-backend", otel_enabled: bool = True) -> None:
        self.service_name = service_name
        self.otel_enabled = otel_enabled
        self.registry = CollectorRegistry(auto_describe=True)
        self.requests_total = Counter(
            "kizuna_http_requests_total",
            "Total HTTP requests handled by the API.",
            labelnames=("method", "route", "status_code"),
            registry=self.registry,
        )
        self.request_duration_seconds = Histogram(
            "kizuna_http_request_duration_seconds",
            "HTTP request latency in seconds.",
            labelnames=("method", "route"),
            registry=self.registry,
        )
        self._tracer_provider: TracerProvider | None = None

    def initialize_tracing(self) -> None:
        """Configure a local-first OpenTelemetry TracerProvider safely."""
        if not self.otel_enabled:
            return
        resource = Resource.create({"service.name": self.service_name})
        self._tracer_provider = TracerProvider(resource=resource)
        current = trace.get_tracer_provider()
        if not isinstance(current, TracerProvider):
            trace.set_tracer_provider(self._tracer_provider)

    def shutdown_tracing(self) -> None:
        """Flush and shut down tracing resources cleanly."""
        if self._tracer_provider is not None:
            self._tracer_provider.shutdown()
            self._tracer_provider = None

    def record_request(
        self,
        *,
        method: str,
        route: str,
        status_code: int,
        duration_seconds: float,
    ) -> None:
        self.requests_total.labels(
            method=method,
            route=route,
            status_code=str(status_code),
        ).inc()
        self.request_duration_seconds.labels(method=method, route=route).observe(duration_seconds)

    def render_metrics(self) -> tuple[bytes, str]:
        return generate_latest(self.registry), CONTENT_TYPE_LATEST
