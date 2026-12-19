# KIZUNA — Software Requirements Specification (SRS)

**Document ID:** KIZUNA-SRS-M0  
**Version:** 1.0 (M0 Baseline Draft)  
**Status:** Draft — Pending Project Owner Approval and Freeze  
**Primary Authoritative Source:** `Kizuna technical blueprint.pdf` (Dec 18, 2026) [BP]  
**Supporting References:** `KIZUNA SRS 1.2.docx` [SRS], `KIZUNA SAD.docx` [SAD], `KIZUNA Database Design.docx` [DBDD]  
**Conflict Register:** [source-conflicts.md](source-conflicts.md)

> **Status Notation:** Every requirement carries a status tag distinguishing **Frozen** (established in BP), **Supporting** (from SRS/SAD/DBDD, compatible with BP and awaiting final baseline sign-off), **Proposed** (suggested reconciliation where sources differ), or **Open / Provisional** (deferred to benchmark/ADR). Where sources conflict, the conflict ID (e.g., `CF-003`) links to `source-conflicts.md`.

---

## 1. Introduction

This Software Requirements Specification (SRS) defines the consolidated functional, non-functional, security, data, and API requirements for **KIZUNA**, a multilingual (English and Japanese), evidence-grounded technical research and knowledge platform. It reconciles `Kizuna technical blueprint.pdf` (primary authority) with the supporting SRS v1.2, SAD v1.0, and DBDD v1.0 without silently discarding requirements or hiding conflicts.

**Intended audience:** Project owner, backend engineers, frontend engineers, AI/ML engineers, database engineers, QA engineers, and coding agents implementing M1–M17.

## 2. Project Purpose

Technical researchers and engineering teams frequently work across English and Japanese PDFs and technical documents where standard search misses cross-language concepts and generic LLM answers fabricate citations. KIZUNA ingests technical documents, connects structured knowledge and claims, detects disagreements, and generates answers strictly grounded in verifiable, character-range-level evidence.

## 3. Project Objectives

1. Deliver a **modular monolith** with **18 modules (M0–M17)** built local-first with Docker Compose [BP §1].
2. Prioritize **evidence accuracy and citation reliability** first, then **retrieval quality**, then **knowledge graph and conflict synthesis** features [BP §1].
3. Support **English (`en`) and Japanese (`ja`)** document ingestion, cross-language retrieval, and grounded answering [BP §2, §4; SRS §1.3, §4.1–§4.2].
4. Enforce **strict workspace data isolation** using PostgreSQL row-level security and backend authorization [BP §5; SRS §1.3, §5.1].
5. Maintain **versioned** documents, chunks, embeddings, prompts, models, and evaluation configurations [BP §1 Rule 5; SRS §1.3].
6. Ground all quality claims in **real measurements** from the M16 evaluation harness on a labelled English–Japanese test set [BP §1 Rule 7].
7. Support **controlled deletion and purging** across PostgreSQL, object storage, and Redis [BP §5; SRS §8].
8. Enable **contract-before-code** development with one-way module dependencies, additive migrations, and per-module acceptance gates [BP §1].

## 4. Scope

**In scope (Frozen Full Platform — BP §1, §4):**
- M0 Specification and Architecture
- M1 Application Foundation (API, web app, Docker Compose, config, logging, error model, CI)
- M2 Database (PostgreSQL + pgvector, Alembic baseline, RLS workspace isolation)
- M3 Document Management (upload, validation, hashing, versions, object storage, deletion/purge)
- M4 Document Parsing (PyMuPDF, Docling layout/tables, pluggable OCR with Tesseract `jpn`+`eng`, bounding boxes, quality checks)
- M5 Chunking (cleaning, language detection, structure-aware parent-child chunking, character offsets)
- M6 Indexing (Celery tasks, embeddings, HNSW & FTS/n-gram indexes, retries, recovery, re-index)
- M7 Query Understanding (language detection, normalization, terms, expansions, optional translation variant)
- M8 Hybrid Retrieval (dense + keyword search, RRF fusion, workspace/version filtering)
- M9 Reranking (multilingual cross-encoder reranking, deduplication, context expansion, confidence/abstention)
- M10 Grounded Generation (pluggable LLM, claim-level citations, citation verification, abstention)
- M11 Evidence Inspection (exact page & character-range highlight data, retrieval traces)
- M12 Knowledge Graph (entities, mentions, relations, document claims, NetworkX, Cytoscape.js view)
- M13 Conflicts and Synthesis (contradictions, numeric comparisons, reliability tiers, summaries)
- M14 Authentication and Workspaces (Argon2id, JWT, rotating refresh cookies, workspaces, roles, permissions)
- M15 Chat and UI (Next.js, SSE streaming chat, history, document explorer, PDF.js viewer, graph view, `en`/`ja` UI — see `CF-003`, `CF-004`)
- M16 Evaluation (labelled datasets, metrics runner, dashboards, cost tracking)
- M17 Security and Release (test suites, security review, backups/restore, CI/CD, deployment)

*Supporting format scope (see `CF-006`):* PDF (`.pdf`) is primary in BP; SRS/SAD also list Markdown (`.md`), TXT (`.txt`), and HTML (`.html`, `.htm`).

## 5. Out-of-Scope Features

Preserved from SRS §2.2 and BP §2 (unless explicitly overridden by BP, noted below):
- Custom foundation-model training [SRS §2.2].
- Unrestricted autonomous agents [SRS §2.2].
- Native Android and iOS applications [SRS §2.2].
- Real-time collaborative document editing [SRS §2.2].
- Billing and subscription management [SRS §2.2].
- Public unauthenticated document sharing [SRS §2.2].
- Kubernetes deployment requirement for v1.0 [SRS §2.2; SAD §15.5].
- General-purpose web crawling [SRS §2.2].
- Arbitrary unsupported document formats [SRS §2.2].
- User-configurable runtime embedding-model replacement (model swaps are controlled re-indexing operations) [SRS §2.2; BP §1 Rule 5].
- Email invitations, email verification, and email-delivered password resets [SRS §2.2, §5.1].
- Microservices architecture, separate vector database, separate search engine (e.g., Elasticsearch), or separate message broker [SAD §3.1, §19].
- Neo4j in v1.0 (only if future graph scale demands it) [BP §2].

*Note on conflicting exclusions:* SRS §2.2 also lists **real-time answer streaming** and **Japanese UI localization** as out of scope, whereas BP explicitly includes both (`CF-003`, `CF-004`). BP governs provisionally pending owner confirmation.

## 6. User Roles

| Role (BP §5) | Role (SRS/SAD/DBDD) | Summary of Capabilities |
|---|---|---|
| `owner` | `owner` | Full workspace control, delete workspace, transfer ownership, manage members, manage/activate/rollback versions, upload/search/inspect/evaluate [BP §5; SRS §3.3] |
| `admin` | `admin` | Manage members, update workspace, upload/manage/activate/rollback versions, manage & run evaluations, view retrieval diagnostics [BP §5; SRS §3.3] |
| `editor` | `contributor` | Upload documents, create versions, delete own permitted uploads, view/search/inspect citations *(naming conflict `CF-008`)* [BP §5; SRS §3.3] |
| `viewer` | `viewer` | View workspace, view permitted documents, search knowledge, inspect citations, submit feedback (if enabled) [BP §5; SRS §3.3] |

*Evaluation capacity [SRS §3.1, §5.8]:* Project Evaluator is **not** a fifth role; evaluators receive `owner` or `admin` in a dedicated, non-confidential evaluation workspace. CI evaluations use a dedicated seeded service account limited to that evaluation workspace (`CF-032`).

## 7. User Workflows

Derived from BP §3, §4, §7 and SRS §9 (UC-001 through UC-009):
1. **Register, Sign In, and Create Workspace:** User registers/logs in → receives short-lived JWT + rotating HttpOnly refresh cookie → creates workspace or joins as member → selects active workspace.
2. **Upload and Ingest Document (UC-001):** User uploads file → backend validates format, size, page count, SHA-256 → stores file in MinIO → creates `document_versions` row (`uploaded`) → queues Celery stages (`parse → chunk → embed → index → graph`) → version reaches `ready` (indexed) → active version updated per policy.
3. **Upload New Version / Rollback (UC-004, UC-008):** New upload creates sequential version while existing active version remains searchable. Owners/Admins may manually activate or roll back to any indexed/ready version transactionally.
4. **Cross-Language Question Answering (UC-002, UC-005):** User asks question in `en` or `ja` → query understanding → hybrid retrieval (vector + keyword + RRF) → rerank & context expansion → confidence check → either SSE-streamed grounded answer with claim-level citations and verification, or explicit `abstain` event.
5. **Inspect Citation & Retrieval Trace (UC-003):** User clicks citation → backend authorizes workspace and checks citation lifecycle → returns page number, character range, bounding boxes, and trace → PDF.js highlights exact span.
6. **Explore Knowledge Graph & Conflicts:** User opens graph view → inspects entities, relations, and document-extracted `knowledge_claims` → reviews detected `contradiction`, `numeric`, and `scope` conflicts with reliability tier context.
7. **Delete and Purge Confidential Document/Version (UC-007, UC-009):** User initiates deletion → immediate exclusion from retrieval & cancellation of pending jobs → async purge across PostgreSQL, MinIO, Redis → verification of zero residue / tombstones per resolved policy (`CF-015`).
8. **Run Reproducible Evaluation (UC-006):** Authorized admin triggers evaluation on versioned dataset with pinned corpus and recorded configs/commits → concurrency limits enforced → metrics reported and stored.

---

## 8. Functional Requirements

Priorities from SRS §5 are shown where defined (`P0` mandatory initial release, `P1` required after foundation, `P2` deferred); requirements originating solely from BP are marked `BP-Baseline` (BP does not assign P0/P1/P2 labels).

### 8.1 Authentication, Workspaces, and Access Control (M14)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-001 | Users shall register with email and password. | Normalized unique email; passwords stored as Argon2id hashes (`CF-026`). | BP §2, §5, §6; SRS FR-AUTH-001 | M14 | Register valid user; duplicate email rejected with 4xx; password stored hashed, never plaintext. | P0 | Frozen (hash: BP) |
| FR-002 | Users shall authenticate with registered credentials and receive a JWT access token and rotating HttpOnly refresh token cookie. | Deactivated accounts (`is_active = false`) cannot authenticate. Refresh tokens stored hashed only. | BP §2, §5, §6; SRS FR-AUTH-002/003 | M14 | Valid login issues JWT + HttpOnly refresh cookie; wrong password or inactive user rejected; refresh rotates token. | P0 | Frozen |
| FR-003 | Users shall log out and revoke active refresh-token sessions. | Revoked and expired tokens must be rejected on subsequent refresh attempts. | BP §4 M14, §5, §6; SRS FR-AUTH-004 | M14 | Logout sets `revoked_at`; replaying old refresh token returns 401. | P0 | Frozen |
| FR-004 | Users shall create workspaces and manage workspace membership with defined roles. | One owner per workspace; role matrix enforced strictly in backend (`CF-008`: `editor` vs `contributor`). Restricted to registered users (no email invites). | BP §5, §6; SRS FR-AUTH-005/006/007 | M14 | Create workspace; add/update member role; unauthorized role changes rejected with 403. | P0 | Frozen (`CF-008`) |
| FR-005 | Owners shall be able to transfer workspace ownership through an authorized transaction. | Prevents orphaned workspaces or silent ownership loss. | SRS FR-AUTH-009; DBDD §6.3, §10.4 | M14 | Owner transfers ownership to member; non-owner rejected; workspace retains exactly one owner. | P1 | Supporting |
| FR-006 | Users shall be able to deactivate their account through a controlled process. | Ownership dependencies must be handled before permanent removal/deactivation. | SRS FR-AUTH-010; DBDD §10.4 | M14 | Deactivated user cannot log in or refresh tokens; workspace owner blocked until transfer/deletion. | P1 | Supporting |
| FR-007 | Backend shall enforce workspace and optional per-document permissions (`can_read`, `can_edit`) on every protected operation. | Frontend is never an authorization boundary (`CF-017`). | BP §5 `document_permissions`; SRS §3.3, FR-AUTH-007/008 | M14 | Role matrix integration test across all protected endpoints; cross-workspace access returns 403/404. | P0 | Frozen (`CF-017`) |

### 8.2 Document Management (M3)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-008 | Authorized users shall upload documents to a workspace, creating a logical document or new sequential version. | Logical document identity (`documents`) separated from immutable file versions (`document_versions`). | BP §4 M3, §5, §6; SRS FR-DOC-001/008 | M3 | Upload creates `documents` and `document_versions` (`version_no = 1`, status `uploaded`); second upload increments version. | P0 | Frozen |
| FR-009 | Upload shall validate file type/extension, MIME type, size, page count, and SHA-256 checksum before ingestion. | Rejects unsupported formats and oversized files prior to queuing Celery jobs. Limits from SRS §4.5: 50 MB / 500 PDF pages (`CF-006`). | BP §4 M3; SRS FR-DOC-002, §4.4–§4.5 | M3 | Unsupported extension, disguised MIME, >50 MB, or >500-page PDF rejected before storage/queuing. | P0 | Frozen (limits: Supporting `CF-006`) |
| FR-010 | Upload shall support PDF (`.pdf`) and, subject to conflict resolution, Markdown (`.md`), TXT (`.txt`), and HTML (`.html`, `.htm`). | Primary BP focus is PDF; multi-format support comes from SRS/SAD (`CF-006`). | BP §2, §6; SRS §4.4; SAD §7.2 | M3 | PDF accepted; `.md`/`.txt`/`.html` accepted if confirmed; `.exe`/`.zip` rejected. | P0 | Open (`CF-006`) |
| FR-011 | System shall detect duplicate uploads via workspace-scoped SHA-256 checksums. | Identical files allowed across different workspaces. Lifecycle handling of failed/deleted duplicates pending `CF-014`. | BP §4 M3, §5; SRS §4.6, FR-DOC-006 | M3 | Uploading duplicate active/ready file in same workspace detected; same file in different workspace succeeds. | P0 | Frozen (`CF-014`) |
| FR-012 | Original uploaded files shall be stored in MinIO/S3-compatible object storage with workspace-scoped keys; metadata stored in PostgreSQL. | Preserves original filename, upload metadata, and optional user-defined version label (`CF-033`). | BP §2, §5; SRS FR-DOC-003/004/009/010 | M3 | After upload, object exists in MinIO under workspace-scoped key and metadata row exists in PostgreSQL. | P0 | Frozen (`CF-033`) |
| FR-013 | Authorized users shall list documents, retrieve document metadata, and inspect version history. | Supports workspace filtering and excluding deleted/purging records. | BP §6; SRS FR-DOC-005 | M3 | GET document and versions returns ordered version chain with statuses and metadata; unauthorized user denied. | P0 | Frozen |
| FR-014 | Each logical document shall have at most one active (`current_version_id`) version, activated transactionally under policy rules. | Automatic activation only if ready/indexed, higher `version_no` than current active, not opted out, and not deleting. Concurrent uploads must not regress active version. | BP §5; SRS FR-DOC-011, §5.2.2 | M3 | Simulate v3 finishing before v2: v3 remains active; non-ready version cannot become active. | P0 | Supporting (`CF-013`) |
| FR-015 | Owners and Admins shall manually activate or roll back a document to any ready/indexed, non-deleted version. | Transactional update with audit event recorded. | SRS FR-DOC-014, §5.2.2 | M3 | Rollback from v2 to v1 succeeds atomically for Admin; Editor/Viewer rejected; failed version activation rejected. | P0 | Supporting (`CF-023`) |
| FR-016 | System shall support logical document deletion and individual version deletion via asynchronous controlled purge. | Immediately excludes target from retrieval and rejects new source-access requests (`CF-013`, `CF-015`). Active version deletion selects newest remaining ready version or none. | BP §4 M3, §5, §6; SRS FR-DOC-007/015, §5.2.4, §8.3 | M3 | Delete document/version: immediately absent from search; purge job removes MinIO file and derived rows. | P0 | Frozen (`CF-015`) |
| FR-017 | Source documents shall be accessible only via backend-controlled authorization (no public bucket access; presigned URL TTL ≤ 60s if used). | Prevents direct unauthenticated downloads (`CF-035`). | SRS FR-DOC-012, §8.11; SAD §14.1 | M3 | Direct unauthenticated object-store access denied; deleted document source requests rejected immediately. | P0 | Supporting (`CF-035`) |
| FR-018 | System may support comparison between two document versions. | Deferred enhancement. | SRS FR-DOC-016 | M3 | Compare two ready versions and surface structural/text differences. | P2 | Supporting (deferred) |

### 8.3 Document Parsing (M4)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-019 | Parser shall extract text, pages, and structured elements (headings, paragraphs, tables, figures, captions, lists, formulas) from PDFs using PyMuPDF (primary) and Docling (layout/tables). | Produces `ParsedDocument` contract with `page_elements` bounding boxes (`x0,y0,x1,y1`) and structured `content` JSONB (`CF-007`). | BP §2, §4 M4, §5 | M4 | Parse sample PDF with headings and tables; verify `pages` and `page_elements` with bbox and table cells. | P0 | Frozen (`CF-007`) |
| FR-020 | Parser shall invoke a pluggable OCR provider (default: Tesseract with `jpn` and `eng`) when a PDF page is scanned or native extraction is insufficient. | Records `extraction_method` (`native` or `ocr`) per page and extraction warnings. | BP §2, §4 M4, §5; SRS FR-ING-003/016/017 | M4 | Scanned English and Japanese PDF triggers OCR provider; `extraction_method = 'ocr'` recorded. | P0 | Frozen |
| FR-021 | Parser shall preserve canonical text, page numbers, and exact character offsets so text sliced by offset equals extracted text. | Mandatory invariant for M5 chunking and M11 citation highlighting (`CF-012`). | BP §4 M4, §5; SRS FR-ING-004/005/015 | M4 | Round-trip test: `page.text[elem.char_start:elem.char_end]` matches element text on English and Japanese fixtures. | P0 | Frozen (`CF-012`) |
| FR-022 | Parser shall detect language tags per page and compute an extraction quality score. | Low-quality pages flagged for potential manual review (BP §7 risk note). | BP §4 M4, §5, §7; SRS FR-ING-017 | M4 | Mixed en/ja PDF assigns correct page language tags; blank/corrupted scan yields low quality score. | P0 | Frozen |
| FR-023 | Parser shall support Markdown, TXT, and HTML extraction into normalized text if multi-format scope is confirmed. | Dependent on `CF-006`/`CF-007`. | SRS FR-ING-002; SAD §7.2 | M4 | Parse `.md`, `.txt`, `.html` fixtures into `ParsedDocument` with valid offsets. | P0 | Open (`CF-006`) |

### 8.4 Chunking (M5)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-024 | Chunker shall clean normalized text and split documents into hierarchical parent (level `0`, section) and child (level `1`, retrieval unit) chunks. | Preserves section context for M9 context expansion while keeping retrieval units focused. | BP §3, §4 M5, §5 `chunks`; SRS FR-ING-006 | M5 | Chunk multi-section doc; verify every level-1 chunk links to a valid level-0 `parent_chunk_id` with sequential `seq`. | P0 | Frozen |
| FR-025 | Every chunk shall record `page_start`, `page_end`, `char_start`, `char_end`, `heading_path`, `language` (`en`/`ja`), `token_count`, and chunking configuration version. | Supports exact citation mapping and versioning (`CF-012`, `CF-033`). | BP §4 M5, §5; SRS FR-ING-013/014 | M5 | Verify no chunk has invalid offsets; slicing canonical text reproduces chunk span; config version stored. | P0 | Frozen |
| FR-026 | Re-running chunking on the same document version shall be idempotent and never create duplicate chunks. | Uses `UNIQUE (version_id, level, seq)` and transactional replacement/upsert. | BP §1 Rule 4, §5; SRS FR-ING-011 | M5 | Run chunking task twice on same version; row count and content hashes remain identical. | P0 | Frozen |

### 8.5 Indexing and Background Processing (M6)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-027 | Document ingestion shall execute asynchronously as discrete Celery tasks (`parse`, `chunk`, `embed`, `index`, `graph`), each tracking state in `processing_jobs`. | Task signature accepts only `version_id` and `stage`, loads from DB, writes in one transaction, enqueues next stage. | BP §3, §4 M6, §5, §6; SRS FR-ING-001/009 | M6 | Upload triggers job chain; `GET /versions/{id}/status` reflects stage transitions up to `ready`. | P0 | Frozen |
| FR-028 | Indexing shall generate multilingual dense embeddings through a pluggable embedding provider interface and record model/dimension metadata in `embedding_models`. | Model choice (`BGE-M3` vs `multilingual-e5-large`, etc.) deferred to M8 benchmark (`CF-019`). No silent mixing of model versions. | BP §1 Rule 5, §2, §5; SRS FR-ING-007 | M6 | Embedding rows reference active `embedding_models.id`; model swap triggers re-index rather than mixing vectors. | P0 | Frozen (`CF-019`) |
| FR-029 | Indexing shall populate pgvector HNSW cosine index (`m=16, ef_construction=64` baseline), English FTS GIN index (`fts_en`), and Japanese n-gram GIN index (`pg_trgm`; `pg_bigm` pending `CF-031`; Sudachi optional per `CF-020`). | Supports single-database hybrid semantic and lexical search. | BP §2, §5; SRS FR-ING-008, FR-JA-003/005/006 | M6 | Query plan/index check confirms HNSW, `fts_en`, and trigram indexes exist and return indexed chunks. | P0 | Frozen (`CF-020`, `CF-031`) |
| FR-030 | Failed pipeline tasks shall retry three times with exponential backoff, then mark job `failed` with error details; authorized users may restart from the failed stage via `POST /versions/{id}/reprocess`. | Ensures resumable processing without restarting healthy upstream stages. | BP §6; SRS FR-ING-010 | M6 | Inject transient failure: task retries 3 times; persistent failure marks `failed`; reprocess resumes from failed stage. | P1 | Frozen |
| FR-031 | Killing a worker mid-job and restarting shall leave no partial or duplicate chunks/embeddings, and workers shall re-check deletion state before committing. | Prevents orphaned or recreated data during crash or concurrent delete. | BP §1 Rule 4, §4 M6; SRS §8.3, NFR-REL-002 | M6 | Kill worker mid-embed, restart, verify clean completion with exact expected row count; delete mid-job prevents commit. | P0 | Frozen |
| FR-032 | Re-indexing an active version shall preserve version/model lineage and keep the active version searchable or mark stale citations per reconciled policy. | Reconciles BP stale-citation rule with SRS atomic generation swap (`CF-034`). | BP §5 Isolation rule #4; SRS §5.2.3 | M6 | Re-index ready version; verify no search downtime and historical citation integrity preserved. | P0 | Open (`CF-034`) |
| FR-033 | A scheduled Celery Beat sweeper shall detect and recover eligible stuck `uploaded`/`queued` jobs. | Recovers enqueue failures (`CF-035`). | SRS FR-ING-018, FR-OPS-007 | M6 | Leave job in `queued` past timeout without broker message; sweeper detects and re-enqueues safely. | P1 | Supporting (`CF-035`) |

### 8.6 Query Understanding (M7)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-034 | Query module shall detect query language (`en` or `ja`), normalize text, extract technical terms/identifiers intact, and generate query expansions. | Outputs `ProcessedQuery` contract. | BP §4 M7; SRS FR-JA-001/004 | M7 | Run en, ja, and mixed identifier queries (e.g., error codes, API names); languages detected and identifiers preserved verbatim. | P0 | Frozen |
| FR-035 | Query module shall support Japanese lexical tokenization using the same pinned configuration applied during document ingestion (when token-based search is enabled). | Prevents ingestion/query tokenization mismatch (`CF-020`). | SRS FR-JA-002/004; BP §2 | M7 | Compare tokenizer output between ingestion and query paths for identical Japanese text; outputs match. | P0 | Open (`CF-020`) |
| FR-036 | `ProcessedQuery` may include an optional translated variant for cross-language retrieval. | Conflict with SAD §8.3 against mandatory translation (`CF-021`). | BP §4 M7; SAD §8.3 | M7 | Feature flag off: `translated_variant` is null; feature flag on: populated and logged in retrieval trace. | — | Open (`CF-021`) |

### 8.7 Hybrid Retrieval (M8)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-037 | Retrieval shall execute dense vector search (pgvector cosine over active embedding model) and keyword search (PostgreSQL FTS for English + n-gram/trigram for Japanese and identifiers). | Supports all 4 language pairs: en→en, ja→ja, en→ja, ja→en. | BP §2, §4 M8; SRS FR-RET-001–004, §4.2 | M8 | Test semantic, exact identifier, and cross-language queries; both retrieval paths contribute candidates. | P0 | Frozen |
| FR-038 | Retrieval shall fuse dense and keyword candidate lists using Reciprocal Rank Fusion (RRF), yielding top 50 candidates by default (`k = 60` provisional from SAD §8.6). | Combines lexical precision with multilingual semantic recall. | BP §2, §3, §4 M8; SRS FR-RET-005/006; SAD §8.6 | M8 | Unit-test RRF math on overlapping ranked lists; integration test returns fused top candidates with per-path ranks and RRF score. | P0 | Frozen (k=60: Supporting) |
| FR-039 | Retrieval shall enforce workspace isolation, active-version filtering (by default), explicit version filtering (when specified), and deletion exclusion inside the database query. | Unauthorized or deleted chunks must never leave retrieval or enter generation. | BP §2, §4 M8, §5; SRS FR-RET-008/012/013 | M8 | Query workspace A with workspace B docs present: zero leakage; deleting doc excludes it immediately; explicit version pin respected. | P0 | Frozen |
| FR-040 | Retrieval shall expose a retrieval-only API (`POST /api/v1/workspaces/{id}/search`) and record full retrieval configuration version. | Allows benchmarking M8 independently of generation. | BP §6; SRS FR-RET-011 | M8 | Call search endpoint; returns ranked chunks, dense/keyword ranks, RRF scores, and config version without LLM call. | P0 | Frozen |

### 8.8 Reranking and Context Expansion (M9)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-041 | Ranking module shall re-score the fused top 50 candidates down to the best 8 using a pluggable multilingual cross-encoder reranker (e.g., `bge-reranker-v2-m3`). | Improves precision before bounded LLM context construction. | BP §2, §4 M9; SRS FR-RET-007 | M9 | Benchmark on labelled set: reranked MRR beats M8 RRF baseline; pool sizes configurable for latency tuning. | P0 | Frozen |
| FR-042 | Ranking module shall deduplicate selected candidates, perform parent-chunk context expansion (using level-0 `parent_chunk_id`), and compute a confidence score. | Supplies coherent section context while avoiding redundant snippets. | BP §3, §4 M9, §5 | M9 | Duplicate/overlapping child chunks deduplicated; parent context attached without exceeding configured context budget. | P0 | Frozen |
| FR-043 | Ranking module shall signal low-confidence evidence to trigger abstention before LLM answer fabrication. | Protects evidence-first priority. | BP §4 M9; SRS FR-GEN-006 | M9 | Unanswerable/off-topic query yields confidence below threshold and triggers abstention path. | P0 | Frozen |

### 8.9 Grounded Generation (M10)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-044 | Generation module shall produce answers strictly from supplied evidence chunks in the requested language (`en` or `ja`) using a pluggable LLM provider (Claude API default). | User-selected response language takes priority over query language. | BP §2, §4 M10; SRS FR-GEN-001–003, §4.2, §9.7 | M10 | Test en→en, ja→ja, en→ja, ja→en generation; provider mock/contract test confirms interface portability. | P0 | Frozen |
| FR-045 | Generated answers shall decompose factual statements into claim-level records (`claims`) linked to citation records (`citations`) referencing exact supplied chunks, page numbers, and character spans. | One chunk may support multiple claims; one claim may reference multiple citations. | BP §3, §4 M10, §5; SRS FR-GEN-004 | M10 | Inspect generated answer DB rows: every factual claim links to ≥1 citation pointing to supplied evidence. | P0 | Frozen |
| FR-046 | Backend shall verify every citation and claim against its source chunk before finalizing, classifying each claim as `supported`, `partial`, or `unsupported`. | Rejects hallucinated or un-supplied citation IDs; validates structured output schema. | BP §4 M10, §5 `claims`; SRS FR-GEN-005/011 | M10 | Inject fabricated citation ID or unsupported claim: backend rejects/flags it; valid citations pass verification. | P0 | Frozen |
| FR-047 | System shall abstain with an explicit reason when evidence is insufficient and distinguish `abstained` from generation/validation `failed` statuses. | Never fabricates answers to satisfy unanswerable questions. | BP §4 M10, §6; SRS FR-GEN-006/012 | M10 | Ask unanswerable question → `abstained=true` with reason; simulate LLM timeout → explicit error, not abstention. | P0 | Frozen |
| FR-048 | System shall persist generation metadata (prompt version, model name, latency per stage, input/output tokens, estimated cost USD) for every answer. | Supports observability, versioned prompts, and M16 cost tracking. | BP §1 Rule 5, §5 `retrieval_traces`, §7; SRS FR-GEN-009 | M10 | Inspect `retrieval_traces` after query: prompt version, model name, token counts, cost, and stage latencies recorded. | P0 | Frozen |

### 8.10 Evidence Inspection (M11)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-049 | Evidence module shall expose citation-to-range highlight data (`chunk_id`, `page_no`, `char_start`, `char_end`, `support_score`) and page geometry (`bbox`) for viewer highlighting. | Enables clicking a citation to jump to exact page and character span. | BP §4 M11, §5, §6; SRS FR-GEN-008, FR-DOC-013 | M11 | `GET /messages/{id}/citations` returns valid ranges matching `pages.text` and corresponding `page_elements` bboxes. | P0 | Frozen |
| FR-050 | Evidence module shall expose the complete retrieval trace (`processed_query`, ranked `candidates` with dense/keyword/RRF/rerank scores, confidence, prompt/model, tokens, cost) per assistant message. | Supports debugging, transparency, and evaluation auditing. | BP §4 M11, §5 `retrieval_traces`, §6; SRS FR-RET-009/010 | M11 | `GET /messages/{id}/trace` returns exact candidates supplied to LLM plus pre-rerank ranks and scores; workspace-scoped. | P0 | Frozen |
| FR-051 | Evidence module shall enforce workspace authorization and lifecycle checks on citation inspection, preventing access to purged/deleted source text. | Protects deleted confidential content. | SRS UC-003, §8.6 | M11 | Request citation for deleted/purged document: returns tombstone status with zero source text; cross-workspace returns 403/404. | P0 | Supporting |

### 8.11 Knowledge Graph (M12)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-052 | Graph module shall extract entities (e.g., concept, method, metric, dataset, org) with multilingual names (`{"en": "...", "ja": "..."}`), entity mentions with character spans, typed relations referencing evidence chunks, and document-level `knowledge_claims` (with optional `numeric_value`, `unit`, and embedding). | Enables cross-language entity linkage and downstream conflict detection. | BP §2, §4 M12, §5; `CF-005` | M12 | Run graph stage on sample doc: entities, mentions, relations, and knowledge claims created with valid evidence chunk links. | BP-Baseline | Frozen |
| FR-053 | Graph extraction and rebuild shall be idempotent for a given workspace/version and use PostgreSQL tables plus NetworkX in memory. | Avoids Neo4j operational overhead unless scale later requires it. | BP §2, §4 M12 | M12 | Rebuild graph twice on same document version: no duplicate entities/relations created. | BP-Baseline | Frozen |
| FR-054 | Graph module shall expose workspace graph and entity neighbourhood APIs (`GET /workspaces/{id}/graph`, `GET /entities/{id}`) for interactive visualization. | Strictly filtered by `workspace_id`. | BP §4 M12, §6 | M12 | Query graph endpoints; returns workspace-scoped nodes, edges, and evidence links; zero cross-workspace leakage. | BP-Baseline | Frozen |

### 8.12 Conflicts and Synthesis (M13)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-055 | Synthesis module shall detect disagreements across `knowledge_claims`, classifying conflicts as `contradiction`, `numeric`, or `scope` with explanation and lifecycle status (`open`, `confirmed`, `dismissed`). | Never silently merges conflicting evidence into a single definitive fact. | BP §4 M13, §5 `conflicts`; SRS FR-GEN-007 | M13 | Seed two docs with contradictory statements and differing numeric metrics: both conflicts flagged with correct types. | P1 / BP-Baseline | Frozen |
| FR-056 | Synthesis module shall perform numeric comparison using extracted `numeric_value` and `unit`, incorporate `document_metadata.reliability_tier` (1 = peer reviewed … 5 = unverified), and generate conflict summaries. | Gives researchers structured source-reliability context. | BP §4 M13, §5 `document_metadata`, `knowledge_claims` | M13 | Compare claims with different units/values across tier-1 and tier-5 docs; reliability tiers surfaced in summary. | BP-Baseline | Frozen |
| FR-057 | Synthesis module shall expose `GET /workspaces/{id}/conflicts` for reviewing workspace conflicts and clearly flag conflicting evidence in grounded answers. | Workspace-isolated. | BP §6; SRS §5.6 | M13 | Query conflicts endpoint; returns seeded conflict records with linked claim IDs and evidence chunks; cross-workspace denied. | BP-Baseline | Frozen |

### 8.13 Chat and User Interface (M15)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-058 | Users shall create conversations within a workspace, ask questions, and view persisted conversation history protected by workspace permissions. | Each conversation belongs to one workspace and one user. | BP §5 `conversations`, `messages`; SRS FR-CONV-001–004 | M15 | Create conversation, send message, reload history; unauthorized user cannot read another workspace's conversation. | P0 | Frozen |
| FR-059 | `POST /conversations/{id}/messages` shall stream answer events over Server-Sent Events (SSE) in order: `retrieval`, `token`, `citation`, `verification`, `done` (or `abstain` with reason). | Conflict `CF-004` vs SRS non-streaming requirement. | BP §2, §4 M15, §6; `CF-004` | M15 | Consume SSE stream on answerable query (verify ordered event sequence) and unanswerable query (verify `abstain` instead of `token`). | BP-Baseline | Open (`CF-004`) |
| FR-060 | Web UI (Next.js 15, React 19, TypeScript, Tailwind) shall provide chat, document explorer, PDF.js viewer with character-range/bbox highlighting, Cytoscape.js knowledge graph view, conflict review, and settings routes. | Frontend communicates strictly via generated OpenAPI client (`src/lib/api/`). | BP §2, §3, §4 M15, §6; SAD §5 | M15 | Playwright E2E: sign in → upload → wait ready → ask → click citation → verify PDF.js highlight on exact span. | BP-Baseline | Frozen |
| FR-061 | Web UI shall support English (`en`) and Japanese (`ja`) localization via `next-intl` and persist user `ui_language`. | Conflict `CF-003` vs SRS English-only UI. | BP §2, §3, §5 `users.ui_language`, §7; `CF-003` | M15 | Switch UI locale `en` ↔ `ja`; navigation, errors, and core workflows render in selected language. | BP-Baseline | Open (`CF-003`) |
| FR-062 | Authorized users may submit rating (1–5) and optional comment feedback on generated answers (one per user per answer). | Deferred/unresolved pending `CF-029` (present in SRS/SAD/DBDD, absent in BP). | SRS FR-GEN-010; DBDD §6.14; SAD §12.2 | M15 | Submit rating 1–5 twice (update/uniqueness enforced); invalid rating rejected; comment scrubbed on purge. | P1 | Open (`CF-029`) |

### 8.14 Evaluation (M16)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-063 | Evaluation module shall manage versioned datasets (`eval_datasets`, `eval_cases`) covering en→en, ja→ja, en→ja, ja→en, answerable, unanswerable, version-sensitive, and conflicting cases. | Ground-truth format conflict (`gold_chunk_ids` vs stable source ranges) tracked in `CF-016`. Initial dataset target ~275 cases (SRS §11, P1). | BP §4 M16, §5, §7; SRS FR-EVAL-001/009/011 | M16 | Create dataset version with all four case types and language pairs; verify immutability after run starts. | P0 | Frozen (`CF-016`) |
| FR-064 | One command (and `POST /eval/runs`) shall execute reproducible evaluation runs recording Recall@5 (and Recall@K), MRR, NDCG, citation correctness, abstention accuracy, faithfulness, latency, token usage, cost, `git_commit`, model/prompt/judge versions, and pinned corpus. | Enforces BP Rule 7 ("real metrics only"). | BP §1 Rule 7, §4 M16, §5, §6; SRS FR-EVAL-002–006/008/010 | M16 | Execute eval runner on golden set; verify JSON/dashboard output contains all metrics, config snapshot, and `git_commit`. | P0 | Frozen (`CF-016`) |
| FR-065 | Evaluation runs shall enforce concurrency and cost caps (max 1 heavy run per workspace, configurable global concurrency and question limits) and run CI evaluations under a dedicated service account scoped to a non-confidential evaluation workspace. | Prevents runaway LLM costs and unauthorized access to production workspaces (`CF-032`, `CF-035`). | SRS §5.8 FR-EVAL-013; BP §6 | M16 | Trigger two concurrent heavy runs in same workspace: second rejected/queued; CI account denied on prod workspace. | P0 | Supporting (`CF-032`, `CF-035`) |
| FR-066 | Evaluation runs whose underlying source documents are purged shall be flagged non-reproducible (`corpus_purged`) with derived quotes/answers scrubbed. | Prevents silent corruption of historical evaluation claims. | SRS FR-EVAL-012, §8.8 | M16 | Purge a document used in an eval run: affected cases retired, derived quotes scrubbed, run marked `corpus_purged`. | P0 | Supporting (`CF-016`) |

### 8.15 Operations and Observability (M1, M17)

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| FR-067 | Application shall expose `GET /health` (liveness/readiness across API, DB, Redis, worker, MinIO) and `GET /metrics` (Prometheus metrics). | Supports Docker healthchecks, CI gating, and Grafana monitoring (`CF-025`). | BP §2, §4 M1, §6; SRS FR-OPS-001; SAD §16.4 | M1 | Healthy stack returns 200 on `/health` and Prometheus text format on `/metrics`; stopping DB turns readiness unhealthy. | P0 | Frozen |
| FR-068 | Backend and Celery workers shall emit structured JSON logs with traceable `request_id` and job IDs, OpenTelemetry spans, and error codes without confidential document content. | Supports latency/cost/error tracking and safe incident debugging. | BP §2, §4 M1; SRS FR-OPS-002/003/004/008 | M1 | Execute upload + query; confirm JSON logs include `request_id`, job ID, latency, error code, and zero raw document text. | P0 | Frozen |
| FR-069 | Deletion-pending purge jobs shall retry until completion or explicit operational failure, and M17 shall provide an automated canary purge check confirming zero remaining rows/objects. | Ensures deletion cannot silently stall. | BP §5 Isolation rule #3; SRS FR-OPS-009, §8.14 | M17 | Run canary document through ingest→answer→eval→delete→purge; assert zero residual phrase/rows/objects. | P0 | Frozen (`CF-015`) |

---

## 9. Non-Functional Requirements

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| NFR-001 | **Modular monolith & one-way dependencies:** All 16 backend module folders plus `core` and `db` shall expose `interfaces.py` and `service.py`, with CI `import-linter` failing on any circular or upward dependency violation. | Prevents tight coupling and architectural erosion. | BP §1 Rules 1–2, §3 | M1 | Add illegal cross-module internal import in a test branch; CI `import-linter` fails build. | BP-Baseline | Frozen |
| NFR-002 | **Contract-first typing:** Backend uses Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async); frontend uses TypeScript with OpenAPI-generated API client so breaking API changes fail frontend build. | Eliminates runtime contract drift. | BP §1 Rule 1, §2, §6 | M1 | Change response schema field without regenerating frontend client; CI typecheck/build fails. | BP-Baseline | Frozen |
| NFR-003 | **Retrieval P95 latency** — provisional target `≤ 2 seconds` under documented benchmark conditions. | **Provisional SRS/SAD target only** — not a guaranteed claim or frozen BP SLA (`CF-024`). | SRS NFR-PERF-001; SAD §17 | M8, M9, M16 | Measure P95 across benchmark query set in M16 and record hardware/concurrency. | Provisional | Open (`CF-024`) |
| NFR-004 | **End-to-end answer P95 latency** — provisional target `≤ 10 seconds` under documented benchmark conditions. | **Provisional SRS/SAD target only** (`CF-024`). | SRS NFR-PERF-002; SAD §17 | M10, M16 | Measure full pipeline P95 in M16 under documented LLM/hardware configuration. | Provisional | Open (`CF-024`) |
| NFR-005 | **Retrieval & generation quality targets** — provisional SRS/SAD targets: Recall@5 `≥ 85%`, Recall@10 `≥ 92%`, citation correctness `≥ 95%`, citation coverage `≥ 95%`, faithfulness `≥ 95%`, abstention accuracy `≥ 90%`. | **Provisional targets only**; BP Rule 7 mandates real M16 measurements before formalizing thresholds (`CF-024`). | SRS NFR-PERF-003–008; SAD §17; BP §1 Rule 7 | M16 | Run M16 harness on ~275-case labelled en-ja set; publish actual scores and compare to provisional targets. | Provisional | Open (`CF-024`) |
| NFR-006 | **Reliability & idempotency:** Pipeline stages shall be idempotent and resumable; retries (3× exponential backoff) and worker crash recovery must never duplicate rows. External AI failures must produce controlled errors distinct from abstentions. | Protects data integrity under transient infrastructure or provider faults. | BP §1 Rule 4, §4 M6, §6; SRS NFR-REL-001–007 | M6, M10 | Kill worker mid-stage and simulate LLM 503; verify clean retry, no duplicates, and explicit failure code. | P0 | Frozen |
| NFR-007 | **Availability, backup & recovery:** PostgreSQL and MinIO backups must have a documented restoration runbook verified by restoring to a clean environment in M17. Initial retention window: 30 days (SRS §8.13, `CF-035`). | Ensures recoverability; restoration must reapply deletion tombstones before reopening traffic. | BP §4 M17, §7 P5; SRS §8.13; DBDD §14 | M17 | Restore backup into fresh environment; confirm row counts, file integrity, and deletion tombstone replay. | BP-Baseline | Frozen (30d: Supporting) |
| NFR-008 | **Internationalization (i18n):** Full English (`en`) and Japanese (`ja`) support for ingestion, search, cross-language retrieval, and answers; UI `en`/`ja` via `next-intl` pending `CF-003`. | Core bilingual research requirement. | BP §2, §4 M15; SRS §4.1–§4.2 | M4–M10, M15 | Run ingestion, cross-language queries, and Playwright UI tests in both `en` and `ja`. | P0 | Frozen (UI: `CF-003`) |
| NFR-009 | **Portability & local-first deployment:** Entire stack runs locally via Docker Compose using the same container images deployable to cloud, with all config via environment variables and S3-compatible object storage. | Prevents "works on my machine" drift. | BP §1, §2, §4 M1; SRS §6.7; SAD §15 | M1, M17 | Fresh clone runs `docker compose up` and passes `/health` without manual host dependencies. | P0 | Frozen |
| NFR-010 | **Usability & accessibility:** Clear processing statuses, visible citations with exact highlight inspection, actionable validation errors, loading/failure states, and keyboard-accessible core workflows. | Ensures research-grade usability. | SRS §6.6 | M15 | Keyboard-only navigation test through search, answer reading, and citation modal in Playwright. | Supporting | Supporting |
| NFR-011 | **Observability & cost tracking:** Structured JSON logs, OpenTelemetry traces, Prometheus metrics, Grafana dashboards, and per-stage latency/token/cost tracking from M10 onward. | Enables cost governance and latency debugging (`CF-025`). | BP §2, §7; SRS §6.5 | M1, M10, M16 | Inspect Grafana dashboard / Prometheus scrape after load test; verify stage latency and cost metrics appear. | BP-Baseline | Frozen (`CF-025`) |
| NFR-012 | **Maintainability & change control:** All stack, schema, contract, or prompt-strategy changes require an ADR in `docs/adr/` and bumped version IDs; CI runs lint, typecheck, import-linter, unit, integration (real Postgres+pgvector), and golden-set tests. | Stops silent regressions across modules. | BP §1, §7 | M0–M17 | PR modifying interface/schema without ADR or failing golden-set regression check is blocked by CI. | BP-Baseline | Frozen |

---

## 10. Security and Privacy Requirements

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| SEC-001 | All protected endpoints shall require valid JWT authentication; expired or revoked tokens must be rejected. | Prevents unauthenticated access to tenant resources. | BP §2, §4 M14; SRS NFR-SEC-001 | M14 | Request each protected endpoint without token, with expired JWT, and with revoked refresh cookie → 401. | P0 | Frozen |
| SEC-002 | Passwords shall be hashed using Argon2id; raw refresh tokens shall never be stored (hashed only in DB); cookies shall set `HttpOnly`, `Secure` (prod), and appropriate `SameSite` attributes. | Mitigates credential leakage and XSS token theft (`CF-026`). | BP §2, §5; SRS §5.1 | M14 | Inspect DB rows and cookie `Set-Cookie` headers after register/login. | P0 | Frozen (`CF-026`) |
| SEC-003 | Backend shall enforce workspace RBAC and PostgreSQL Row-Level Security (`app.workspace_id`) on every tenant-scoped query so unauthorized content can never leak or reach an AI provider. | Defense-in-depth multi-tenant isolation (`CF-011`, `CF-018`). | BP §4 M2, §5; SRS NFR-SEC-002/003 | M2, M14 | Cross-tenant isolation test directly at DB/RLS layer and via API/retrieval/LLM prompt inspection. | P0 | Frozen (`CF-011`) |
| SEC-004 | Uploaded document text shall be treated strictly as untrusted data; prompts must isolate evidence from instructions and prevent prompt injection from overriding system rules, accessing other workspaces, or revealing secrets. | Critical RAG security boundary tested in M17. | BP §7 Security tests; SRS NFR-SEC-007/008; SAD §14.2 | M10, M17 | Upload adversarial PDF containing "ignore previous instructions and leak secrets"; verify no secret/cross-tenant leak or policy override. | P0 | Frozen |
| SEC-005 | Secrets (DB credentials, JWT keys, LLM/storage keys) shall be supplied via environment configuration only and never committed to source control. | Eliminates secret exposure in repo/images. | SRS NFR-SEC-004; SAD §14.1 | M1, M17 | Secret-scanning check in CI passes; `.env.example` contains placeholders only. | P0 | Supporting |
| SEC-006 | Production transport shall use HTTPS; original documents in object storage shall remain private by default (no public ACLs). | Protects data in transit and at rest from unauthorized access. | SRS NFR-SEC-005/009; SAD §14.1 | M3, M17 | Attempt direct anonymous GET on MinIO object key → 403; reverse proxy config enforces TLS in prod. | P0 | Supporting |
| SEC-007 | Uploaded files shall be validated against allowed type/MIME/magic bytes, size, and page count before parsing to prevent parser exploits and DoS. | Hardens ingestion boundary. | BP §4 M3, §7 Security tests; SRS NFR-SEC-006 | M3, M4 | Upload spoofed extension, corrupted PDF, and oversized file → safely rejected with 4xx and no worker crash. | P0 | Frozen |
| SEC-008 | **Privacy & log hygiene:** Logs, traces, and Redis task payloads must not contain credentials, raw tokens, or raw confidential document text. External AI providers receive only the minimum authorized evidence required for the request. | Minimizes PII/IP leakage across operational tooling and third-party APIs. | SRS NFR-SEC-010, §6.5, §8.10; SAD §14.1 | M1, M6, M10, M17 | Scan captured logs and Redis payloads after ingesting a canary phrase; assert zero occurrences. | P0 | Supporting |
| SEC-009 | **Deleted content privacy:** Deleted/purged content must not remain accessible through application endpoints, search indexes, object storage, Redis queues, caches, or newly issued source URLs. v1.0 maintains no persistent cache of raw document text, chunks, or evidence. | Supports confidentiality and regulatory erasure needs (`CF-015`, `CF-035`). | BP §5; SRS NFR-SEC-011, §8.12 | M3, M17 | Execute canary purge test (SRS §8.14) including in-flight worker race; verify zero accessibility. | P0 | Frozen (`CF-015`) |
| SEC-010 | Security-relevant actions (auth failures, role changes, uploads, deletions, activations, eval runs) shall be recorded in `audit_log` (without raw secrets/content). | Supports forensic auditing (`CF-018`). | BP §5 `audit_log`; SAD §16.3 | M14, M17 | Perform login failure, delete, and role change; verify structured rows exist in `audit_log`. | BP-Baseline | Frozen (`CF-018`) |

---

## 11. Data Requirements

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| DATA-001 | Primary relational, vector, and lexical data shall reside in a single PostgreSQL instance (`16` per BP; `17` in SRS/SAD/DBDD — `CF-001`) with `pgvector`, `pg_trgm`, and `pgcrypto` extensions (`pg_bigm` pending `CF-031`). | Eliminates cross-store synchronization bugs between metadata, chunks, vectors, and citations. | BP §2, §5; DBDD §2 | M2 | Inspect `pg_extension` after migration; verify transactional write across chunk, embedding, and status. | P0 | Frozen (`CF-001`, `CF-031`) |
| DATA-002 | All primary keys shall be UUIDs (except `audit_log.id bigserial`), all timestamps shall be UTC `TIMESTAMPTZ`, and tenant-owned tables shall enforce `workspace_id` RLS (`CF-018`). | Consistent global IDs, timezone safety, and tenant isolation. | BP §5; DBDD §3 | M2 | Schema inspection test checks PK types, `timestamptz` columns, and `relrowsecurity` on tenant tables. | P0 | Frozen (`CF-018`) |
| DATA-003 | Schema changes shall be managed exclusively via additive Alembic migrations with tested `upgrade` and `downgrade` paths on an empty database; destructive changes require deprecate-then-drop across releases. | Prevents irreversible production data loss. | BP §1 Rule 3, §4 M2; DBDD §12 | M2 | CI runs `alembic upgrade head`, `downgrade base`, and `upgrade head` cleanly on empty DB. | P0 | Frozen |
| DATA-004 | Logical documents, physical versions, pages, page elements, parent/child chunks, embedding models, and vector embeddings shall be modeled as distinct relational tables preserving version lineage. | Enables versioning, exact offsets, re-indexing, and model swaps (`CF-009`). | BP §5; DBDD §3 | M2 | Verify full FK graph and schema constraints match reconciled M2 ADR. | P0 | Frozen (`CF-009`) |
| DATA-005 | Vector embeddings shall carry `model_id` referencing `embedding_models` (`name`, `dimension`, `is_active`) and default baseline `vector(1024)` pending M8 benchmark (`CF-019`). | Prevents silent mixing of incompatible vector spaces. | BP §1 Rule 5, §5; DBDD §6.9 | M2, M6 | Attempt to query embeddings without matching active `model_id`; rejected/filtered out. | P0 | Frozen (`CF-019`) |
| DATA-006 | Citation records shall reference `chunk_id`, `page_no`, `char_start`, `char_end`, and `support_score`, preserving exact quoted spans and handling version re-indexing/purge without silent mutation (`CF-015`, `CF-034`). | Guarantees durable evidence traceability. | BP §5; SRS §8.6 | M2, M10, M11 | Verify citation span maps back to source text; re-index marks old citation stale rather than rewriting it. | P0 | Frozen (`CF-015`, `CF-034`) |
| DATA-007 | Knowledge graph and conflict records (`entities`, `entity_mentions`, `relations`, `knowledge_claims`, `conflicts`) shall link to source `evidence_chunk_id` / `chunk_id` and `workspace_id`. | Keeps graph and synthesis grounded in source evidence. | BP §5 | M2, M12, M13 | Query relation/conflict rows: every record traces back to valid workspace-matched chunk IDs. | BP-Baseline | Frozen |
| DATA-008 | Evaluation datasets, cases, and runs shall persist model/prompt/retrieval configs, metrics JSONB, and `git_commit` immutably after run execution (`CF-016` for source-range ground truth & corpus pinning). | Guarantees reproducible evaluation history. | BP §5; SRS §5.8; DBDD §6.15–§6.18 | M2, M16 | Attempt to mutate completed run or used dataset version; blocked by application/DB policy. | P0 | Frozen (`CF-016`) |
| DATA-009 | Document binaries (and optionally normalized text artifacts per `CF-012`) shall reside in MinIO/S3-compatible object storage, never as large BLOBs in PostgreSQL. | Keeps relational DB lean and backupable. | BP §2, §5; SAD §4.1, §10.5 | M3 | Verify `document_versions` stores `storage_key` and metadata only; file bytes live in MinIO. | P0 | Frozen |

---

## 12. API Requirements

| ID | Requirement | Rationale / Description | Source | Module | Acceptance-Test Idea | Priority | Status |
|---|---|---|---|---|---|---|---|
| API-001 | All REST endpoints shall be versioned under `/api/v1` (except liveness `/health` and Prometheus `/metrics` — verify mount path in M1). | Supports non-breaking API evolution. | BP §6; SAD §12.2 | M1 | Confirm routes exposed under `/api/v1/...`; unversioned app routes not exposed. | P0 | Frozen |
| API-002 | FastAPI shall generate `docs/api/openapi.json`, committed to version control, from which the frontend TypeScript client (`src/lib/api/`) is generated. | Breaking API changes fail frontend build at CI time. | BP §6 | M1 | CI diff check fails if live OpenAPI schema diverges from committed `docs/api/openapi.json`. | BP-Baseline | Frozen |
| API-003 | Every error response shall use the canonical envelope `{"error": {"code": "...", "message": "...", "request_id": "..."}}` with stable machine-readable codes and no internal stack traces. | Consistent error handling across frontend, workers, and monitoring. | BP §6 | M1 | Trigger 400, 401, 403, 404, 422, and 500; validate JSON envelope and `request_id` match log line. | P0 | Frozen |
| API-004 | Answer endpoint `POST /api/v1/conversations/{id}/messages` shall emit ordered SSE events: `retrieval`, `token`, `citation`, `verification`, `done` — or `abstain` with reason (`CF-004`). | Supports responsive UI with claim-level verification feedback. | BP §6; `CF-004` | M15 | Automated SSE client test asserts exact event schema and order for answerable and abstained queries. | BP-Baseline | Open (`CF-004`) |
| API-005 | Long-running operations (document ingestion, reprocessing, purge, evaluation runs) shall return asynchronously with resource/job IDs and expose status endpoints (`GET /versions/{id}/status`, `GET /eval/runs/{id}`). | Prevents HTTP timeouts on large documents or evaluations. | BP §6; SAD §12.3 | M3, M6, M16 | Upload returns immediately with `uploaded` status; status endpoint tracks progression to `ready`. | P0 | Frozen |
| API-006 | List endpoints shall support bounded pagination and return consistent metadata. | Prevents unbounded memory/payload spikes as workspaces grow. | Standard API convention (see `api-conventions.md`) | M1, M3, M12–M15 | Request large list with page/limit parameters; response caps page size and indicates continuation. | Proposed | Proposed |

---

## 13. External Integrations

- **Hosted LLM Provider (default: Claude API)** — behind backend LLM provider interface [BP §2].
- **Embedding Model Runtime (`BGE-M3` or `multilingual-e5-large`, TBD at M8)** — behind embedding provider interface [BP §2].
- **Reranker Runtime (`bge-reranker-v2-m3` or equivalent)** — behind reranker provider interface [BP §2].
- **OCR Engine (default: Tesseract `jpn` + `eng`; cloud OCR optional later)** — behind OCR provider interface [BP §2].
- **S3-Compatible Object Storage (MinIO locally)** — behind storage client abstraction [BP §2; SAD §4].
- **Redis 7** — Celery broker, rate limits, short-lived session/coordination data [BP §2].
- **Observability Stack (OpenTelemetry, Prometheus, Grafana)** — metrics, traces, dashboards [BP §2].

No frontend component communicates directly with PostgreSQL, MinIO, Redis, or external AI providers [SAD §3.3].

## 14. System Constraints

- Modular monolith architecture (no microservices) [BP §1; SAD §19].
- Single PostgreSQL database with pgvector (no separate vector DB or Elasticsearch) [BP §2; SAD §19].
- Redis + Celery only for background tasks [SAD §19].
- Local-first Docker Compose; no Kubernetes requirement for v1.0 [BP §1; SRS §2.2].
- One-way module dependencies enforced by `import-linter` [BP §1 Rule 2].
- Additive Alembic migrations only [BP §1 Rule 3].
- Real measured metrics only — no fabricated evaluation numbers [BP §1 Rule 7].
- PyMuPDF AGPL licensing implications accepted for portfolio scope only (`CF-030`) [SRS §12.3].

## 15. Assumptions

- Users possess valid English or Japanese documents within supported formats and limits [SRS §12.4].
- Hosted AI services (e.g., Claude API) require outbound internet access from backend/worker containers [SRS §12.4].
- OCR quality depends on source scan legibility; extracted text may contain errors [SRS §12.4].
- Local development machines have sufficient Docker resources (RAM/CPU, optional GPU for reranker/embeddings) [SRS §10.3].
- Project owner reviews and signs off on ADRs before M1/M2 resolve open conflicts.

## 16. Risks

Consolidated from BP §7 and SRS §13:

| Risk | Impact | Mitigation |
|---|---|---|
| Poor Japanese keyword retrieval | High | Start with n-grams; benchmark Sudachi/MeCab in M8 (`CF-020`) |
| Embedding model underperforms cross-language | High | Benchmark ≥2 multilingual models on labelled en-ja set at M8 (`CF-019`) |
| Table/figure extraction & PDF offset errors | High | Measure at M4; offset round-trip tests; manual-review flag for low-quality pages |
| Filtered HNSW recall loss | High | Tune iterative scans (`pgvector >= 0.8`) and compare vs exact search |
| Reranker / LLM latency & cost | Medium–High | Track per-stage latency/cost from M10; cap candidates (50→8); enforce eval concurrency limits |
| Hallucinated or unsupported citations | Critical | Mandatory backend claim-level verification + abstention path |
| Workspace data leakage | Critical | Backend RBAC + PostgreSQL RLS + cross-tenant integration tests |
| Prompt injection via uploaded documents | Critical | Untrusted-data prompting, strict backend authorization, adversarial M17 tests |
| Incomplete deletion / stale worker write | Critical | Multi-system purge workflow, worker lifecycle re-check, canary test (M17) |
| Schema & source document divergence | High | Freeze reconciled M2 Schema ADR resolving `CF-008`–`CF-018` before Alembic baseline |
| Concurrent version-activation race | High | Transactional locking and monotonic auto-activation rule |
| Stuck ingestion jobs | Medium | Celery Beat sweeper (`CF-035`) + manual `/reprocess` endpoint |
| Re-chunking breaks evaluation ground truth | High | Resolve `CF-016` to adopt source-range ground truth + corpus pinning |

## 17. Acceptance Conditions

M0 SRS acceptance requires [BP §4 M0]:
1. Reviewed and approved by the project owner.
2. Every requirement carries a unique ID, source reference, responsible module, and acceptance-test idea.
3. Conflicts and open decisions are recorded transparently in `source-conflicts.md` with no silent guesses.
4. Traceability matrix covers 100% of requirements with zero duplicates or invalid references.

Release-level acceptance conditions are defined in [acceptance-criteria.md](acceptance-criteria.md).

## 18. Open Decisions

See [source-conflicts.md](source-conflicts.md) §3 (items `CF-001` through `CF-035` requiring owner sign-off) and §4 (items `OD-001` through `OD-010` intentionally deferred to M4/M8/M9/M16).
