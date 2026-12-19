/**
 * Minimal M1 API contract types matching backend/app/core/interfaces.py
 * and docs/api/api-conventions.md.
 *
 * Full OpenAPI client generation will expand in subsequent modules as API
 * endpoints are implemented (M3–M16).
 */

export type DependencyState = "healthy" | "unhealthy" | "not_configured";

export interface ErrorDetail {
  code: string;
  message: string;
  request_id: string;
}

export interface ErrorEnvelope {
  error: ErrorDetail;
}

export interface HealthResponse {
  status: "ok" | "degraded" | "unhealthy";
  service: string;
  version: string;
  environment: "development" | "testing" | "production";
  checks: Record<string, DependencyState>;
}

export interface FoundationMetaResponse {
  name: string;
  version: string;
  api_prefix: string;
  environment: "development" | "testing" | "production";
  module: string;
}
