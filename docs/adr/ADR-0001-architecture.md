# ADR-0001: Baseline System Architecture and Technology Stack

**Status:** Baseline Recorded — Pending Project Owner Sign-off on Reconciled Conflicts  
**Date:** 2026-12-19 (M0 consolidation; primary source BP dated Dec 18, 2026)  
**Primary Authoritative Source:** `Kizuna technical blueprint.pdf` [BP]  
**Supporting References:** `KIZUNA SRS 1.2.docx` [SRS], `KIZUNA SAD.docx` [SAD §18 ADR-001..014], `KIZUNA Database Design.docx` [DBDD]  
**Approval History:** None fabricated — SRS v1.2, SAD v1.0, and DBDD v1.0 remain "Pending Project Owner Approval."

This ADR documents the foundational architectural decisions for KIZUNA and explicitly separates **Frozen Decisions** (BP), **Proposed Decisions** (awaiting owner sign-off), and **Open Decisions** (deferred to benchmarks or conflict resolution).

---

## Frozen Decisions (from BP §1–§6)

### D-01: Modular Monolith with 18 Modules (M0–M17)
- **Status:** Frozen
- **Context:** KIZUNA spans ingestion, multilingual retrieval, grounded generation, evidence inspection, knowledge graph, conflicts, auth, UI, evaluation, and release. Premature microservices add operational burden without scale justification.
- **Decision:** Build KIZUNA as a single modular monolith codebase (shared by FastAPI API and Celery workers) organized into 18 modules (M0–M17) delivered in milestone order (P0–P5).
- **Rationale:** Clear ownership and test boundaries with local-first simplicity and optional future service extraction.
- **Consequences:** Cross-module imports go only through `interfaces.py`; one-way dependencies enforced by CI `import-linter`.
- **Source Reference:** BP §1, §3, §4; SAD §3.1, §18 ADR-001.

### D-02: Local-First Docker Compose Environment
- **Status:** Frozen
- **Context:** Platform must run reproducibly locally and deploy cleanly to cloud later.
- **Decision:** Local-first orchestration with Docker Compose using container images suitable for cloud deployment (no Kubernetes requirement in v1.0).
- **Rationale:** Repeatable development, CI integration tests, and low operational overhead.
- **Consequences:** All configuration via environment variables; no host-only runtime assumptions.
- **Source Reference:** BP §1, §2, §3; SRS §2.2; SAD §15, §18 ADR-013.

### D-03: Evidence Accuracy and Citation Reliability Priority
- **Status:** Frozen
- **Context:** LLMs can produce fluent but unsupported claims in technical research.
- **Decision:** Evidence accuracy and citation reliability are top priority, followed by retrieval quality, then knowledge graph and conflict features.
- **Rationale:** Builds trust for technical research across English and Japanese corpora.
- **Consequences:** Claim-level backend verification, abstention on insufficient evidence, and M16 real-metrics gating are mandatory.
- **Source Reference:** BP §1; SRS §1.2.

### D-04: Contract-Before-Code, Additive Migrations, Idempotent Pipelines, Versioning
- **Status:** Frozen
- **Context:** 18 modules built sequentially risk cross-module breakage and silent data corruption.
- **Decision:** Enforce seven anti-break rules: (1) `interfaces.py` before implementation, (2) one-way dependencies via `import-linter`, (3) additive Alembic migrations, (4) idempotent & resumable pipeline stages, (5) versioned docs/chunks/embeddings/prompts/models, (6) acceptance gate per module, (7) real metrics only from M16.
- **Rationale:** Stops regressions before they cascade across modules.
- **Consequences:** Slightly higher upfront contract work; dramatically safer iterative development.
- **Source Reference:** BP §1.

### D-05: Single Primary PostgreSQL + pgvector Store
- **Status:** Frozen (exact PG major version 16 vs 17 tracked in `CF-001`)
- **Context:** Splitting metadata, vectors, and keyword search across multiple databases creates sync bugs and non-atomic deletes.
- **Decision:** Store relational data, vectors (`pgvector` HNSW), full-text indexes, graph tables, and citations in one PostgreSQL instance.
- **Rationale:** ACID transactions across metadata, chunks, vectors, and citations; workspace filtering in one query.
- **Consequences:** No separate vector DB or Elasticsearch; graph uses Postgres tables + NetworkX in memory (Neo4j only if scale later demands it — `OD-006`).
- **Source Reference:** BP §2, §5; SAD §4.1, §18 ADR-004, §19.

### D-06: Redis 7 + Celery 5 + MinIO (S3-Compatible)
- **Status:** Frozen
- **Context:** Document parsing, OCR, chunking, embedding, and graph extraction are slow and failure-prone.
- **Decision:** Use Redis 7 as broker/coordination, Celery 5 for async pipeline tasks (taking only `version_id` and `stage`, 3× exponential backoff retry), and MinIO locally (S3-compatible in cloud) for binaries and artifacts.
- **Rationale:** Non-blocking APIs, crash recovery, and clean cloud portability.
- **Consequences:** Original binaries never stored in PostgreSQL; Redis payloads exclude raw document text.
- **Source Reference:** BP §2, §6; SAD §18 ADR-005/006.

### D-07: Core Backend & Frontend Stack
- **Status:** Frozen (Next.js 15 vs 16 tracked in `CF-002`; `next-intl` en/ja UI in `CF-003`; SSE in `CF-004`)
- **Context:** Need typed contracts, async IO, bilingual PDF/graph UI, and contract-safe API client generation.
- **Decision:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async), Alembic; React 19, TypeScript, Tailwind CSS, Next.js 15, `next-intl`, PDF.js, Cytoscape.js, SSE, OpenAPI-generated TypeScript client.
- **Rationale:** Strong typing end-to-end; breaking API changes fail frontend build.
- **Consequences:** Exact patch versions pinned in M1 lockfiles.
- **Source Reference:** BP §2, §6; SAD §4, §18 ADR-002/003.

### D-08: Provider Interfaces for All Model-Bearing Components
- **Status:** Frozen
- **Context:** Embedding models, rerankers, LLMs, and OCR engines evolve quickly and require benchmarking.
- **Decision:** Place OCR (default Tesseract `jpn`+`eng`), Embedder, Reranker, and LLM (default Claude API) behind typed provider interfaces with shared contract tests.
- **Rationale:** Swapping a model never alters calling modules.
- **Consequences:** Slightly more adapter boilerplate; enables M8/M16 objective benchmarking.
- **Source Reference:** BP §2, §7; SAD §18 ADR-011.

### D-09: Hybrid Retrieval + RRF + Cross-Encoder Reranking
- **Status:** Frozen (model/tokenizer tuning deferred — `OD-001`–`OD-004`)
- **Context:** Technical documents mix semantic concepts (cross-language en↔ja) with exact identifiers/error codes.
- **Decision:** Combine dense vector search + keyword search (English FTS + Japanese n-grams), fuse with Reciprocal Rank Fusion (top 50), rerank with multilingual cross-encoder (best 8), expand parent context, and gate confidence for abstention.
- **Rationale:** Captures both lexical precision and multilingual semantic recall.
- **Consequences:** Slightly higher retrieval latency than single-path search; monitored via per-stage metrics.
- **Source Reference:** BP §2, §4; SAD §18 ADR-008/009/010.

### D-10: Auth, Security & Observability Baseline
- **Status:** Frozen (role name `editor` vs `contributor` in `CF-008`; RLS gaps in `CF-018`)
- **Context:** Multi-tenant research documents require strong auth, tenant isolation, and runtime visibility.
- **Decision:** Argon2id password hashing, JWT access tokens, rotating hashed refresh tokens in `HttpOnly` cookies, workspace RBAC + PostgreSQL RLS (`app.workspace_id`), structured JSON logs, OpenTelemetry, Prometheus (`/metrics`), Grafana, Pytest/Hypothesis/Playwright/Vitest, GitHub Actions CI.
- **Rationale:** Auditable security and production-grade observability.
- **Consequences:** Workers must explicitly set RLS context; logs must redact confidential text and secrets.
- **Source Reference:** BP §2, §5, §6; SAD §18 ADR-012.

---

## Proposed Decisions (Require Project Owner Approval)

### P-01: Reconcile BP §5 Schema (28 Tables) with DBDD & SRS Requirements
- **Status:** Proposed — Requires M2 Schema ADR
- **Context:** BP §5 defines 28 tables vs 18 in DBDD, with conflicts on `citations` deletion/tombstone (`CF-015`), duplicate checksum constraint (`CF-014`), missing `workspace_id` on `eval_*` (`CF-018`), `eval_cases` ground truth (`CF-016`), `document_versions` metadata (`CF-033`), and `feedback` (`CF-029`).
- **Decision (Proposed):** Adopt BP §5 as the structural base (keeps KG, conflicts, claims, retrieval traces, pages, page_elements) and selectively incorporate SRS/DBDD integrity fixes (composite FK on `current_version_id`, lifecycle-aware duplicate check, source-range eval ground truth + corpus pinning, `workspace_id` on eval tables, clear citation tombstone vs purge rule).
- **Rationale:** Preserves full 18-module capability while closing real data-integrity and confidentiality gaps.
- **Consequences:** Blocks M2 Alembic baseline until approved.
- **Source Reference:** `CF-009`–`CF-018`, `CF-029`, `CF-033`, `CF-034`.

### P-02: Preserve Supporting Operational & Multi-Format Rules
- **Status:** Proposed
- **Context:** SRS/SAD include concrete operational policies not listed in BP (50 MB / 500 PDF pages, `.md`/`.txt`/`.html` support, 60s presigned URL TTL, 30-day backup retention, Celery Beat sweeper, evaluation concurrency caps, RRF `k=60`).
- **Decision (Proposed):** Retain these as documented baseline targets pending owner confirmation in the respective module ADRs.
- **Rationale:** Avoids silently losing thoughtful engineering guardrails from supporting docs.
- **Consequences:** Requires owner confirmation prior to M3/M4/M6/M16.
- **Source Reference:** `CF-006`, `CF-024`, `CF-035`; SRS §4.4–§4.5, §5.3, §5.8, §8.11–§8.13; SAD §8.6.

---

## Open Decisions (Intentionally Deferred)

| ID | Decision | Target Gate | Source |
|---|---|---|---|
| O-01 | PostgreSQL 16 vs 17 & `pg_bigm` packaging | M1 / M2 ADR | `CF-001`, `CF-031` |
| O-02 | Next.js 15 vs 16; Japanese UI (`en`/`ja`) & SSE streaming conflict sign-off | M1 / M10 / M15 | `CF-002`, `CF-003`, `CF-004` |
| O-03 | Canonical role label: `editor` vs `contributor` | M2 ADR | `CF-008` |
| O-04 | Final multilingual embedding model (`BGE-M3` vs `multilingual-e5-large`) | M8 benchmark | `OD-001`, `CF-019` |
| O-05 | Japanese keyword indexing (n-grams vs Sudachi vs MeCab/fugashi) | M8 benchmark | `OD-002`, `CF-020` |
| O-06 | Optional query `translated_variant` (on/off by benchmark) | M8 benchmark | `CF-021` |
| O-07 | Reranker CPU/GPU deployment and candidate pool size | M8–M9 benchmark | `OD-003` |
| O-08 | Filtered HNSW iterative scan tuning | M8 benchmark | `OD-004` |
| O-09 | Formal quantitative acceptance thresholds & LLM cost budgets | M16 evaluation | `OD-007`, `OD-008`, `CF-024` |
| O-10 | Neo4j migration if graph outgrows Postgres + NetworkX | Post-v1.0 if needed | `OD-006` |
