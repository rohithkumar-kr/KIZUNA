# KIZUNA — System Architecture

**Document ID:** KIZUNA-ARCH-M0  
**Version:** 1.0 (M0 Baseline Draft)  
**Status:** Draft — Pending Project Owner Approval  
**Primary Authoritative Source:** `Kizuna technical blueprint.pdf` (Dec 18, 2026) [BP]  
**Supporting References:** `KIZUNA SRS 1.2.docx` [SRS], `KIZUNA SAD.docx` [SAD], `KIZUNA Database Design.docx` [DBDD]  
**Related Documents:** [srs.md](srs.md), [module-specifications.md](module-specifications.md), [source-conflicts.md](source-conflicts.md), [ADR-0001](adr/ADR-0001-architecture.md)

---

## 9.1 Architectural Overview

KIZUNA is a **modular monolith with asynchronous background workers**, built local-first in Docker Compose for English and Japanese evidence-grounded technical research [BP §1, §3; SAD §3.1].

### Frozen Architectural Principles (BP §1)

1. **Contract before code:** Every backend module publishes `interfaces.py` (Pydantic v2 models and service `Protocol`s) and `service.py`. Other modules import only `interfaces.py`, never internals.
2. **One-way dependencies:** A module may depend only on lower-numbered modules in the same flow, verified in CI by `import-linter`.
3. **Additive migrations only:** Alembic migrations add tables/columns; destructive changes require two-step deprecate-then-drop across releases.
4. **Idempotent and resumable pipeline stages:** Re-running a stage on the same document version yields identical state with zero duplicates.
5. **Versioned everything:** Documents, chunks, embeddings, prompts, and the embedding model each carry version IDs so swaps trigger re-indexing instead of silent mixing.
6. **Acceptance gate per module:** Every module passes unit tests, integration tests, and acceptance criteria before the next module starts.
7. **Real metrics only:** Evaluation numbers come strictly from the M16 harness on a labelled English–Japanese dataset.
8. **ADR governance:** Stack, schema, or contract changes require an approved ADR in `docs/adr/`.

### Main System Components & Execution Boundaries

Per BP §3 and SAD §3.3, KIZUNA operates across four execution boundaries delivered via six core local Docker containers (plus optional observability/reverse-proxy services in `infra/` — see `CF-025`):

| Boundary | Container / Service | Responsibility |
|---|---|---|
| Client | `frontend` (Next.js) | UI rendering, i18n (`en`/`ja`), PDF.js viewer, Cytoscape.js graph, SSE chat client, generated OpenAPI client |
| Application | `backend` (FastAPI) | REST API (`/api/v1`), SSE streaming, auth/RBAC, orchestration of modular monolith services, RLS session context |
| Background Execution | `worker` (Celery 5) + `redis` (Redis 7) | Shared Python codebase executing async document ingestion (`parse`, `chunk`, `embed`, `index`, `graph`), purge jobs, retries, and evaluation runs |
| Persistence | `postgres` (PostgreSQL + pgvector) + `minio` (MinIO) | Single relational/vector/FTS source of truth; S3-compatible object storage for original files (and extracted artifacts) |
| External AI (via backend adapters) | Hosted LLM (default: Claude API), OCR (optional cloud fallback) | Accessed exclusively by backend/worker adapters, never directly from frontend |

**Strict boundary rule:** The frontend never communicates directly with PostgreSQL, Redis, MinIO, or external AI providers [SAD §3.3].

### Repository Layout (BP §3; see `CF-027`)

```text
kizuna/
├── docs/                # srs.md, architecture.md, adr/, api/openapi.json, diagrams/
├── infra/               # docker-compose.yml, Dockerfiles, nginx, grafana
├── backend/
│   ├── app/
│   │   ├── core/        # config, logging, errors, security, db session (M1)
│   │   ├── db/          # models, alembic migrations (M2)
│   │   ├── documents/   # upload, versions, storage, permissions (M3)
│   │   ├── parsing/     # extractors, OCR, layout, quality checks (M4)
│   │   ├── chunking/    # cleaning, language, structure, chunkers (M5)
│   │   ├── indexing/    # celery tasks, embeddings, indexes, recovery (M6)
│   │   ├── query/       # language, normalisation, expansion (M7)
│   │   ├── retrieval/   # dense, keyword, RRF, filters (M8)
│   │   ├── ranking/     # reranker, context expansion, confidence (M9)
│   │   ├── generation/  # llm providers, prompts, citations, verify (M10)
│   │   ├── evidence/    # source viewer data, claim-evidence links (M11)
│   │   ├── graph/       # entities, relations, visualisation data (M12)
│   │   ├── synthesis/   # conflicts, reliability, summaries (M13)
│   │   ├── auth/        # users, workspaces, roles (M14)
│   │   ├── chat/        # conversations, streaming endpoints (M15)
│   │   └── evaluation/  # datasets, metrics, cost tracking (M16)
│   └── tests/           # unit/, integration/, e2e/, fixtures/
├── frontend/
│   └── src/
│       ├── app/         # routes (chat, documents, graph, settings)
│       ├── components/
│       ├── lib/api/     # generated OpenAPI TypeScript client
│       └── messages/    # en, ja translation bundles (CF-003)
└── eval/                # labelled en-ja datasets and run reports
```

---

## 9.2 Backend Architecture

| Layer / Tool | Baseline Choice (BP §2) | Purpose |
|---|---|---|
| Runtime | Python 3.12 | Backend API and Celery workers share one codebase |
| Web framework | FastAPI | Typed async REST API, SSE streaming, automatic OpenAPI generation |
| Validation & contracts | Pydantic v2 | Request/response DTOs and inter-module `interfaces.py` schemas |
| ORM | SQLAlchemy 2 (async) | Async DB session management and repositories |
| Migrations | Alembic | Additive versioned migrations with tested downgrades |

### Module Organization & Interface Rule

- Every backend package under `backend/app/<module>/` exposes:
  - `interfaces.py` — typed Pydantic v2 models and service `Protocol` classes (public contract).
  - `service.py` — module service implementation adhering to `interfaces.py`.
- Cross-module imports are allowed **only** against another module's `interfaces.py`, never its internal modules, models, or repositories.
- `import-linter` enforces both the interface-only rule and the one-way DAG dependency rule in CI [BP §1 Rule 2, §3].
- Concrete library versions are pinned in lockfiles during **M1**, not invented in M0 [BP §2].

### Internal Layered Pattern (reconciled with SAD §6.2)

Within each module's boundary: HTTP/API routers → Service layer (`service.py`) → Domain logic → Data access / SQLAlchemy repositories → Infrastructure provider adapters. Business logic must not depend directly on HTTP request objects or specific vendor SDKs [SAD §6.4].

---

## 9.3 Frontend Architecture

| Layer / Tool | Baseline Choice (BP §2) | Notes |
|---|---|---|
| Framework | Next.js 15 *(SAD says 16 — `CF-002`)* | App Router with routes for chat, documents, graph, settings |
| UI Library | React 19 | Component-based UI |
| Language | TypeScript | Strict typing against generated API client |
| Styling | Tailwind CSS | Utility-first styling |
| i18n | `next-intl` (`en`, `ja`) | `src/messages/` bundles *(SRS says EN-only — `CF-003`)* |
| PDF Viewer | PDF.js | Page navigation and exact character-range / bbox highlighting |
| Graph UI | Cytoscape.js | Interactive knowledge graph exploration |
| Streaming | Server-Sent Events (SSE) client | Consumes `retrieval`, `token`, `citation`, `verification`, `done` / `abstain` *(SRS excludes streaming — `CF-004`)* |
| API Client | Generated OpenAPI client (`src/lib/api/`) | Generated from committed `docs/api/openapi.json`; breaking API changes fail frontend build |
| Testing | Vitest + Playwright | Unit/component and end-to-end browser tests in `en` and `ja` |

All authorization is enforced by the backend; the frontend is never an authorization boundary [SRS §3.3; SAD §5.1].

---

## 9.4 Database Architecture

### Engine & Extensions

- **Primary Database:** PostgreSQL 16 *(BP §2, §5; SRS/SAD/DBDD specify PostgreSQL 17 — `CF-001`)*.
- **Extensions:**
  - `vector` (`pgvector`) — dense vector storage and HNSW cosine similarity search (SRS §5.5 requires `>= 0.8` for iterative filtered HNSW scans).
  - `pg_trgm` — trigram GIN index for Japanese text and technical identifiers/partial matching.
  - `pgcrypto` — UUID generation (`gen_random_uuid()`) and crypto helpers [BP §5].
  - `pg_bigm` — listed in BP §2 table for Japanese n-gram search, omitted from BP §5 SQL snippet (`CF-031`).
- **Single-store rationale:** Holding relational metadata, chunks, vectors, full-text indexes, graph tables, and citations inside one PostgreSQL instance removes cross-store synchronization bugs and enables ACID transactions across ingestion and citation creation [BP §2].

### Search Indexes

- **English FTS:** Generated stored column `chunks.fts_en tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED` with GIN index `chunks_fts_en` [BP §5].
- **Japanese / Identifier N-gram:** GIN index `chunks_trgm` on `chunks.text` using `gin_trgm_ops` [BP §5] (`pg_bigm` pending `CF-031`; Sudachi/MeCab morphological tokenization + PostgreSQL `simple` config benchmarked at M8 per `CF-020`).
- **Vector Index:** `chunk_embeddings.embedding vector(1024)` with HNSW cosine index `chunk_emb_hnsw` (`m = 16, ef_construction = 64` baseline) [BP §5]. Exact filtered-scan parameters remain open pending M8 (`OD-004`).
- **Filtering Index:** `chunks_ws_ver` on `(workspace_id, version_id, level)` [BP §5].

### Schema Domains & Ownership (BP §5 — 28 tables; see `CF-009` vs 18 DBDD tables)

| Domain | Owning Module | Tables (BP §5) |
|---|---|---|
| Identity & Tenancy | M14 (`auth`) | `users`, `workspaces`, `workspace_members`, `refresh_tokens` |
| Documents & Versions | M3 (`documents`) | `documents`, `document_versions`, `document_metadata`, `document_permissions` |
| Parsed Content | M4 (`parsing`) | `pages`, `page_elements` |
| Chunks | M5 (`chunking`) | `chunks` (level `0` parent, level `1` child) |
| Embeddings & Jobs | M6 (`indexing`) | `embedding_models`, `chunk_embeddings`, `processing_jobs` |
| Conversations | M15 (`chat`) | `conversations`, `messages` |
| Evidence & Citations | M10 (`generation`), M11 (`evidence`) | `retrieval_traces`, `claims`, `citations` |
| Knowledge Graph | M12 (`graph`) | `entities`, `entity_mentions`, `relations`, `knowledge_claims` |
| Conflicts & Synthesis | M13 (`synthesis`) | `conflicts` |
| Evaluation | M16 (`evaluation`) | `eval_datasets`, `eval_cases`, `eval_runs` |
| Audit | M14 / M17 | `audit_log` |

*Database schema baseline note:* `DBDD` defines 18 tables with several naming/structural differences (e.g., `auth_sessions`, `ingestion_jobs`, `document_chunks`, `answers`, `feedback`, `evaluation_*`, composite FK on `current_version_id`, non-unique checksum index). All differences are logged in `CF-009`–`CF-018`, `CF-029`, `CF-033`, and must be reconciled via an M2 Schema ADR prior to the baseline Alembic migration.

### Workspace Isolation (RLS)

- **Tenant-owned tables** include `workspace_id` and enable PostgreSQL Row-Level Security:
  `ALTER TABLE <table> ENABLE ROW LEVEL SECURITY;` with policy `workspace_id = current_setting('app.workspace_id')::uuid` [BP §5].
- The API sets `app.workspace_id` per request/transaction; workers must set the target `workspace_id` explicitly before querying or writing.
- *Open gap (`CF-018`):* BP §5 omits `workspace_id` on `document_metadata`, `document_permissions`, `eval_datasets`, `eval_cases`, `eval_runs`, and allows NULL on `audit_log`. M2 ADR must finalize RLS coverage for those tables.

### Migration Conventions

- All schema changes via **Alembic** additive migrations (`upgrade` and `downgrade` tested on an empty PostgreSQL database in CI) [BP §1 Rule 3, §4 M2].
- Destructive changes require two-step deprecate-then-drop across releases.
- Zero manual schema edits in production [DBDD §12].

---

## 9.5 Storage and Background Processing

### Object Storage (MinIO / S3-Compatible)

- Stores original uploaded PDFs (and supported formats per `CF-006`), page images, and extracted artifacts [BP §2].
- Workspace-scoped object key pattern (per SAD §10.5): `kizuna/workspaces/{workspace_id}/documents/{document_id}/versions/{version_id}/original.<ext>`.
- Private by default — no public bucket ACLs; source access goes through backend-authorized proxy or short-lived presigned URL (max TTL 60s per SRS §8.11, `CF-035`).
- Large binaries are never stored in PostgreSQL [SAD §4.1].

### Redis 7 & Celery 5

- **Redis 7:** Celery message broker, rate limiting, and short-lived session/coordination data [BP §2]. Not used as primary application DB or persistent raw-document cache [SRS §8.12].
- **Celery 5:** Executes async ingestion stages (`parse`, `chunk`, `embed`, `index`, `graph`), purge tasks, and evaluation jobs [BP §2, §5, §6].
- **Task Contract (BP §6):**
  - Each pipeline task accepts **only** `version_id` and `stage`.
  - Loads inputs from PostgreSQL/MinIO (never passes full document text in Redis payloads — SRS §8.10).
  - Writes outputs in **one database transaction** after re-checking deletion state [SRS §8.3].
  - Updates `processing_jobs` (`queued → running → succeeded | failed | cancelled`, unique on `(version_id, stage, attempt)`).
  - Enqueues the next stage on success.
- **Retry & Recovery:**
  - Failed tasks retry **3 times with exponential backoff**, then mark the job `failed` with error details [BP §6].
  - `POST /api/v1/versions/{id}/reprocess` restarts from the failed stage [BP §6].
  - Supporting recovery mechanism (`CF-035`): Celery Beat periodic sweeper recovers stuck `uploaded`/`queued` jobs caused by enqueue failures [SRS FR-ING-018].

---

## 9.6 AI and Retrieval Architecture

All four model-bearing components sit behind typed **provider interfaces** so replacing any model never touches calling modules [BP §2]. Every provider implementation must pass the shared **contract test suite** [BP §7].

| Provider Interface | Default / Candidate Implementations | Deferred Decision |
|---|---|---|
| **OCR Provider** | Default: Tesseract (`jpn` + `eng`); pluggable for cloud OCR later | `OD-005` |
| **Embedding Provider** | Candidates: `BGE-M3` or `multilingual-e5-large` (1024 dims) | `OD-001` (M8 benchmark) |
| **Reranker Provider** | Candidate: `bge-reranker-v2-m3` (multilingual cross-encoder) | `OD-003` (M8/M9 benchmark) |
| **LLM Provider** | Default: Claude API; pluggable adapter for hosted LLMs | `OD-007` (cost/latency at M16) |

### Hybrid Retrieval, Fusion, Reranking & Context Expansion

1. **Query Understanding (M7):** Detects language (`en`/`ja`), normalizes text, extracts technical terms/identifiers intact, builds expansions, and produces an optional translated variant (`CF-021`).
2. **Dense Vector Search (M8):** Embeds query with active `embedding_models` version; runs pgvector cosine search filtered by `workspace_id`, active/requested `version_id`, and non-deleted status.
3. **Keyword Search (M8):** Runs PostgreSQL FTS (`fts_en`) for English plus `pg_trgm` n-gram matching for Japanese and identifiers (`pg_bigm` pending `CF-031`; Sudachi + `simple` config benchmarked at M8 per `CF-020`).
4. **Reciprocal Rank Fusion (M8):** Fuses dense and keyword ranked lists:
   $$\text{RRF}(d) = \sum_{r \in R} \frac{1}{k + \text{rank}_r(d)}$$
   with provisional smoothing constant $k = 60$ [SAD §8.6] producing the **top 50 candidates** [BP §2].
5. **Cross-Encoder Reranking (M9):** Re-scores the fused top 50 candidates down to the **best 8** [BP §2].
6. **Deduplication & Context Expansion (M9):** Deduplicates redundant chunks and attaches parent section context (`level = 0` via `parent_chunk_id`) within bounded prompt budget.
7. **Confidence Gate (M9):** Evaluates evidence confidence; low-confidence results trigger the abstention path before answer generation.

### Grounded Generation & Claim-Level Citation Verification (M10)

- Prompt explicitly isolates retrieved chunks as **untrusted evidence data** (never executable instructions) [SAD §9.3, §14.2].
- Answer generated in the user's requested language (`en` or `ja`).
- Structured output maps each factual claim (`claims`) to one or more citations (`citations`) referencing supplied evidence chunk IDs, page numbers, and character spans.
- Backend verifier checks every citation against its supplied source chunk and classifies each claim as `supported`, `partial`, or `unsupported`.
- Unanswerable queries return an explicit `abstain` event with reason — never fabricated claims.
- Per-stage latency, `prompt_version`, `model_name`, token counts, and `cost_usd` persist in `retrieval_traces` [BP §5].

---

## 9.7 Evidence and Knowledge

### Claim-Level Evidence & Inspection (M11)

- `retrieval_traces` stores one record per assistant message with `processed_query`, ranked `candidates` (dense rank, keyword rank, RRF score, rerank score), confidence, model/prompt versions, latencies, tokens, and cost [BP §5].
- `citations` stores exact `page_no`, `char_start`, `char_end`, and `support_score`, joined with `pages.text` and `page_elements.bbox` so PDF.js highlights the exact cited span [BP §5, §6].
- Re-indexing creates new chunk IDs and preserves old citation traceability via version linkage instead of silently rewriting history (`CF-034`). Deletion/purge behavior follows `CF-015`.

### Knowledge Graph (M12)

- Stored in PostgreSQL (`entities`, `entity_mentions`, `relations`, `knowledge_claims`) and queried/traversed in memory with **NetworkX** [BP §2, §5].
- `entities.names` stores multilingual aliases (`{"en": "...", "ja": "..."}`) for cross-language entity linkage.
- Every relation references an `evidence_chunk_id`, and every `knowledge_claims` row references a source `chunk_id` plus optional `numeric_value`, `unit`, and `embedding`.
- Graph visualization uses **Cytoscape.js** consuming `GET /api/v1/workspaces/{id}/graph` and `GET /api/v1/entities/{id}`.
- Neo4j is explicitly deferred unless graph scale outgrows Postgres + NetworkX [BP §2].

### Conflicts and Synthesis (M13)

- Compares `knowledge_claims` (semantically and numerically using `numeric_value` + `unit`) to detect `contradiction`, `numeric`, and `scope` conflicts [BP §5].
- Persists conflict records in `conflicts` with `explanation` and workflow `status` (`open`, `confirmed`, `dismissed`).
- Incorporates `document_metadata.reliability_tier` (`1` = peer reviewed … `5` = unverified) when synthesizing summaries [BP §5].
- Conflicting evidence is surfaced transparently alongside sources, never silently collapsed into a single claim [SRS BR-010].

---

## 9.8 Authentication and Security

- **Password hashing:** Argon2id [BP §2] (`CF-026`).
- **Tokens & sessions:** Short-lived JWT access tokens + rotating refresh tokens stored as hashes in `refresh_tokens` and delivered via `HttpOnly` cookies (`Secure` in production, appropriate `SameSite`) [BP §2, §5; SRS §5.1].
- **Authorization:** Backend enforces workspace membership and RBAC (`owner`, `admin`, `editor`/`contributor` per `CF-008`, `viewer`) plus optional per-document `document_permissions` (`CF-017`).
- **Multi-tenant isolation:** Dual enforcement via application-layer checks AND PostgreSQL RLS (`app.workspace_id`) (`CF-011`, `CF-018`).
- **Upload security:** Extension, MIME, size, page-count, and SHA-256 validation before parsing/storage.
- **Prompt injection defense:** Strict untrusted-data framing in generation prompts; backend authorization guarantees unauthorized documents never reach the LLM [SAD §14.2–§14.3].
- **Auditability:** Security-relevant events logged to `audit_log` without secrets or raw document text [BP §5; SRS §6.5].
- **Purge & erasure:** Async deletion removes MinIO objects and derived rows; canary test in M17 verifies zero residue (`CF-015`).

---

## 9.9 Infrastructure and Observability

- **Local orchestration:** Docker Compose with core services: `frontend` (Next.js), `backend` (FastAPI), `worker` (Celery), `postgres` (PostgreSQL + pgvector), `redis` (Redis 7), and `minio` (MinIO) [BP §3; SAD §15.3]. Same container images deploy to cloud environments [BP §1].
- **Reverse proxy & dashboards:** `infra/` includes `nginx` and `grafana` configurations alongside `docker-compose.yml` and `Dockerfiles` [BP §3] (`CF-025`).
- **CI/CD:** GitHub Actions running lint, typecheck, `import-linter` boundary checks, contract tests, unit tests, integration tests against real PostgreSQL + pgvector in Docker, golden-set regression tests, and Playwright E2E [BP §2, §7].
- **Observability:**
  - Structured JSON logs with `request_id` and job IDs (no raw confidential text or secrets).
  - OpenTelemetry tracing across API and worker stages.
  - Prometheus metrics scraped from `GET /metrics`.
  - Grafana dashboards tracking latency, token cost, and error rates [BP §2].
  - Health checks via `GET /health` covering API, DB, Redis, worker, and MinIO [BP §6; SAD §16.4].

---

## 9.10 End-to-End Data Flows

### A. Asynchronous Document Ingestion Flow

Illustrated in [diagrams/document-pipeline.mmd](diagrams/document-pipeline.mmd).

1. **Upload:** Client submits `POST /api/v1/workspaces/{id}/documents`.
2. **Validate:** M3 verifies auth/RBAC, checks file type/MIME/size/page count, computes SHA-256, and checks workspace duplicates (`CF-014`).
3. **Store:** M3 writes original binary to MinIO under workspace-scoped key; creates `documents` (if new) and `document_versions` (`status = 'uploaded'`) in PostgreSQL; enqueues Celery task `(version_id, 'parse')`.
4. **Parse (`stage = 'parse'`):** M4 extracts page text (`pages`), layout/tables/bboxes (`page_elements`), applies Tesseract OCR fallback when scanned, detects page languages, computes quality scores. Writes in one transaction; enqueues `'chunk'`.
5. **Chunk (`stage = 'chunk'`):** M5 cleans text, detects language and heading structure, generates level-0 parent and level-1 child `chunks` with exact character offsets and config version. Writes idempotently; enqueues `'embed'`.
6. **Embed (`stage = 'embed'`):** M6 computes multilingual vectors via pluggable embedding provider linked to active `embedding_models` row. Writes `chunk_embeddings` after re-checking deletion state; enqueues `'index'`.
7. **Index (`stage = 'index'`):** M6 refreshes/verifies HNSW, English FTS (`fts_en`), and Japanese n-gram (`pg_trgm`) indexes, updates `document_versions.status = 'ready'`, evaluates transactional active-version policy (`documents.current_version_id`), and enqueues `'graph'`.
8. **Graph (`stage = 'graph'`):** M12 extracts entities, mentions, relations, and `knowledge_claims` idempotently (and M13 may detect downstream conflicts).

Each step records state in `processing_jobs`, retries 3× with exponential backoff on failure, and supports restart from the failed stage via `POST /api/v1/versions/{id}/reprocess`.

### B. Synchronous Streamed Question-Answering Flow

Illustrated in [diagrams/query-pipeline.mmd](diagrams/query-pipeline.mmd).

1. **Request & Authorize:** Client calls `POST /api/v1/conversations/{id}/messages` over SSE. M14 validates JWT, workspace membership, and sets PostgreSQL `app.workspace_id`.
2. **Query Understanding (M7):** Detects query language (`en`/`ja`), normalizes text, preserves technical terms/identifiers, generates expansions (and optional `translated_variant` per `CF-021`).
3. **Hybrid Retrieval (M8):** Executes dense pgvector cosine search and lexical search (English FTS + Japanese n-gram) filtered by `workspace_id`, active/requested `version_id`, and non-deleted status; fuses with RRF ($k=60$ provisional) to top 50 candidates.
4. **Reranking & Context Expansion (M9):** Reranks top 50 → best 8 with multilingual cross-encoder, deduplicates, expands parent section context, computes confidence score.
5. **Sufficiency Check:** If confidence is insufficient, emits SSE `abstain` event with reason, persists abstained message + `retrieval_traces`, and finishes without generating tokens.
6. **Grounded Generation (M10):** Streams/generates answer in requested language via pluggable LLM provider with untrusted-evidence prompt framing; emits `retrieval` summary, `token` chunks, and `citation` events (`CF-004`).
7. **Claim-Level Citation Verification (M10/M11):** Verifies each claim against its cited chunk span, classifies as `supported`/`partial`/`unsupported`, emits `verification` events, persists `claims`, `citations`, and `retrieval_traces` (model, prompt version, latencies, tokens, cost).
8. **Complete:** Emits SSE `done` event with token and cost totals.
