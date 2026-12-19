# KIZUNA — Module Specifications (M0–M17)

**Document ID:** KIZUNA-MODS-M0  
**Version:** 1.0 (M0 Baseline Draft)  
**Status:** Draft — Pending Project Owner Approval  
**Primary Authoritative Source:** `Kizuna technical blueprint.pdf` (BP §1, §3, §4, §5, §6, §7)  
**Supporting References:** `KIZUNA SRS 1.2.docx` [SRS], `KIZUNA SAD.docx` [SAD], `KIZUNA Database Design.docx` [DBDD]

---

## Global Module Contract Rules

1. **Interface Convention (BP §3):** Every backend module package under `backend/app/<module>/` exposes:
   - `interfaces.py` — typed Pydantic v2 DTOs and `typing.Protocol` service contracts.
   - `service.py` — concrete service implementation.
2. **Import Boundary:** Cross-module communication imports **only** the target module's `interfaces.py`, never its internal files, ORM models, or repository classes. Enforced in CI via `import-linter`.
3. **One-Way Dependencies (BP §1 Rule 2, §4):** Modules may depend only on lower-numbered modules listed in their Dependencies field (see [diagrams/module-dependencies.mmd](diagrams/module-dependencies.mmd)).
4. **No Speculative Internals:** Where BP leaves internal algorithms or provider models open (e.g., M8 embedder, Sudachi), the specification preserves pluggable interfaces without inventing concrete implementation details.
5. **Parallelizable Branches (BP §4):** After M2 is stable, **M7**, **M12** (after M5), and **M14** depend only on early modules and can proceed in parallel with the main chain.

> **Note on Dependency Graph Precision:** BP §4 lists logical build/contract dependencies (`M2` owns schema; `M3–M16` consume `core` and `db` directly). Notice one subtle schema-order detail in BP §5: `documents.created_by` and `workspace_members` reference `users` and `workspaces`, which M2 creates as DDL tables before M14 implements auth/workspace business services. This is valid one-way dependency: M2 defines schema, M3/M14 implement domain services against it.

---

## M0 — Specification and Architecture

1. **Module ID & Name:** `M0` — Specification and Architecture.
2. **Purpose:** Establish the frozen requirements, architecture, module contracts, API skeleton, ADR governance, traceability, and acceptance gates before code begins.
3. **Responsibilities:** Reconcile source documents, log conflicts, define 18 module contracts, produce OpenAPI skeleton and Mermaid diagrams.
4. **Functional Scope:** `README.md`, `docs/srs.md`, `docs/architecture.md`, `docs/module-specifications.md`, `docs/requirements-traceability.md`, `docs/acceptance-criteria.md`, `docs/source-conflicts.md`, `docs/api/*`, `docs/adr/*`, `docs/diagrams/*`.
5. **Explicit Exclusions:** Zero application code, DB models, Alembic migrations, Docker config, or dependency installation.
6. **Inputs:** Four source documents (`BP`, `SRS`, `SAD`, `DBDD`).
7. **Outputs:** Complete M0 documentation package (`docs/`).
8. **Public Interfaces:** Written specifications, OpenAPI skeleton, ADR-0001.
9. **Dependencies:** None.
10. **Data Ownership:** `docs/` directory.
11. **Error Handling:** Source conflicts, unreadable inputs, or gaps recorded explicitly in `source-conflicts.md` (never silently guessed).
12. **Security Responsibilities:** Define security, RLS, RBAC, prompt-injection, privacy, and purge requirements prior to implementation.
13. **Internal Components:** N/A (documentation module).
14. **Unit Testing Requirements:** N/A (replaced by programmatic validation of OpenAPI JSON, requirement IDs, traceability completeness, links, and Mermaid syntax).
15. **Integration Testing Requirements:** Cross-document consistency check against all 4 source documents.
16. **Acceptance Criteria:** SRS reviewed and frozen; every requirement has unique ID, source, module, and test idea; conflicts logged; all deliverables validated [BP §4 M0].
17. **Contract Dependencies:** None.

---

## M1 — Application Foundation

1. **Module ID & Name:** `M1` — Application Foundation (`backend/app/core/`, `frontend/` shell, `infra/`).
2. **Purpose:** Deliver the runnable modular-monolith skeleton, local Docker Compose environment, configuration, structured logging, error envelope, and CI checks.
3. **Responsibilities:** Environment-typed config loading, FastAPI app factory, Next.js 15 shell, structured JSON logging with `request_id`, OpenTelemetry wiring, Prometheus `/metrics`, `/health` checks, unified error handler, async DB session helper, CI pipeline (`lint`, typecheck, `import-linter`).
4. **Functional Scope:** FR-067, FR-068, NFR-001, NFR-002, NFR-009, NFR-011, NFR-012, API-001, API-002, API-003.
5. **Explicit Exclusions:** Business domain tables/migrations (M2), authentication flows (M14), document processing (M3–M6), UI feature pages (M15).
6. **Inputs:** Environment variables (`.env`), Docker Compose config, M0 specification.
7. **Outputs:** Running API + web app + Postgres + Redis + MinIO containers; `GET /health`, `GET /metrics`; generated `openapi.json` pipeline.
8. **Public Interfaces:** `core/interfaces.py` (config settings, error envelope schema, `RequestContext`, logger protocol, DB session dependency).
9. **Dependencies:** M0.
10. **Data Ownership:** None (stateless runtime foundation).
11. **Error Handling:** Global exception handlers emit `{"error": {"code", "message", "request_id"}}` without leaking stack traces or secrets.
12. **Security Responsibilities:** Secret-free `.env.example`, secret scanning in CI, safe log redaction, security headers baseline, non-root container posture where supported.
13. **Internal Components:** `config.py`, `logging.py`, `errors.py`, `security.py` (shared primitives), `db_session.py`, `telemetry.py`, `health.py`.
14. **Unit Testing Requirements:** Config validation, error envelope formatting, log redaction of secret fields, `request_id` propagation.
15. **Integration Testing Requirements:** `docker compose up` starts all services cleanly; `/health` reports live/ready; stopping DB flips readiness unhealthy; `import-linter` rejects forced cycle.
16. **Acceptance Criteria:** `docker compose up` starts all services; health endpoint green; lint, type checks, and `import-linter` pass in CI [BP §4 M1].
17. **Contract Dependencies:** M0 (`api-conventions.md`, `openapi.json`, `architecture.md`).

---

## M2 — Database

1. **Module ID & Name:** `M2` — Database (`backend/app/db/`).
2. **Purpose:** Establish the single PostgreSQL (+ pgvector) schema, SQLAlchemy 2 async ORM models, Alembic baseline migration, indexes, and Row-Level Security (RLS) tenant isolation.
3. **Responsibilities:** Extensions (`vector`, `pg_trgm`, `pgcrypto`; `pg_bigm` pending `CF-031`), all schema tables reconciled via M2 Schema ADR (`CF-009`–`CF-018`), FTS/trigram/HNSW indexes, RLS policies (`workspace_id = current_setting('app.workspace_id')::uuid`), additive migration conventions.
4. **Functional Scope:** DATA-001 through DATA-008, SEC-003.
5. **Explicit Exclusions:** Domain workflows, API endpoints, seeding business users (beyond test fixtures), changing model dimensions without ADR.
6. **Inputs:** Reconciled M2 Schema ADR resolving `CF-001`, `CF-008`–`CF-018`, `CF-029`, `CF-031`, `CF-033`, `CF-034`.
7. **Outputs:** SQLAlchemy models, Alembic baseline migration (with tested `downgrade`), RLS policies, DB fixtures.
8. **Public Interfaces:** `db/interfaces.py` (unit-of-work / session factory accepting `workspace_id` context, base repository protocol, schema enums).
9. **Dependencies:** M1.
10. **Data Ownership:** Schema DDL and Alembic migration history for all platform tables.
11. **Error Handling:** Typed DB exception mapping (unique violation, FK violation, missing `app.workspace_id` RLS setting fails closed).
12. **Security Responsibilities:** Enforce RLS on all tenant tables; UUID PKs; least-privilege DB role; prevent cross-tenant reads even when app query omits explicit `WHERE workspace_id = ...`.
13. **Internal Components:** `models/`, `alembic/versions/`, `rls.py`, `session.py`, `enums.py`.
14. **Unit Testing Requirements:** Enum validation, model constraint metadata checks, naming convention checks.
15. **Integration Testing Requirements:** Real PostgreSQL + pgvector container: `upgrade head` → `downgrade base` → `upgrade head`; HNSW/GIN index creation check; Workspace A vs Workspace B RLS isolation test (must return zero rows across tenants).
16. **Acceptance Criteria:** Migrations apply and roll back cleanly on an empty database; isolation test proves workspace A cannot read workspace B [BP §4 M2].
17. **Contract Dependencies:** M1 (`core/interfaces.py` DB settings & session lifecycle).

---

## M3 — Document Management

1. **Module ID & Name:** `M3` — Document Management (`backend/app/documents/`).
2. **Purpose:** Manage logical documents, immutable version chains, upload validation, workspace-scoped SHA-256 duplicate detection, MinIO object storage, source access control, and controlled deletion/purging.
3. **Responsibilities:** Upload endpoint, type/MIME/size/page-count/SHA-256 validation, MinIO storage adapter, version creation & active-version policy (`CF-013`), rollback/manual activation (`CF-023`), metadata & permissions, deletion/purge orchestration (`CF-015`), enqueueing ingestion jobs.
4. **Functional Scope:** FR-008–FR-018, DATA-009, SEC-006, SEC-007, SEC-009.
5. **Explicit Exclusions:** PDF parsing/OCR (M4), chunking (M5), embeddings/indexing (M6), UI pages (M15).
6. **Inputs:** Multipart file uploads, workspace/user context, version labels, activation/delete requests.
7. **Outputs:** `documents`, `document_versions`, `document_metadata`, `document_permissions` rows; MinIO objects; queued ingestion trigger.
8. **Public Interfaces:** `documents/interfaces.py` (`DocumentService` protocol, `DocumentDTO`, `DocumentVersionDTO`, `StorageClient` protocol, `DeletionStatus`).
9. **Dependencies:** M2 (and `core`; authorization hook aligned with M14 interface when integrated).
10. **Data Ownership:** `documents`, `document_versions`, `document_metadata`, `document_permissions`, and workspace MinIO object prefixes.
11. **Error Handling:** Reject unsupported extensions, MIME mismatches, oversized files (>50 MB / >500 pages pending `CF-006`), duplicate active/ready checksums (`CF-014`), invalid state transitions, compensating MinIO cleanup on DB failure.
12. **Security Responsibilities:** Private MinIO buckets (no public ACLs), backend-gated downloads (max 60s presigned TTL if used — `CF-035`), immediate retrieval exclusion on delete, validate magic bytes before storage/parsing.
13. **Internal Components:** `router.py`, `service.py`, `repository.py`, `storage.py` (MinIO/S3 adapter), `validators.py`, `versioning.py`, `purge.py`.
14. **Unit Testing Requirements:** Checksum computation, validation rules, object key generation, active-version state transition matrix (concurrent race logic).
15. **Integration Testing Requirements:** Real Postgres + MinIO: upload valid PDF/duplicates across workspaces, sequential version chain, concurrent v2/v3 activation rule, soft delete + full purge removes object and derived rows.
16. **Acceptance Criteria:** Duplicate hash detected; version chain correct; purge removes file and every derived row [BP §4 M3].
17. **Contract Dependencies:** M2 (`db/interfaces.py`).

---

## M4 — Document Parsing

1. **Module ID & Name:** `M4` — Document Parsing (`backend/app/parsing/`).
2. **Purpose:** Extract canonical text, page structure, layout blocks, tables, figures, bounding boxes, language tags, and quality scores from uploaded documents.
3. **Responsibilities:** PyMuPDF native PDF extraction, Docling layout/table extraction (`CF-007`), pluggable OCR provider (default: Tesseract `jpn` + `eng`), optional Markdown/TXT/HTML extractors (`CF-006`), per-page language detection, extraction quality scoring, exact character offset preservation.
4. **Functional Scope:** FR-019–FR-023.
5. **Explicit Exclusions:** Chunk splitting (M5), embeddings (M6), MinIO upload API (M3), Celery task scheduling ownership (M6).
6. **Inputs:** Document binary stream from M3 storage interface + `version_id` and format metadata.
7. **Outputs:** `ParsedDocument` (`pages`, `page_elements` with `bbox` and structured `content` JSONB, `extraction_method`, `language`, `quality_score`, warnings).
8. **Public Interfaces:** `parsing/interfaces.py` (`ParserService` protocol, `OCRProvider` protocol, `ParsedDocument`, `ParsedPage`, `ParsedElement`).
9. **Dependencies:** M3.
10. **Data Ownership:** `pages`, `page_elements`.
11. **Error Handling:** Corrupt/encrypted PDF returns typed parse error; low-quality scan triggers OCR fallback and records warning/low `quality_score`; unsupported format rejected cleanly.
12. **Security Responsibilities:** Treat uploaded document bytes as untrusted parser input; enforce page/time/memory bounds against PDF bombs.
13. **Internal Components:** `extractors/pymupdf.py`, `extractors/docling.py`, `ocr/base.py`, `ocr/tesseract.py`, `language.py`, `quality.py`, `service.py`.
14. **Unit Testing Requirements:** Offset slicing round-trip invariants (property tests with Hypothesis), bounding-box normalization, table structure serialization.
15. **Integration Testing Requirements:** Parse English PDF, Japanese PDF, scanned Japanese PDF (OCR), and multi-table PDF; OCR provider contract test; round-trip offset verification.
16. **Acceptance Criteria:** Page and character offsets round-trip: text sliced by offset equals extracted text on sample set [BP §4 M4].
17. **Contract Dependencies:** M3 (`documents/interfaces.py` to fetch binary & metadata).

---

## M5 — Chunking

1. **Module ID & Name:** `M5` — Chunking (`backend/app/chunking/`).
2. **Purpose:** Transform `ParsedDocument` into clean, structure-aware, hierarchical parent-child chunks with exact source ranges and language metadata.
3. **Responsibilities:** Text cleaning/normalization (preserving offsets per `CF-012`), language tagging (`en`/`ja`), heading-path construction, parent (`level=0`, section) and child (`level=1`, retrieval unit) chunking, token counting, chunking configuration versioning, idempotent storage.
4. **Functional Scope:** FR-024–FR-026.
5. **Explicit Exclusions:** PDF parsing (M4), embedding generation (M6), query tokenization (M7).
6. **Inputs:** `ParsedDocument` / `pages` and `page_elements` from M4.
7. **Outputs:** Persisted `chunks` rows (`level`, `seq`, `parent_chunk_id`, `page_start`, `page_end`, `char_start`, `char_end`, `heading_path`, `language`, `text`, `token_count`).
8. **Public Interfaces:** `chunking/interfaces.py` (`ChunkingService` protocol, `ChunkDTO`, `ChunkingConfig`).
9. **Dependencies:** M4.
10. **Data Ownership:** `chunks` (text/structure columns; index columns updated/refreshed by M6).
11. **Error Handling:** Reject invalid/negative offsets or broken parent references; transaction rollback on partial chunk write.
12. **Security Responsibilities:** Preserve untrusted document text safely without executing markup or embedded directives.
13. **Internal Components:** `cleaning.py`, `structure.py`, `language.py`, `chunkers.py`, `service.py`.
14. **Unit Testing Requirements:** Pure boundary tests (page breaks, CJK text, tables, heading transitions, Hypothesis offset invariants), token count bounds, idempotency on repeated runs.
15. **Integration Testing Requirements:** Chunk real M4 outputs (en & ja); verify every child maps to valid parent and exact source span; re-run produces identical rows.
16. **Acceptance Criteria:** No chunk crosses a page-offset error; every chunk maps back to a source range; parent-child links complete [BP §4 M5].
17. **Contract Dependencies:** M4 (`parsing/interfaces.py`).

---

## M6 — Indexing and Background Processing

1. **Module ID & Name:** `M6` — Indexing (`backend/app/indexing/`).
2. **Purpose:** Orchestrate asynchronous Celery pipeline stages, generate versioned multilingual embeddings, maintain pgvector HNSW and lexical indexes, and guarantee crash-safe retries and recovery.
3. **Responsibilities:** Celery task wrappers (`parse`, `chunk`, `embed`, `index`, `graph`), `processing_jobs` state tracking, pluggable `EmbeddingProvider`, `embedding_models` version tracking, HNSW + FTS + trigram index upkeep, 3× exponential backoff retry, `POST /versions/{id}/reprocess`, crash recovery, worker deletion-state re-check, optional Celery Beat sweeper (`CF-035`).
4. **Functional Scope:** FR-027–FR-033, NFR-006, DATA-005.
5. **Explicit Exclusions:** Chunk boundary logic (M5), search query execution (M8), final embedding model selection (open until M8 benchmark — `OD-001`).
6. **Inputs:** `(version_id, stage)` Celery task arguments; `chunks` from M5.
7. **Outputs:** `chunk_embeddings`, `embedding_models`, `processing_jobs`, ready document version status, index readiness.
8. **Public Interfaces:** `indexing/interfaces.py` (`IndexingService` protocol, `EmbeddingProvider` protocol, `JobStatusDTO`, `ReprocessRequest`).
9. **Dependencies:** M5 (calls M4, M5, and triggers M12 stage via contract).
10. **Data Ownership:** `embedding_models`, `chunk_embeddings`, `processing_jobs`.
11. **Error Handling:** 3× exponential backoff retries → `failed` status with error message; `reprocess` resumes from failed stage; abort commit if target version enters deletion.
12. **Security Responsibilities:** Task payloads contain IDs/metadata only (never full document text — SRS §8.10); set RLS `workspace_id` inside every worker task; re-check deletion state before committing.
13. **Internal Components:** `tasks.py`, `embeddings/base.py`, `embeddings/<providers>.py`, `indexes.py`, `recovery.py`, `service.py`.
14. **Unit Testing Requirements:** Exponential backoff configuration, state machine transitions, idempotency keys, deletion-check guard.
15. **Integration Testing Requirements:** Embedding provider contract test; real Postgres + Redis + Celery worker: kill worker mid-job and restart → zero partial/duplicate chunks; model-version mismatch prevented.
16. **Acceptance Criteria:** Killing a worker mid-job and restarting leaves no partial or duplicate chunks; version sync verified [BP §4 M6].
17. **Contract Dependencies:** M3 (`documents/interfaces.py`), M4 (`parsing/interfaces.py`), M5 (`chunking/interfaces.py`).

---

## M7 — Query Understanding

1. **Module ID & Name:** `M7` — Query Understanding (`backend/app/query/`).
2. **Purpose:** Normalize and analyze incoming English and Japanese user queries while preserving technical terms and identifiers intact.
3. **Responsibilities:** Language detection (`en`/`ja`), Unicode/whitespace normalization, identifier/technical-term extraction, query expansion, optional Japanese morphological tokenization matching ingestion config (`CF-020`), optional translated variant (`CF-021`).
4. **Functional Scope:** FR-034–FR-036.
5. **Explicit Exclusions:** Database vector/keyword retrieval (M8), reranking (M9), LLM answer generation (M10).
6. **Inputs:** Raw user query string, optional language hint / feature flags.
7. **Outputs:** `ProcessedQuery` (detected `language`, `normalized_text`, `terms`, `expansions`, optional `translated_variant`).
8. **Public Interfaces:** `query/interfaces.py` (`QueryService` protocol, `ProcessedQuery`).
9. **Dependencies:** M2 (stateless logic using shared config/enums; parallelizable once M2 is stable).
10. **Data Ownership:** None (stateless query processor).
11. **Error Handling:** Empty/oversized queries return validation error (`422`); mixed-language or ambiguous queries degrade gracefully without failing.
12. **Security Responsibilities:** Sanitize control characters; enforce max query length; never pass raw query directly into unsafe SQL strings.
13. **Internal Components:** `language.py`, `normalizer.py`, `terms.py`, `expansion.py`, `tokenizer.py` (optional/spike-gated), `service.py`.
14. **Unit Testing Requirements:** Japanese/English/mixed detection, identifier preservation (API names, error codes, version strings), Unicode NFKC normalization edge cases.
15. **Integration Testing Requirements:** Parity check ensuring query tokenizer matches ingestion tokenizer when morphological analyzer is enabled (`CF-020`).
16. **Acceptance Criteria:** Japanese and English test queries detected correctly; technical terms kept intact [BP §4 M7].
17. **Contract Dependencies:** M2 (`db/interfaces.py` enums/config).

---

## M8 — Hybrid Retrieval

1. **Module ID & Name:** `M8` — Hybrid Retrieval (`backend/app/retrieval/`).
2. **Purpose:** Execute workspace- and version-scoped dense semantic and lexical keyword retrieval and fuse candidates via Reciprocal Rank Fusion (RRF).
3. **Responsibilities:** Dense vector search (pgvector cosine over active `embedding_models`), keyword search (PostgreSQL FTS `fts_en` + `pg_trgm`; `pg_bigm` / Sudachi benchmarked here per `CF-020`, `CF-031`), RRF fusion (default top 50, provisional $k=60$), workspace/version/deletion filtering, `POST /workspaces/{id}/search` endpoint, embedding model benchmark (`OD-001`).
4. **Functional Scope:** FR-037–FR-040, NFR-003 (provisional).
5. **Explicit Exclusions:** Cross-encoder reranking & confidence abstention (M9), LLM generation (M10).
6. **Inputs:** `ProcessedQuery` (M7), `workspace_id`, optional explicit `version_ids`, top-K & retrieval config.
7. **Outputs:** Ranked candidate list (`chunk_id`, `version_id`, `dense_rank`, `keyword_rank`, `rrf_score`, `retrieval_config_version`).
8. **Public Interfaces:** `retrieval/interfaces.py` (`RetrievalService` protocol, `RetrievalRequest`, `RetrievalCandidate`, `RetrievalResult`).
9. **Dependencies:** M6, M7.
10. **Data Ownership:** Read-only over `chunks`, `chunk_embeddings`, `embedding_models`, `documents`, `document_versions` (owned by M3/M5/M6).
11. **Error Handling:** Missing active embedding model or invalid version filter yields typed error; empty workspace returns empty candidate list cleanly.
12. **Security Responsibilities:** Mandatory `workspace_id` + RLS + active-version + non-deleted filters inside SQL query; zero unauthorized chunks may ever leave M8.
13. **Internal Components:** `dense.py`, `keyword.py`, `rrf.py`, `filters.py`, `service.py`, `router.py`.
14. **Unit Testing Requirements:** Pure RRF math, tie-breaking, score normalization, filter construction logic.
15. **Integration Testing Requirements:** Real Postgres + pgvector: cross-language en↔ja Recall@5 and MRR measured on labelled set; workspace A/B leakage test; deleted/inactive version exclusion test; explicit version pin test; ≥2 embedding models benchmarked (`OD-001`).
16. **Acceptance Criteria:** Recall@5 and MRR measured on the labelled set; no result ever leaks across workspaces [BP §4 M8].
17. **Contract Dependencies:** M6 (`indexing/interfaces.py` embedder & active model), M7 (`query/interfaces.py` `ProcessedQuery`).

---

## M9 — Reranking and Context Expansion

1. **Module ID & Name:** `M9` — Reranking (`backend/app/ranking/`).
2. **Purpose:** Refine fused candidates using a multilingual cross-encoder reranker, deduplicate, expand parent context, and gate low-confidence evidence for abstention.
3. **Responsibilities:** Pluggable `RerankerProvider` (candidate: `bge-reranker-v2-m3`), re-score fused top 50 → best 8, duplicate/overlap removal, level-0 parent chunk context expansion, confidence scoring & abstention signal.
4. **Functional Scope:** FR-041–FR-043.
5. **Explicit Exclusions:** Initial dense/keyword retrieval (M8), LLM prompting & citation verification (M10).
6. **Inputs:** Query string + ranked `RetrievalCandidate` list (M8).
7. **Outputs:** `RankedContextSet` (reranked/deduplicated chunks, expanded parent context, per-candidate rerank scores, overall `confidence`, `should_abstain` flag).
8. **Public Interfaces:** `ranking/interfaces.py` (`RankingService` protocol, `RerankerProvider` protocol, `RankedContextSet`, `ContextChunk`).
9. **Dependencies:** M8.
10. **Data Ownership:** Read-only access to parent chunks via chunk/DB interface.
11. **Error Handling:** Reranker timeout/failure emits controlled error (or explicitly configured fallback per ADR — never silently hides failure); empty candidate set signals abstention.
12. **Security Responsibilities:** Preserve `workspace_id` and `version_id` lineage on all expanded parent chunks; never expand across deleted or unauthorized versions.
13. **Internal Components:** `reranker/base.py`, `reranker/<providers>.py`, `dedup.py`, `context_expansion.py`, `confidence.py`, `service.py`.
14. **Unit Testing Requirements:** Deduplication logic, parent-context budget enforcement, confidence threshold gating.
15. **Integration Testing Requirements:** Reranker provider contract test; compare reranked MRR against M8 baseline on same labelled set; verify low-confidence queries trigger abstention flag.
16. **Acceptance Criteria:** Reranked MRR beats the M8 baseline on the same set; low-confidence path triggers abstention [BP §4 M9].
17. **Contract Dependencies:** M8 (`retrieval/interfaces.py`).

---

## M10 — Grounded Generation

1. **Module ID & Name:** `M10` — Grounded Generation (`backend/app/generation/`).
2. **Purpose:** Generate multilingual answers strictly from reranked evidence with claim-level citations, verify every claim against its source chunk, or abstain explicitly.
3. **Responsibilities:** Pluggable `LLMProvider` (default: Claude API), versioned prompts (untrusted-data framing), `en`/`ja` response generation, claim extraction, citation binding (`page_no`, `char_start`, `char_end`, `support_score`), claim verification (`supported`/`partial`/`unsupported`), abstention handling, token/latency/cost tracking in `retrieval_traces`.
4. **Functional Scope:** FR-044–FR-048, SEC-004.
5. **Explicit Exclusions:** Retrieval/reranking (M8/M9), PDF highlight API (M11), SSE chat session management (M15).
6. **Inputs:** User query, requested answer language (`en`/`ja`), `RankedContextSet` (M9).
7. **Outputs:** `GeneratedAnswer` (text/stream tokens, `abstained` + reason, verified `claims`, `citations`, `retrieval_trace` metadata, token/cost totals).
8. **Public Interfaces:** `generation/interfaces.py` (`GenerationService` protocol, `LLMProvider` protocol, `ClaimDTO`, `CitationDTO`, `VerificationResult`, `GeneratedAnswer`).
9. **Dependencies:** M9.
10. **Data Ownership:** `claims`, `citations`, `retrieval_traces` (written per answer; read by M11).
11. **Error Handling:** LLM timeouts/rate limits/schema violations return typed generation failure distinct from `abstained`; fabricated/unsupplied citation IDs are rejected before finalizing.
12. **Security Responsibilities:** Treat all evidence text strictly as untrusted data; system prompts reject embedded instructions; send only authorized workspace evidence to external LLM; never log raw evidence or API keys.
13. **Internal Components:** `llm/base.py`, `llm/claude.py`, `prompts/` (versioned), `citations.py`, `verifier.py`, `cost.py`, `service.py`.
14. **Unit Testing Requirements:** Structured output schema validation, citation-ID allowlist enforcement, prompt version stamping, cost calculation, abstention vs failure separation.
15. **Integration Testing Requirements:** LLM provider contract test; verify every cited claim passes verification against its chunk; unanswerable queries abstain; `en` and `ja` outputs verified; prompt-injection fixture does not leak secrets or override rules.
16. **Acceptance Criteria:** Every cited claim passes verification against its chunk; unanswerable questions abstain; en and ja answers both work [BP §4 M10].
17. **Contract Dependencies:** M9 (`ranking/interfaces.py`).

---

## M11 — Evidence Inspection

1. **Module ID & Name:** `M11` — Evidence Inspection (`backend/app/evidence/`).
2. **Purpose:** Serve exact citation-to-source highlight data, page geometry, and full retrieval traces for transparent verification in the UI.
3. **Responsibilities:** `GET /messages/{id}/citations`, `GET /messages/{id}/trace`, joining citations with `pages` and `page_elements` bounding boxes, enforcing lifecycle/tombstone checks for deleted/purged sources (`CF-015`).
4. **Functional Scope:** FR-049–FR-051.
5. **Explicit Exclusions:** Answer generation (M10), PDF.js rendering component (M15).
6. **Inputs:** `message_id`, authenticated workspace/user context.
7. **Outputs:** Highlight payloads (`chunk_id`, `page_no`, `char_start`, `char_end`, `bbox`, `support_score`, staleness/tombstone state) and `retrieval_traces` payload.
8. **Public Interfaces:** `evidence/interfaces.py` (`EvidenceService` protocol, `CitationHighlightDTO`, `RetrievalTraceDTO`).
9. **Dependencies:** M10.
10. **Data Ownership:** Read-only view service over `claims`, `citations`, `retrieval_traces`, `pages`, `page_elements`.
11. **Error Handling:** Missing/unauthorized message returns 404/403; purged citation returns tombstone metadata without source text.
12. **Security Responsibilities:** Verify workspace authorization before exposing trace/citation details; never serve text from deleted/purged sources.
13. **Internal Components:** `service.py`, `router.py`, `highlights.py`.
14. **Unit Testing Requirements:** Span-to-bbox intersection/mapping logic, tombstone payload redaction.
15. **Integration Testing Requirements:** Click-through API test verifying returned `page_no`/`char_start`/`char_end` slices canonical `pages.text` to exact quoted text; cross-workspace denial test.
16. **Acceptance Criteria:** Clicking a citation highlights the exact page and character range [BP §4 M11].
17. **Contract Dependencies:** M10 (`generation/interfaces.py`).

---

## M12 — Knowledge Graph

1. **Module ID & Name:** `M12` — Knowledge Graph (`backend/app/graph/`).
2. **Purpose:** Extract multilingual entities, mentions, relations, and document-level claims from chunks into PostgreSQL tables with NetworkX in-memory traversal and graph query APIs.
3. **Responsibilities:** Entity extraction & canonicalization (`names` JSONB for `en`/`ja`), `entity_mentions` linking, evidence-backed `relations`, `knowledge_claims` extraction (with optional `numeric_value`, `unit`, `embedding`), NetworkX traversal, `GET /workspaces/{id}/graph`, `GET /entities/{id}`, idempotent rebuild.
4. **Functional Scope:** FR-052–FR-054.
5. **Explicit Exclusions:** Conflict scoring & reliability synthesis (M13), Cytoscape.js frontend rendering (M15), Neo4j (deferred `OD-006`).
6. **Inputs:** `chunks` (M5), workspace context, graph stage trigger from M6.
7. **Outputs:** `entities`, `entity_mentions`, `relations`, `knowledge_claims` rows; workspace subgraph and entity neighbourhood JSON.
8. **Public Interfaces:** `graph/interfaces.py` (`GraphService` protocol, `EntityDTO`, `RelationDTO`, `KnowledgeClaimDTO`, `GraphSubgraphDTO`).
9. **Dependencies:** M5 (parallelizable with M6–M11 once M5 is ready).
10. **Data Ownership:** `entities`, `entity_mentions`, `relations`, `knowledge_claims`.
11. **Error Handling:** Extraction failure marks `graph` stage job failed without breaking core search readiness (`ready` RAG path); bounded subgraph query limits prevent runaway memory use.
12. **Security Responsibilities:** Strict `workspace_id` isolation on all entity/relation/claim queries and NetworkX graph caches (no cross-tenant graphs in memory).
13. **Internal Components:** `extractor.py`, `canonicalize.py`, `network.py` (NetworkX), `service.py`, `router.py`.
14. **Unit Testing Requirements:** Entity canonicalization (`en`/`ja`), numeric/unit parsing, idempotent upsert keys, NetworkX neighbourhood bounds.
15. **Integration Testing Requirements:** Run graph extraction twice on same version → zero duplicates; spot-check extraction precision on labelled sample; workspace isolation test.
16. **Acceptance Criteria:** Extraction precision spot-checked on a labelled sample; graph rebuilds idempotently [BP §4 M12].
17. **Contract Dependencies:** M5 (`chunking/interfaces.py`).

---

## M13 — Conflicts and Synthesis

1. **Module ID & Name:** `M13` — Conflicts and Synthesis (`backend/app/synthesis/`).
2. **Purpose:** Identify contradictions, numeric disagreements, and scope differences across document claims, apply source reliability tiers, and produce conflict summaries.
3. **Responsibilities:** Claim comparison (semantic + numeric/unit), conflict classification (`contradiction`, `numeric`, `scope`), `conflicts` status management (`open`, `confirmed`, `dismissed`), reliability-tier weighting (`document_metadata.reliability_tier` 1–5), synthesis summaries, `GET /workspaces/{id}/conflicts`.
4. **Functional Scope:** FR-055–FR-057.
5. **Explicit Exclusions:** Entity/claim extraction (M12), frontend visualization (M15).
6. **Inputs:** `knowledge_claims` and entities (M12), contextual evidence (M9), `document_metadata.reliability_tier`.
7. **Outputs:** `conflicts` records, numeric comparisons, reliability-annotated summaries.
8. **Public Interfaces:** `synthesis/interfaces.py` (`SynthesisService` protocol, `ConflictDTO`, `NumericComparisonDTO`, `ConflictSummaryDTO`).
9. **Dependencies:** M12, M9.
10. **Data Ownership:** `conflicts`.
11. **Error Handling:** Incompatible units or ambiguous numeric values flagged explicitly rather than coerced incorrectly.
12. **Security Responsibilities:** Workspace-isolated comparisons; never compare claims across tenant workspaces.
13. **Internal Components:** `numeric.py`, `detector.py`, `reliability.py`, `summarizer.py`, `service.py`, `router.py`.
14. **Unit Testing Requirements:** Numeric/unit comparison edge cases, reliability-tier ordering, conflict status transitions.
15. **Integration Testing Requirements:** Seed contradictory and numerically conflicting documents → flagged accurately; measure false-positive rate; workspace isolation test.
16. **Acceptance Criteria:** Seeded contradictory documents are flagged; false-positive rate measured [BP §4 M13].
17. **Contract Dependencies:** M12 (`graph/interfaces.py`), M9 (`ranking/interfaces.py`).

---

## M14 — Authentication and Workspaces

1. **Module ID & Name:** `M14` — Authentication and Workspaces (`backend/app/auth/`).
2. **Purpose:** Provide secure user registration/login, rotating refresh sessions, workspace lifecycle, membership roles, and centralized backend permission checks.
3. **Responsibilities:** Argon2id hashing (`CF-026`), JWT access tokens, rotating hashed `refresh_tokens` in HttpOnly cookies, `/auth/*` endpoints, `/workspaces` & `/workspaces/{id}/members` endpoints, role matrix enforcement (`CF-008`), ownership transfer & account deactivation (supporting SRS), `audit_log` recording.
4. **Functional Scope:** FR-001–FR-007, SEC-001, SEC-002, SEC-003, SEC-010.
5. **Explicit Exclusions:** Email verification/invitations/password-reset emails (SRS §2.2), billing/SSO, frontend auth pages (M15).
6. **Inputs:** Registration/login credentials, refresh cookies, workspace/member management requests.
7. **Outputs:** `users`, `workspaces`, `workspace_members`, `refresh_tokens`, `audit_log` rows; JWT + HttpOnly cookies; authorization dependency (`CurrentPrincipal`).
8. **Public Interfaces:** `auth/interfaces.py` (`AuthService` protocol, `PermissionService` protocol, `CurrentPrincipal`, `WorkspaceRole`, `AuthTokens`).
9. **Dependencies:** M2 (parallelizable with M3–M13 once M2 is stable).
10. **Data Ownership:** `users`, `workspaces`, `workspace_members`, `refresh_tokens`, `audit_log`.
11. **Error Handling:** Invalid credentials, inactive users, expired/revoked refresh tokens → 401; forbidden role/workspace action → 403; never reveal whether email exists on login failure.
12. **Security Responsibilities:** Constant-time Argon2id verify, token rotation with replay revocation, HttpOnly/Secure/SameSite cookies, rate-limiting hooks via Redis, backend-only RBAC, `audit_log` entries without secrets.
13. **Internal Components:** `passwords.py`, `tokens.py`, `permissions.py`, `workspaces.py`, `audit.py`, `service.py`, `router.py`.
14. **Unit Testing Requirements:** Password hashing/verify, JWT claims & expiry, refresh rotation, full role-permission matrix.
15. **Integration Testing Requirements:** Real Postgres: register/login/refresh/logout; replay revoked token rejected; expired token rejected; cross-workspace membership denial across all role pairs.
16. **Acceptance Criteria:** Role matrix tests pass; expired and revoked tokens rejected [BP §4 M14].
17. **Contract Dependencies:** M2 (`db/interfaces.py`).

---

## M15 — Chat and User Interface

1. **Module ID & Name:** `M15` — Chat and UI (`backend/app/chat/`, `frontend/src/`).
2. **Purpose:** Deliver conversation persistence, SSE streaming Q&A endpoint, and the full bilingual (`en`/`ja`) Next.js web application covering chat, documents, PDF.js citation highlighting, knowledge graph, conflicts, and settings.
3. **Responsibilities:** `conversations` & `messages` persistence, `POST /conversations/{id}/messages` SSE stream (`retrieval → token → citation → verification → done` or `abstain` — `CF-004`), optional answer feedback (`CF-029`), Next.js routes (`chat`, `documents`, `graph`, `settings`), generated OpenAPI client (`src/lib/api/`), `next-intl` (`en`, `ja` — `CF-003`), PDF.js viewer with bbox/char-range highlight, Cytoscape.js graph view.
4. **Functional Scope:** FR-058–FR-062, NFR-008, NFR-010, API-004.
5. **Explicit Exclusions:** Direct frontend-to-DB/MinIO/LLM calls, frontend-only authorization, mobile native apps.
6. **Inputs:** User chat messages, workspace/document/graph interactions, UI locale selection.
7. **Outputs:** Persisted conversations/messages, SSE stream, complete web UI.
8. **Public Interfaces:** `chat/interfaces.py` (`ChatService` protocol, `ConversationDTO`, `MessageDTO`, `SSEEvent` union); generated frontend TypeScript API client.
9. **Dependencies:** M10, M11, M14 (and consumes M3, M12, M13 published interfaces/endpoints for document explorer, graph, and conflict UI views).
10. **Data Ownership:** `conversations`, `messages` (and `feedback` if `CF-029` is approved).
11. **Error Handling:** Mid-stream generation failure emits typed error event without corrupting persisted history; clear UI loading/error/abstained/tombstone states.
12. **Security Responsibilities:** Escape/sanitize rendered model output against XSS; rely solely on HttpOnly cookies and backend auth; never store secrets in browser localStorage.
13. **Internal Components:** Backend: `service.py`, `sse.py`, `router.py`; Frontend: `app/(auth|chat|documents|graph|settings)`, `components/`, `lib/api/`, `messages/{en,ja}.json`.
14. **Unit Testing Requirements:** Backend SSE serializer order; frontend Vitest component tests (citation badge, abstention state, locale switcher).
15. **Integration Testing Requirements:** Playwright E2E in both `en` and `ja`: sign in → upload → wait ready → ask → inspect highlighted citation; two-workspace zero-leakage E2E (P4 gate).
16. **Acceptance Criteria:** End-to-end Playwright flow: sign in, upload, ask, see highlighted citation [BP §4 M15].
17. **Contract Dependencies:** M10 (`generation/interfaces.py`), M11 (`evidence/interfaces.py`), M14 (`auth/interfaces.py`), plus read APIs from M3/M12/M13.

---

## M16 — Evaluation

1. **Module ID & Name:** `M16` — Evaluation (`backend/app/evaluation/`, `eval/`).
2. **Purpose:** Provide reproducible, versioned evaluation datasets, automated metrics runner, dashboards, and cost/latency tracking across retrieval, reranking, generation, citations, abstention, and conflicts.
3. **Responsibilities:** Dataset management (`eval_datasets`, `eval_cases` — reconciled per `CF-016`), one-command eval runner (`POST /eval/runs`, `GET /eval/runs/{id}`), Recall@K, MRR, NDCG, citation correctness/coverage, faithfulness, abstention accuracy, stage latency & USD cost reporting, `git_commit` capture, concurrency caps (`CF-035`), CI service account (`CF-032`), `corpus_purged` invalidation (`CF-016`).
4. **Functional Scope:** FR-063–FR-066, NFR-003–NFR-005 (measurement & calibration).
5. **Explicit Exclusions:** Synthetic/fabricated metrics (strictly forbidden by BP Rule 7); production workspace data access by CI service account.
6. **Inputs:** Versioned en-ja evaluation dataset (~275 cases target per SRS §11), pinned corpus versions, pipeline config snapshot.
7. **Outputs:** `eval_runs` records, reproducible metric JSON/markdown reports, cost & latency summaries, CI golden-set regression gate.
8. **Public Interfaces:** `evaluation/interfaces.py` (`EvaluationService` protocol, `EvalDatasetDTO`, `EvalRunDTO`, `EvalMetricsReport`).
9. **Dependencies:** M8, M9, M10, M11, M12, M13 *(Note: BP §7 advises starting the metric runner skeleton early during P2 to guide M8–M10 choices).*
10. **Data Ownership:** `eval_datasets`, `eval_cases`, `eval_runs` (and `eval/` repo fixtures/reports).
11. **Error Handling:** Per-case execution failures recorded cleanly without aborting full run; concurrency limit excess rejected/queued with typed error.
12. **Security Responsibilities:** Dedicated non-confidential evaluation workspace; CI service account denied access to production workspaces; derived quotes scrubbed on source purge.
13. **Internal Components:** `datasets.py`, `metrics.py`, `runner.py`, `cost.py`, `router.py`, `service.py`.
14. **Unit Testing Requirements:** Pure metric formulas (Recall@K, MRR, NDCG, citation overlap, abstention confusion matrix), concurrency limiter.
15. **Integration Testing Requirements:** One-command run against golden corpus records all required metrics, config, and `git_commit`; purge invalidation test marks run `corpus_purged`.
16. **Acceptance Criteria:** One command produces Recall@5, MRR, citation correctness, abstention accuracy, and latency report [BP §4 M16].
17. **Contract Dependencies:** M8–M13 published service interfaces.

---

## M17 — Security and Release

1. **Module ID & Name:** `M17` — Security and Release (cross-cutting, `infra/`, `.github/workflows/`, `backend/tests/`).
2. **Purpose:** Harden security, validate end-to-end deletion/purge, verify backup and restore, complete CI/CD, and certify production release readiness.
3. **Responsibilities:** Full regression/E2E/contract test suites, workspace-isolation & prompt-injection & upload-validation security review, automated delete-and-purge canary verification (BP §5 rule #3; SRS §8.14), backup & clean-environment restore test (30-day retention & tombstone replay per `CF-035`), TLS/reverse proxy hardening, release runbooks, license compliance check (`CF-030`).
4. **Functional Scope:** FR-069, NFR-007, NFR-012, SEC-001–SEC-010 (verification).
5. **Explicit Exclusions:** New unapproved feature development; skipping unresolved Critical conflicts.
6. **Inputs:** All modules M0–M16, production-like Compose environment, canary test document.
7. **Outputs:** Passing full suite, closed security review checklist, verified purge report, verified restore drill, release sign-off.
8. **Public Interfaces:** Release checklist, backup/restore runbook, CI/CD deployment workflows.
9. **Dependencies:** All modules (M0–M16).
10. **Data Ownership:** Release/ops artifacts and security/audit verification reports.
11. **Error Handling:** Any failed security, purge, or restore gate blocks release.
12. **Security Responsibilities:** Verify zero residual canary data in Postgres/MinIO/Redis/logs; verify prompt injection immunity; confirm secret scanning and TLS enforcement; review AGPL/dependency licenses (`CF-030`).
13. **Internal Components:** Security test suite, purge verifier CLI, backup/restore scripts, CI/CD release workflow.
14. **Unit Testing Requirements:** Backup/restore script arg validation and purge verifier assertion logic.
15. **Integration Testing Requirements:** Full suite green; canary purge (incl. in-flight worker race) reports zero remaining rows/objects; clean-environment restore verified including tombstone replay.
16. **Acceptance Criteria:** Full suite green; delete-and-purge verified; backup restored to a clean environment [BP §4 M17].
17. **Contract Dependencies:** All module contracts M0–M16.
