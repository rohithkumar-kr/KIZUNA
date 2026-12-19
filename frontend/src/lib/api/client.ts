import type { ErrorEnvelope, FoundationMetaResponse, HealthResponse } from "./types";

const DEFAULT_API_URL = "http://localhost:8000";

export function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_URL?.trim();
  return (configured && configured.length > 0 ? configured : DEFAULT_API_URL).replace(/\/+$/, "");
}

export class ApiClientError extends Error {
  public readonly status: number;
  public readonly code: string;
  public readonly requestId: string | null;

  constructor(params: { status: number; code: string; message: string; requestId?: string | null }) {
    super(params.message);
    this.name = "ApiClientError";
    this.status = params.status;
    this.code = params.code;
    this.requestId = params.requestId ?? null;
  }
}

function isErrorEnvelope(value: unknown): value is ErrorEnvelope {
  if (typeof value !== "object" || value === null || !("error" in value)) {
    return false;
  }
  const err = (value as { error: unknown }).error;
  return (
    typeof err === "object" &&
    err !== null &&
    "code" in err &&
    "message" in err &&
    "request_id" in err
  );
}

async function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });

  if (!response.ok) {
    let body: unknown = null;
    try {
      body = await response.json();
    } catch {
      body = null;
    }
    if (isErrorEnvelope(body)) {
      throw new ApiClientError({
        status: response.status,
        code: body.error.code,
        message: body.error.message,
        requestId: body.error.request_id,
      });
    }
    throw new ApiClientError({
      status: response.status,
      code: `HTTP_${response.status}`,
      message: `API request failed with status ${response.status}.`,
      requestId: response.headers.get("X-Request-ID"),
    });
  }

  return (await response.json()) as T;
}

export function fetchBackendHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return apiGet<HealthResponse>("/health", signal);
}

export function fetchFoundationMeta(signal?: AbortSignal): Promise<FoundationMetaResponse> {
  return apiGet<FoundationMetaResponse>("/api/v1/meta", signal);
}
