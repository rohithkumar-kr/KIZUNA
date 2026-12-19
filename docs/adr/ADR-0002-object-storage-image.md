# ADR-0002: Local Object Storage Image Replacement (`pgsty/silo` for `minio/minio`)

**Status:** `APPROVED WITH CONDITIONS` (Project Owner Decision — 2026-12-19)  
**Date:** 2026-12-19  
**Module Affected:** M1 (Infrastructure Foundation), M3 (Document Management storage adapter), M17 (Release & licensing review)  
**Primary Source Reference:** `Kizuna technical blueprint.pdf` §2 ("MinIO locally, S3-compatible in cloud"), §3  
**Related ADRs:** [ADR-0001](ADR-0001-architecture.md) (D-06: Redis 7 + Celery 5 + MinIO / S3-compatible object storage), [ADR-0003](ADR-0003-m2-database-schema.md)

---

## 1. Context and Problem Statement

KIZUNA's frozen blueprint architecture (ADR-0001 D-06; BP §2, §3) specifies **MinIO** locally and **S3-compatible object storage** in cloud deployments for storing original PDFs, page images, and extracted artifacts.

The initial M1 Compose configuration pinned `minio/minio:RELEASE.2025-04-22T22-12-26Z`, which failed during startup with:

```text
pull access denied for minio/minio, repository does not exist or may require 'docker login'
```

Direct registry checks via `docker manifest inspect` (2026-12-19) confirmed upstream unavailability (not a local login issue):
- **Docker Hub (`minio/minio:RELEASE.2025-04-22T22-12-26Z`):** `denied: requested access to the resource is denied` / `unauthorized: authentication required`.
- **Quay.io (`quay.io/minio/minio:RELEASE.2025-04-22T22-12-26Z`):** `no such manifest`.

---

## 2. Decision (`APPROVED WITH CONDITIONS`)

Use the pinned, community-maintained MinIO fork **`pgsty/silo`** for local Docker Compose development while keeping the service name (`minio`), S3-compatible API contract, environment variables, volume layout, and cloud S3 portability unchanged.

**Approval Conditions (Mandatory):**
1. **Pinned provenance and digest verified** (never use `latest`).
2. **Generic S3-compatible abstraction maintained** in application code (see Section 5 — enforced as an M3 requirement).
3. **Endpoint, buckets, and credentials remain configurable** via environment variables / application settings (no hardcoded Silo hostnames in business logic).
4. **`AGPL-3.0-or-later` licensing implications remain documented** for future distribution or modification (re-verified at M17).

---

## 3. Verified Supply-Chain Provenance and Image Identity (2026-12-19)

| Attribute | Verified Value | Source |
|---|---|---|
| **Pinned image reference** | `pgsty/silo:RELEASE.2026-12-16T00-00-00Z` | `infra/docker-compose.yml` |
| **Source repository** | `https://github.com/pgsty/silo` | OCI label `org.opencontainers.image.source` |
| **Maintainer** | `PGSTY <https://silo.pgsty.com>` | OCI label `maintainer` |
| **Release tag** | `RELEASE.2026-12-16T00-00-00Z` | OCI label `org.opencontainers.image.version` & GitHub release |
| **Source commit** | `863e1f307ed264f79dbb4a54f49e31d99c9c9e2e` | OCI label `org.opencontainers.image.revision` (matches GitHub `863e1f307ed2`) |
| **Expected multi-platform digest** | `sha256:e4c99e238f95c277084ff4ea3d1767cda5cd53739d1405d86f5bb6cfa5022d8f` | Project Owner specification |
| **Local image `RepoDigests`** | `pgsty/silo@sha256:e4c99e238f95c277084ff4ea3d1767cda5cd53739d1405d86f5bb6cfa5022d8f` | `docker image inspect` (**EXACT MATCH**) |
| **`linux/amd64` manifest digest** | `sha256:9496bc4e1078e8e1e66d78dc61a4bea12a75b80593dac4bf46ec2080eaac9f0c` | `docker manifest inspect -v` |
| **`linux/amd64` SLSA attestation** | `sha256:53fdccc60811db70c6af6130c39f6c8157d5128e460c57ff909d3e47b1258dbd` | `docker manifest inspect -v` (`in-toto` / `slsa.dev/provenance/v1`) |
| **`linux/arm64` manifest digest** | `sha256:5ab7736a724cb517246c535b305bc9f9e30de7b797bf9d083dcf83240c94a875` | `docker manifest inspect -v` |
| **`linux/arm64` SLSA attestation** | `sha256:66e9cd9467ba6b27feff792ddc83ee93f225bf743642f90633140563277aa740` | `docker manifest inspect -v` (`in-toto` / `slsa.dev/provenance/v1`) |
| **Base image & build date** | `ubi9/ubi-micro` (`9.9`), created `2026-12-15T22:46:28Z` | OCI image labels |
| **Declared licence** | `AGPL-3.0-or-later` | OCI label `org.opencontainers.image.licenses` & startup log |

---

## 4. Compatibility and Runtime Verification Evidence (2026-12-19)

| Check | Result | Evidence |
|---|---|---|
| Registry pull & digest match | **PASS** | `RepoDigests` matches expected `sha256:e4c99e238f95c277084ff4ea3d1767cda5cd53739d1405d86f5bb6cfa5022d8f` |
| Entrypoint & command | **PASS** | `/usr/bin/docker-entrypoint.sh` rewrites `server` → `silo server` (and `minio` → `silo`) |
| Environment variables | **PASS** | Compatible with `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`, and `MINIO_*_FILE` |
| Bundled tools | **PASS** | `/usr/bin/curl` and `/usr/bin/mc` (`-> mcli`) present |
| Container health check | **PASS** | `kizuna-minio-1` reached `Up 19 minutes (healthy)` via `curl -fsS http://localhost:9000/minio/health/live` |
| HTTP health endpoints | **PASS** | `GET http://127.0.0.1:9000/minio/health/live` → `200`; `/minio/health/ready` → `200` |
| Backend readiness integration | **PASS** | `GET http://127.0.0.1:8001/health/ready` returned `minio: "healthy"` (internal `http://minio:9000/minio/health/live` HTTP `200`) |
| Volume persistence | **PASS** | `minio_data:/data` mounted and formatted; `docker compose down` preserved volumes (no `-v`) |
| S3 API round-trip | **PASS** | `mc` inside container (bucket create → PUT → GET → DELETE → bucket remove): `S3_ROUNDTRIP=kizuna-s3-ok` |

---

## 5. Generic S3 Exit-Path Inspection (Actual Code Audit)

Inspected `backend/` and `frontend/src/` for `minio`, `silo`, `boto`, and `s3` references (2026-12-19):
- **Silo-specific references in app code:** **0** (none).
- **Hardcoded Silo/MinIO hostnames in app business logic:** **0** (none).
- **Current M1 references (`minio` only):**
  - `backend/app/core/config.py`: `minio_endpoint: str | None = None` (`KIZUNA_MINIO_ENDPOINT`, configurable via env).
  - `backend/app/core/health.py`: `check_minio_connectivity()` performs an M1 liveness probe (`GET ${minio_endpoint}/minio/health/live`). *(Note: `/minio/health/live` is a MinIO/Silo-specific health path used only for local Compose readiness probing in M1, not object-storage business logic.)*
  - `backend/app/core/service.py`: lists `"minio"` as an M1 readiness dependency name.
- **Generic S3 `StorageClient` abstraction status:** **Not yet implemented** (by strict module boundary, M1 owns no object-storage workflows).
- **Mandatory M3 requirement:** When implementing **M3 (`Document Management`)**, all object-storage operations (`put`, `get`, `delete`, `presign`, `head`) must go through a typed generic S3-compatible `StorageClient` protocol in `backend/app/documents/interfaces.py` with:
  - Configurable endpoint URL, bucket name(s), region, access key, and secret key strictly via environment variables / `AppSettings`.
  - Zero Silo-specific or MinIO-specific SDK calls in business logic.
  - Zero hardcoded Silo/MinIO hostnames in business logic.
  - Contract tests proving provider portability (e.g., Silo locally, S3-compatible cloud store in production).

---

## 6. Licensing Considerations (`AGPL-3.0-or-later`)

- **License:** `AGPL-3.0-or-later` (declared in OCI labels and container startup banner: `Copyright: 2015-2025 MinIO, Inc.`, `Modifications: Copyright 2025-2026 PGSTY`).
- Silo is an **independent MinIO fork** maintained by PGSTY.
- The project owner has acknowledged this licensing consideration for local development.
- **Important disclaimer:** This ADR is **not a legal opinion** and does **not** make a blanket determination of licensing obligations. Running Silo as an unmodified separate container accessed over the S3 HTTP API does **not** automatically mean KIZUNA must publish its source code; specific deployment, modification, or commercial redistribution obligations must be reviewed if KIZUNA is ever externally distributed or commercialized (M17).

---

## 7. Operational Risks and Alternatives Considered

- **Risks:** Smaller community maintainer (`PGSTY`), upstream patch cadence, potential future env/health-endpoint drift, third-party supply-chain trust. Mitigated by pinning immutable release tags/digests (never `latest`), verifying SLSA provenance, and enforcing the generic S3 `StorageClient` exit path in M3.
- **Alternatives rejected/deferred:** Keeping removed `minio/minio:RELEASE.2025-04-22T22-12-26Z` (unavailable on Docker Hub & Quay.io); building upstream MinIO from source (maintenance burden); requiring cloud S3 locally (violates BP local-first principle); SeaweedFS/Garage/RustFS/LocalStack (retained as fallback options if `pgsty/silo` becomes unmaintained).
