# KIZUNA — API Conventions and Contracts

**Document ID:** KIZUNA-API-CONV-M0  
**Version:** 1.0 (M0 Baseline Draft)  
**Status:** Draft — Pending Project Owner Approval  
**Primary Authoritative Source:** `Kizuna technical blueprint.pdf` (BP §6)  
**Supporting References:** `KIZUNA SRS 1.2.docx` [SRS], `KIZUNA SAD.docx` [SAD §12]  
**OpenAPI Skeleton:** [openapi.json](openapi.json)

> **Implementation Notice:** No endpoints are implemented during M0. `openapi.json` is the contract skeleton derived strictly from the source documents.

---

## 1. API Versioning

- All application REST endpoints are versioned under **`/api/v1`** [BP §6; SAD §12.2].
- Operational endpoints **`GET /health`** and **`GET /metrics`** are documented at root path per BP §6.
- Breaking changes require a new API version (`/api/v2`) or an approved ADR and synchronized frontend client update.

## 2. Endpoint Naming Conventions

- **Primary baseline (BP §6; see `CF-023`):** Workspace-scoped creation/query resources nest under `/workspaces/{id}/...` (`documents`, `search`, `graph`, `conflicts`, `members`). Resource-specific operations address the resource directly (`/documents/{id}`, `/versions/{id}/status`, `/conversations/{id}/messages`, `/messages/{id}/citations`, `/entities/{id}`, `/eval/runs/{id}`).
- Use lowercase plural nouns with hyphenated multi-word segments where needed.
- Path IDs are UUID strings (except page number `{n}`, integer ≥ 1).
- Supporting endpoints requested by SRS §5 but absent from BP §6 (e.g., version activation/rollback, document listing, feedback) are marked **Proposed** in `openapi.json` until approved.

## 3. HTTP Methods

| Method | Semantics |
|---|---|
| `GET` | Safe, idempotent read (metadata, status, lists, citations, traces, graph, conflicts) |
| `POST` | Create resource, upload file, invoke action (`reprocess`, `search`, `auth/*`, `eval/runs`), or stream SSE answer |
| `DELETE` | Soft delete + enqueue asynchronous purge (`DELETE /api/v1/documents/{id}`) |

## 4. Request and Response Conventions

- JSON payloads use `application/json; charset=utf-8` with `snake_case` field names matching database/Pydantic conventions.
- File uploads use `multipart/form-data`.
- Timestamps use ISO 8601 UTC strings (`TIMESTAMPTZ`).
- UUIDs use canonical lowercase hyphenated UUID strings.
- Async operations (`POST /workspaces/{id}/documents`, `POST /versions/{id}/reprocess`, `DELETE /documents/{id}`, `POST /eval/runs`) return immediately with the resource/job identifier and initial status rather than blocking on completion [BP §6; SAD §12.3].

## 5. Error Response Format (BP §6 — Frozen)

Every non-2xx error response uses this exact JSON envelope with stable machine-readable error codes:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable explanation without internal stack traces or secrets.",
    "request_id": "00000000-0000-0000-0000-000000000000"
  }
}
```

### Standard HTTP Status Mapping

| Status | Meaning | Example Error Codes (Proposed) |
|---|---|---|
| `400` | Bad request / domain rule violation | `INVALID_FILE_TYPE`, `DUPLICATE_DOCUMENT`, `INVALID_STATE_TRANSITION` |
| `401` | Unauthenticated / expired or revoked token | `UNAUTHORIZED`, `TOKEN_EXPIRED`, `TOKEN_REVOKED` |
| `403` | Authenticated but insufficient workspace/document permission | `FORBIDDEN`, `INSUFFICIENT_ROLE` |
| `404` | Resource not found (or hidden due to workspace isolation) | `NOT_FOUND` |
| `409` | Conflict (e.g., duplicate email, concurrent active eval run) | `CONFLICT` |
| `413` | File exceeds upload size limit | `FILE_TOO_LARGE` |
| `422` | Request schema / Pydantic validation error | `VALIDATION_ERROR` |
| `429` | Rate limit or concurrency cap exceeded | `RATE_LIMITED` |
| `500` | Unexpected internal error | `INTERNAL_ERROR` |
| `502` / `503` | External AI / dependency unavailable | `PROVIDER_UNAVAILABLE`, `DEPENDENCY_UNAVAILABLE` |

*Exact error code registry will be finalized in M1 `core/errors.py` without breaking the envelope shape.*

## 6. Validation Errors

FastAPI/Pydantic v2 validation errors (`422`) must be reshaped by M1's global exception handler into the canonical `{"error": {"code", "message", "request_id"}}` envelope (never exposing raw internal stack traces or sensitive submitted values such as passwords).

## 7. Authentication and Authorization Expectations

- **Access token:** Short-lived JWT supplied via `Authorization: Bearer <token>` header (exact cookie vs header delivery for access tokens finalized in M14; BP §2 specifies JWT access tokens + rotating refresh tokens in `HttpOnly` cookies).
- **Refresh token:** Rotating opaque token sent strictly via `HttpOnly` cookie (`Secure` in production, appropriate `SameSite`). Never exposed to JavaScript or logged.
- **Public endpoints:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `GET /health` (readiness details appropriately restricted in prod).
- **Protected endpoints:** Require valid access token + workspace membership check + role check (`owner`, `admin`, `editor`/`contributor` per `CF-008`, `viewer`) + optional `document_permissions` check (`CF-017`).
- **Isolation:** Cross-workspace resource IDs must return `403` or `404` consistently without leaking resource existence; PostgreSQL RLS (`app.workspace_id`) is set per request.

## 8. Pagination Convention (Proposed — `API-006`)

The source documents do not mandate a specific pagination wire format. The following **proposed** convention should be confirmed in M1 before list endpoints are implemented:

- Query parameters: `limit` (integer, default/max defined in M1) and `offset` or opaque `cursor`.
- Response envelope for list endpoints: `items` array plus pagination metadata (`total` or `next_cursor`, `limit`).
- Note: Do not treat exact default/max page sizes as frozen until confirmed in M1.

## 9. Streaming and Server-Sent Events (SSE) Conventions (BP §6; `CF-004`)

`POST /api/v1/conversations/{id}/messages` responds with `Content-Type: text/event-stream`.

**Event order for answerable questions:**

1. `retrieval` — summary of retrieved candidate set (count, top doc/version refs, confidence).
2. `token` (0..N events) — partial answer text chunk.
3. `citation` (0..N events) — claim ID, chunk ID, page number, `char_start`, `char_end`, `support_score`.
4. `verification` (0..N events) — per-claim verification status (`supported`, `partial`, `unsupported`).
5. `done` — final event with input/output token counts, estimated cost USD, and message ID.

**Event sequence when evidence is insufficient:**

1. `retrieval` — candidate summary (low confidence or empty).
2. `abstain` — explicit abstention reason (replaces `token` events).
3. `done` — terminal summary.

*Conflict Note (`CF-004`):* SRS v1.2 excludes SSE streaming and requires full pre-display validation. Confirm via ADR prior to M10/M15 whether the frontend displays streamed tokens labeled "verifying..." until `verification`/`done` arrives.

## 10. API Compatibility and Contract Versioning

- FastAPI auto-generates the authoritative OpenAPI JSON schema committed to `docs/api/openapi.json` [BP §6].
- Frontend TypeScript client (`frontend/src/lib/api/`) is regenerated from `docs/api/openapi.json` [BP §6].
- CI fails if:
  - Live FastAPI OpenAPI differs from committed `docs/api/openapi.json`.
  - Generated frontend client fails TypeScript compilation or build after an API change.
- Non-breaking additive changes (new optional fields, new endpoints) are permitted within `/api/v1`.
- Breaking changes (removing/renaming fields, tightening constraints, changing status semantics) require an approved ADR and caller migration in the same PR (or a new version prefix).
