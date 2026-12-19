# KIZUNA — Source Conflict Register and Open Decisions

**Document ID:** KIZUNA-M0-CONFLICTS-001  
**Version:** 1.0  
**Status:** Draft for Project Owner Review  
**Scope:** M0 — Specification and Architecture

## 1. Purpose and Authority Rules

This register records all identified contradictions, structural divergences, outdated statements, gaps, and unresolved decisions across the four project source documents:

| Alias | File | Version / Date | Role |
|---|---|---|---|
| **BP** | `Kizuna technical blueprint.pdf` | Dec 18, 2026 (19 pages) | **Primary authoritative source** for frozen decisions, module architecture, stack, schema baseline, and milestone gates |
| **SRS** | `KIZUNA SRS 1.2.docx` | v1.2, Dec 7, 2026 (29 pages) | Supporting reference — pending project owner approval |
| **SAD** | `KIZUNA SAD.docx` | v1.0, undated (28 pages; cites SRS v1.0) | Supporting reference — pending project owner approval |
| **DBDD** | `KIZUNA Database Design.docx` | v1.0, undated (23 pages) | Supporting reference — pending project owner approval |

### Conflict-Handling Rules

1. **Primary blueprint precedence:** Where `BP` establishes a frozen choice, it governs the M0 baseline while conflicting statements from supporting documents remain explicitly documented here.
2. **No silent discarding:** Requirements present in supporting documents that do not directly contradict `BP` are preserved with their original source citations and status markers.
3. **No silent resolution:** Ambiguities, missing fields, and conflicts affecting implementation are not silently invented or merged; they are marked **Open** or **Proposed Resolution — Requires Approval**.
4. **No premature freezing:** Decisions intentionally left open for benchmarking (e.g., embedding model selection, Sudachi tokenization vs n-grams, reranker deployment, filtered HNSW parameters) remain open.

---

## 2. Summary Register

| ID | Topic | Sources Involved | Severity | Status | Approval Required |
|---|---|---|---|---|---|
| CF-001 | PostgreSQL version (16 vs 17) | BP, SRS, SAD, DBDD | Medium | **RESOLVED** (PG 16 verified 2026-12-19) | Approved (owner) |
| CF-002 | Next.js version (15 vs 16) | BP, SAD, SRS | Medium | Open (BP governs provisionally) | Yes |
| CF-003 | Japanese UI localization (`en`/`ja` vs English-only) | BP, SRS, SAD, DBDD | High | Open (BP governs provisionally) | Yes |
| CF-004 | Answer streaming via SSE vs non-streaming | BP, SRS, SAD | High | Open (BP governs provisionally) | Yes |
| CF-005 | Platform scope: 18 modules incl. KG, conflicts, evidence vs 9-module core RAG | BP, SRS, SAD, DBDD | Critical | Open (BP governs provisionally) | Yes |
| CF-006 | Supported file formats and upload limits (50 MB, 500 pages) | BP, SRS, SAD, DBDD | Medium | Open — Proposed Reconciliation | Yes |
| CF-007 | Layout/table parsing (`Docling`) and `BeautifulSoup` | BP, SRS, SAD | Medium | Open (BP governs provisionally) | Yes |
| CF-008 | Workspace role naming (`editor` vs `contributor`) | BP, SRS, SAD, DBDD | High | Unresolved | Yes |
| CF-009 | Database schema divergence (28 BP tables vs 18 DBDD tables) | BP, DBDD, SRS | Critical | Open (BP governs; DBDD details preserved for ADR) | Yes |
| CF-010 | Messages vs separate Answers table and Claim-level Citations | BP, DBDD, SRS | High | Open (BP governs provisionally) | Yes |
| CF-011 | Row-Level Security (RLS) vs application-layer filtering | BP, DBDD, SRS | High | Open (BP governs provisionally) | Yes |
| CF-012 | Normalized text storage & offset anchor (`pages.text` vs object storage artifact) | BP, SRS, DBDD | High | Unresolved | Yes |
| CF-013 | Document/version status enums and active-version policy | BP, SRS, SAD, DBDD | High | Open — Proposed Reconciliation | Yes |
| CF-014 | Duplicate checksum constraint vs failed/deleted re-upload | BP, SRS, DBDD | High | Unresolved | Yes |
| CF-015 | Citation deletion / tombstone policy vs `ON DELETE RESTRICT` | BP, SRS, DBDD | High | Unresolved | Yes |
| CF-016 | Evaluation ground truth (chunk UUIDs vs stable source ranges) & corpus purging | BP, SRS, DBDD | High | Unresolved | Yes |
| CF-017 | Per-document permissions (`document_permissions`) vs workspace-only RBAC | BP, SRS, SAD, DBDD | Medium | Open (BP governs provisionally) | Yes |
| CF-018 | Missing `workspace_id` on `eval_*` and `audit_log` vs universal RLS rule | BP, SRS, DBDD | High | Unresolved (internal BP gap) | Yes |
| CF-019 | Embedding model selection and hardcoded `vector(1024)` | BP, SRS, SAD, DBDD | Medium | Open (benchmark-gated at M8) | Yes (at M8) |
| CF-020 | Japanese lexical search (n-grams first vs Sudachi P0) | BP, SRS, SAD, DBDD | Medium | Open (benchmark-gated at M8) | Yes (at M8) |
| CF-021 | Automatic query translation variant | BP, SAD, SRS | Medium | Unresolved | Yes |
| CF-022 | Default LLM provider (`Claude API` vs unspecified hosted LLM) | BP, SRS, SAD, DBDD | Low | Open (BP governs provisionally) | Yes |
| CF-023 | REST API endpoint paths and missing SRS endpoints | BP, SAD, SRS | High | Open (BP governs provisionally) | Yes |
| CF-024 | Numerical performance/quality targets & operational constants | BP, SRS, SAD | Medium | Open (provisional targets only) | Yes (at M16) |
| CF-025 | Observability stack (OTel, Prometheus, Grafana) & Nginx | BP, SRS, SAD | Low | Open (BP governs provisionally) | Yes |
| CF-026 | Password hashing (`Argon2id`) & rotating refresh tokens | BP, SRS, SAD, DBDD | Low | Open (BP governs provisionally) | Yes |
| CF-027 | Repository directory structure | BP, SAD | Medium | Open (BP governs provisionally) | Yes |
| CF-028 | Documented baseline status, version numbers, and DBDD table-count typo | BP, SRS, SAD, DBDD | Low | Documentation discrepancy | Yes |
| CF-029 | Feedback feature (`feedback` table & endpoint) | BP, SRS, DBDD, SAD | Low | Unresolved | Yes |
| CF-030 | PyMuPDF AGPL licensing & Docling/OCR licensing review | BP, SRS | Medium | Open (SRS accepts PyMuPDF AGPL) | Yes |
| CF-031 | `pg_bigm` extension listed in BP table but omitted from BP SQL | BP, DBDD | Low | **RESOLVED** (deferred to M8) | Approved (owner) |
| CF-032 | `POST /eval/runs` "admin only" scope (global vs workspace admin) | BP, SRS | Medium | Unresolved | Yes |
| CF-033 | `document_versions` metadata fields (`original_filename`, `mime_type`, `created_by`, etc.) | BP, DBDD, SRS | Medium | Unresolved | Yes |
| CF-034 | Re-indexing behavior (atomic generation swap vs stale citation marking) | BP, SRS | High | Unresolved | Yes |
| CF-035 | Operational security/purge details (60s presigned URL TTL, 30-day backups, Celery Beat sweeper) | BP, SRS, DBDD | Medium | Open — Supporting Requirement | Yes |

---

## 3. Detailed Conflict Records

### CF-001: PostgreSQL Version
- **Sources:** BP (§2, §5), SRS (§5.5, §12.1), SAD (§4, §4.1), DBDD (Header, §2.1, §15, §16.1).
- **Description:** BP specifies **PostgreSQL 16**. SRS, SAD, and DBDD specify **PostgreSQL 17**. Additionally, SRS (§5.5) requires **pgvector ≥ 0.8** with iterative HNSW scans; BP does not specify a pgvector version number.
- **Impact:** Docker base image pinning, Alembic migration compatibility, pgvector iterative scan availability, and `pg_bigm` extension package availability (see `CF-031`).
- **Project Owner Decision (2026-12-19):** **PostgreSQL 16** is the approved major version, conditional on `pgvector >= 0.8.0` and `hnsw.iterative_scan` support. Actual image digest and extension version must be pinned and recorded.
- **Verification Evidence (2026-12-19):**
  - Container/image: `kizuna-postgres-1`, `pgvector/pgvector:pg16` (`sha256:e6d8e5e37ceb25639628e11ca011b90ff6f2b7beb9c2698b2575f3b0038a4c30`).
  - `SELECT version();` → `PostgreSQL 16.16 (Debian 16.16-1.pgdg13+1) on x86_64-pc-linux-gnu`.
  - Pre-M2 DB state (no migration run): `pg_extension` returned `0 rows` for `vector`; `SHOW hnsw.iterative_scan;` returned `unrecognized configuration parameter` because M2 has not executed `CREATE EXTENSION vector` yet.
  - Available extensions (`pg_available_extensions`): `vector 1.0.0`, `pg_trgm 1.6`, `pgcrypto 1.3` (`pg_bigm` absent).
  - Transactional verification (`BEGIN; CREATE EXTENSION vector; ...; ROLLBACK;`, DB left empty): `extversion = 1.0.0` (≥ 0.8.0) and `hnsw.iterative_scan = strict_order` (valid setting, no error). Post-rollback check confirmed `0 rows`.
- **Current Status:** **RESOLVED** (technical condition satisfied; pin image digest `sha256:e6d8e5e37ceb25639628e11ca011b90ff6f2b7beb9c2698b2575f3b0038a4c30` / `pgvector 1.0.0` in M2).
- **Approval Required:** Approved by Project Owner (2026-12-19).

### CF-002: Next.js Version
- **Sources:** BP (§2), SAD (§4), SRS (§12.1).
- **Description:** BP specifies **Next.js 15** (with React 19, TypeScript, Tailwind CSS, `next-intl`, PDF.js, Cytoscape.js). SAD specifies **Next.js 16**. SRS leaves the version unspecified.
- **Impact:** Frontend scaffold and dependency lockfile in M1; compatibility with React 19, `next-intl`, PDF.js, and Cytoscape.js.
- **Current Status:** Open; **BP (Next.js 15)** is recorded as primary provisionally.
- **Proposed Resolution:** Pin version at M1 after checking library compatibility and record via ADR if moving to Next.js 16.
- **Approval Required:** Yes.

### CF-003: Japanese UI Localization
- **Sources:** BP (§2, §4 M15, §5 `users.ui_language`, §7), SRS (§2.2, §4.3, §6.6), SAD (§5), DBDD (§6.1).
- **Description:** BP includes **English and Japanese UI** (`next-intl`, `src/messages/ (en, ja)`, `users.ui_language CHECK (ui_language IN ('en','ja'))`, Playwright E2E in both UI languages). SRS explicitly marks Japanese UI localization **out of scope** for v1.0 ("English-only UI"). SAD and DBDD do not include `next-intl` or `ui_language`.
- **Impact:** Affects M2 (`users.ui_language`), M15 frontend architecture, translation message bundles, and E2E test scope.
- **Current Status:** Open; **BP (both `en` and `ja` UI)** is primary baseline.
- **Proposed Resolution:** Confirm with project owner that BP supersedes SRS §2.2/§4.3; update SRS if frozen.
- **Approval Required:** Yes.

### CF-004: Answer Streaming via SSE
- **Sources:** BP (§2, §3, §4 M15, §6), SRS (§2.2, §5.6, §5.7), SAD (§12).
- **Description:** BP mandates **Server-Sent Events (SSE)** streaming for `POST /conversations/{id}/messages` with ordered events: `retrieval`, `token`, `citation`, `verification`, `done` (or `abstain`). SRS explicitly marks real-time answer streaming **out of scope** ("Answers must be validated before being presented as complete"). SAD specifies REST only.
- **Impact:** Affects M10, M15, API contracts, frontend client generation, and UX for displaying unverified streamed tokens prior to `verification` events.
- **Current Status:** Open; **BP (SSE streaming)** is primary baseline.
- **Proposed Resolution:** Adopt BP SSE contract; ensure UI clearly marks streamed text as pending verification until `verification`/`done` completes (or buffers claims per ADR before M10/M15).
- **Approval Required:** Yes.

### CF-005: Platform Scope (18 Modules vs 9 Modules)
- **Sources:** BP (§1, §3, §4, §5, §7), SRS (§2.1, §5.6 FR-GEN-007), SAD (§6.3, §10.2, §18), DBDD (§5).
- **Description:** BP explicitly freezes **full platform scope: all 18 modules (M0–M17)** including Knowledge Graph (M12: NetworkX + Cytoscape.js), Conflicts & Synthesis (M13: numeric comparisons, reliability tiers, conflict records), Evidence Inspection (M11: retrieval traces, character-level viewer highlights), and Chat UI (M15). SRS includes citation inspection and a `conflicting_evidence` flag only (no KG or synthesis). SAD lists 9 backend modules (`authentication`, `workspace`, `documents`, `ingestion`, `retrieval`, `generation`, `citations`, `evaluation`, `feedback`). DBDD models 18 tables covering only core RAG.
- **Impact:** Drives repository structure, database schema, API surface, frontend routes, and milestone roadmap.
- **Current Status:** Open; **BP (all 18 modules M0–M17)** is primary baseline.
- **Proposed Resolution:** Formally retire outdated 9-module scope in SAD upon owner approval.
- **Approval Required:** Yes.

### CF-006: Supported Document Formats and Upload Limits
- **Sources:** BP (§2, §4 M3/M4, §5, §7), SRS (§2.1, §4.4, §4.5, §5.2), SAD (§4, §7.2), DBDD (§6.6).
- **Description:** BP describes PDF ingestion (PyMuPDF, Docling, Tesseract OCR, PDF.js viewer, 50-page English and Japanese PDFs in P1) and does not specify max file size or max page count. SRS and SAD explicitly include **PDF (`.pdf`), Markdown (`.md`), TXT (`.txt`), and HTML (`.html`, `.htm`)** plus upload limits (**50 MB max file size, 500 max PDF pages**).
- **Impact:** M3 upload validation, M4 extractor architecture, and M15 viewer behavior for non-PDF formats.
- **Current Status:** Open — Proposed Reconciliation.
- **Proposed Resolution:** Keep PDF as primary M4/M15 target per BP; retain SRS multi-format requirements (`.md`, `.txt`, `.html`/`.htm`) and limits (50 MB / 500 pages) as explicitly sourced supporting requirements pending confirmation.
- **Approval Required:** Yes.

### CF-007: Layout/Table Parsing (`Docling`) and `BeautifulSoup`
- **Sources:** BP (§2), SRS (§10.2), SAD (§4, §7.2).
- **Description:** BP specifies **PyMuPDF primary, Docling for layout and tables**, and pluggable OCR (Tesseract default). Neither SRS nor SAD mentions Docling; SAD mentions **BeautifulSoup** for HTML parsing.
- **Impact:** M4 dependencies, container image size, memory/CPU footprint, and table/figure extraction design.
- **Current Status:** Open; **BP (PyMuPDF + Docling + pluggable OCR)** is primary baseline. BeautifulSoup retained only if HTML ingestion (CF-006) is confirmed.
- **Proposed Resolution:** Confirm Docling + PyMuPDF and decide whether HTML/BeautifulSoup is in v1.0.
- **Approval Required:** Yes.

### CF-008: Workspace Role Naming (`editor` vs `contributor`)
- **Sources:** BP (§5 `workspace_members`), SRS (§3.1–§3.3), SAD (§11.2), DBDD (§6.4, §8.1).
- **Description:** BP defines `role CHECK (role IN ('owner','admin','editor','viewer'))`. SRS, SAD, and DBDD consistently define `owner`, `admin`, `contributor`, `viewer`. Additionally, SRS defines a detailed 18-action permission matrix (including separate evaluation permissions), whereas BP does not define a per-action role matrix.
- **Impact:** M2 `CHECK` constraint, M14 RBAC policy, API authorization tests, and frontend role UI.
- **Current Status:** Unresolved.
- **Proposed Resolution:** Project owner selects one canonical role label (`editor` or `contributor`) prior to M2 migration. Until decided, M0 notes both and uses `owner | admin | editor | viewer` as BP baseline with a mapping note to `contributor`.
- **Approval Required:** Yes.

### CF-009: Database Schema Divergence (28 BP Tables vs 18 DBDD Tables)
- **Sources:** BP (§5), DBDD (§5, §6).
- **Description:** BP defines **28 tables**, whereas DBDD defines **18 tables** (9 shared names, 6 renamed equivalents, 13 only in BP, 3 only in DBDD: `9+6+13=28`, `9+6+3=18`).
  - **Only in BP (13 tables):** `document_metadata`, `document_permissions`, `pages`, `page_elements`, `embedding_models`, `retrieval_traces`, `claims`, `entities`, `entity_mentions`, `relations`, `knowledge_claims`, `conflicts`, `audit_log`.
  - **Only in DBDD (3 tables):** `answers` (BP stores assistant turns in `messages`), `feedback`, `evaluation_results`.
  - **Renamed equivalents (6 pairs):** `refresh_tokens` ↔ `auth_sessions`, `processing_jobs` ↔ `ingestion_jobs`, `chunks` ↔ `document_chunks`, `eval_datasets` ↔ `evaluation_datasets`, `eval_cases` ↔ `evaluation_questions`, `eval_runs` ↔ `evaluation_runs`.
  - BP `document_versions` omits `original_filename`, `file_extension`, `mime_type`, `created_by`, `indexed_at` (present in DBDD).
  - DBDD enforces composite FK `(current_version_id, id) → (document_versions.id, document_versions.document_id)`; BP uses single-column FK.
  - Naming convention: DBDD mandates explicit constraint/index names (`idx_*`, `uq_*`, `ck_*`, `fk_*`); BP uses shorter index names (`chunks_fts_en`, `chunks_trgm`, `chunks_ws_ver`, `chunk_emb_hnsw`).
- **Impact:** Blocks M2 schema freeze until reconciled.
- **Current Status:** Open; **BP §5 is primary structural baseline**, while DBDD constraints (e.g., composite FK, `original_filename`, `mime_type`, `feedback`) are cataloged for reconciliation.
- **Proposed Resolution:** Produce a reconciled M2 Schema ADR before writing Alembic baseline migration.
- **Approval Required:** Yes.

### CF-010: Messages vs Separate Answers Table & Claim-Level Citations
- **Sources:** BP (§5 `messages`, `claims`, `citations`), DBDD (§6.11–§6.13 `messages`, `answers`, `citations`), SRS (§5.6).
- **Description:** BP stores both `user` and `assistant` turns in `messages` (`role IN ('user','assistant')`), links `claims` (`verification IN ('supported','partial','unsupported')`) to `message_id`, and links `citations` to `claim_id` with `page_no`, `char_start`, `char_end`, `support_score`. DBDD stores only `user`/`system` in `messages`, puts generated answers in `answers` (with `llm_provider`, `llm_model`, `prompt_version`, `retrieval_config`, `is_abstained`, `abstention_reason`), and links `citations` directly to `answer_id` + `chunk_id` with `citation_label` and nullable `claim_reference` text (no `claims` table; `UNIQUE(answer_id, chunk_id)` prevents citing the same chunk twice with different spans).
- **Impact:** M10, M11, M15 data contracts and citation highlighting.
- **Current Status:** Open; **BP model (`messages` + `claims` + `citations`)** is primary because it directly supports claim-level verification and multiple character-range citations per chunk.
- **Proposed Resolution:** Reconcile in M2 ADR (also consider preserving DBDD fields like `abstention_reason` / `llm_provider` in `retrieval_traces` or `messages`).
- **Approval Required:** Yes.

### CF-011: Row-Level Security (RLS) vs Application-Layer Isolation
- **Sources:** BP (§4 M2, §5 Isolation Rules), DBDD (§3, §7, §13), SRS (§5.1, §5.5, §6.3).
- **Description:** BP mandates PostgreSQL **Row-Level Security (RLS)** on every tenant table using `workspace_id = current_setting('app.workspace_id')::uuid`. DBDD and SRS specify backend/application-layer workspace filtering and FK constraints, without mentioning PostgreSQL RLS.
- **Impact:** M1 database session management (must set `app.workspace_id` per request/transaction and handle Celery workers/migrations safely), M2 schema, and isolation tests.
- **Current Status:** Open; **BP (RLS enabled)** is primary baseline (defense-in-depth alongside application checks).
- **Proposed Resolution:** Implement RLS per BP in M2; also preserve DBDD composite FK checks.
- **Approval Required:** Yes.

### CF-012: Normalized Text Storage & Character Offset Anchor
- **Sources:** BP (§5 `pages`, `chunks`), SRS (§5.3 FR-ING-012, FR-ING-013), DBDD (§6.8).
- **Description:** BP stores canonical extracted text in PostgreSQL `pages.text` and defines `chunks.char_start`/`char_end` as offsets into `pages.text` of `page_start` (note: multi-page chunks where `page_end > page_start` have an ambiguity for `char_end` — is it relative to `page_start` or `page_end`?). SRS stores normalized extracted text as a **version-specific object-storage artifact** and defines chunk offsets into that normalized artifact. DBDD does not have a `pages` table or `char_start`/`char_end` columns on `document_chunks`.
- **Impact:** M4/M5 offset round-trip contract, M11 PDF highlighting, and M16 source-range ground truth scoring.
- **Current Status:** Unresolved.
- **Proposed Resolution:** Confirm whether `pages.text` (BP) is canonical (and clarify `char_end` semantics for multi-page chunks), and optionally mirror a version-level normalized artifact to MinIO. Record decision before M4.
- **Approval Required:** Yes.

### CF-013: Document & Version Status Enums and Active-Version Policy
- **Sources:** BP (§5 `documents`, `document_versions`, `processing_jobs`), SRS (§5.2.2–§5.2.4, §8.2), SAD (§7.5), DBDD (§6.6, §6.7, §8.2, §8.3).
- **Description:**
  - `documents.status`: BP uses `('active','archived','deleting')` + `deleted_at`. SRS §8.2 defines deletion workflow states: `active → deletion_pending → purge_processing ↔ retry_pending → purged`. DBDD uses `is_deleted` boolean + `deleted_at`.
  - `document_versions.status`: BP uses `('uploaded','parsing','chunking','indexing','ready','failed')`. SAD/DBDD use `('uploaded','queued','processing','indexed','failed','deleted')`.
  - `processing_jobs.status`: BP uses `('queued','running','succeeded','failed','cancelled')` with stages `('parse','chunk','embed','index','graph')`. DBDD `ingestion_jobs.status` uses `('queued','processing','completed','failed','cancelled')` with no stage column.
  - SRS §5.2.2 specifies detailed transactional automatic activation, "don't activate" opt-out, concurrent upload race rule, manual rollback, and active-version deletion fallback. BP only notes `current_version_id -- set after first version is ready`.
- **Impact:** M2 enums/constraints, M3/M6 state machines, API payloads, and frontend status badges.
- **Current Status:** Open — Proposed Reconciliation.
- **Proposed Resolution:** Follow BP enums provisionally; incorporate SRS transactional active-version rules and deletion-retry state tracking in M2/M3 ADR.
- **Approval Required:** Yes.

### CF-014: Duplicate Checksum Constraint vs Failed/Deleted Re-Upload
- **Sources:** BP (§5 `document_versions`), SRS (§4.6, §5.2.5), DBDD (§6.6).
- **Description:** BP declares `UNIQUE (workspace_id, file_sha256)` unconditionally on `document_versions`. That prevents re-uploading the same file if a previous version failed or was soft-deleted (unless hard-deleted first). SRS §4.6 explicitly states failed and deleted versions must **not** permanently block re-upload (and allows rollback re-upload when no matching indexed or in-flight version exists). DBDD uses a non-unique index on `file_checksum`.
- **Impact:** M2 constraint design and M3 duplicate detection / rollback workflows.
- **Current Status:** Unresolved.
- **Proposed Resolution:** Replace unconditional `UNIQUE (workspace_id, file_sha256)` with a partial unique index excluding failed/deleted versions, or enforce lifecycle-aware uniqueness in M3 transaction. Requires ADR before M2.
- **Approval Required:** Yes.

### CF-015: Citation Deletion / Tombstone Policy vs FK Constraints
- **Sources:** BP (§5 `citations`, Isolation rules #2–#4), SRS (§8.4–§8.8), DBDD (§6.13, §10.2–§10.3).
- **Description:** BP says deleting a document version cascades through foreign keys and purge leaves zero remaining rows/objects — **yet** `citations.chunk_id` is `NOT NULL REFERENCES chunks(id)` with no `ON DELETE` clause (PostgreSQL defaults to `NO ACTION`/restrict), which will block cascading deletes of `chunks`/`document_versions`. DBDD explicitly uses `ON DELETE RESTRICT` and forbids hard-deleting versions with retained citations. SRS mandates a **tombstone policy** (`chunk_id` becomes `NULL`, text/metadata scrubbed, affected answers redacted, record kept as purged tombstone) plus a mandatory canary purge test.
- **Impact:** M2 FK constraints, M3 purge job, M11 deleted-source UI display, and M17 purge verification test.
- **Current Status:** Unresolved.
- **Proposed Resolution:** Resolve via ADR before M2: choose between (a) full hard purge returning zero rows (BP Isolation Rule 3) or (b) SRS tombstone rows with zero remaining content/identifying metadata.
- **Approval Required:** Yes.

### CF-016: Evaluation Ground Truth & Corpus Purging
- **Sources:** BP (§5 `eval_cases`, `eval_runs`), SRS (§5.8 FR-EVAL-007, FR-EVAL-008, FR-EVAL-012, §8.8, §11), DBDD (§6.15–§6.18).
- **Description:** BP `eval_cases` and DBDD `evaluation_questions` both store `gold_chunk_ids uuid[]` / `expected_chunk_ids UUID[]`. SRS explicitly **forbids** relying on chunk UUIDs for ground truth (must use document version, page number, `char_start`/`char_end`, and optional reference quote) so re-chunking never invalidates tests. SRS also requires corpus pinning, question types (`answerable`, `unanswerable`, `version_sensitive`, `conflicting`), judge model/prompt versioning, and marking runs `corpus_purged` if a source is deleted.
- **Impact:** M2 evaluation tables and M16 harness reproducibility.
- **Current Status:** Unresolved.
- **Proposed Resolution:** Add source-range ground-truth fields and corpus pinning table/JSONB in M2 ADR while reconciling with BP's `eval_cases` / `eval_runs`.
- **Approval Required:** Yes.

### CF-017: Per-Document Permissions vs Workspace-Only RBAC
- **Sources:** BP (§5 `document_permissions`), SRS (§3.3), SAD (§11.2), DBDD (§6.4).
- **Description:** BP defines `document_permissions (document_id, user_id, can_read, can_edit)`. SRS, SAD, and DBDD model permissions strictly at the workspace role level (with "own permitted uploads" for Contributors deleting documents/versions).
- **Impact:** M2 schema, M3/M8/M14 authorization checks.
- **Current Status:** Open; **BP schema table (`document_permissions`)** is retained provisionally; exact interaction between workspace roles and per-document overrides must be specified before M14.
- **Approval Required:** Yes.

### CF-018: Missing `workspace_id` on Tenant/Audit Tables (Internal BP Gap)
- **Sources:** BP (§5 Isolation rule #1 vs DDL for `document_metadata`, `document_permissions`, `eval_datasets`, `eval_cases`, `eval_runs`, `audit_log`), SRS (§3.1, §5.8), DBDD (§6.15).
- **Description:** BP §5 states: "Every tenant-owned table carries `workspace_id`, and row-level security policies filter on it." However, BP's DDL omits `workspace_id` on `document_metadata`, `document_permissions`, `eval_datasets`, `eval_cases`, and `eval_runs`, and leaves `audit_log.workspace_id` nullable. SRS and DBDD explicitly scope evaluation datasets to a dedicated evaluation workspace (`workspace_id NOT NULL`).
- **Impact:** M2 RLS policy coverage and tenant isolation guarantee.
- **Current Status:** Unresolved (internal BP inconsistency).
- **Proposed Resolution:** Clarify in M2 ADR which tables are global (`users`, `embedding_models`) vs workspace-scoped (add `workspace_id` where RLS applies, especially `eval_datasets`, `eval_cases`, `eval_runs`, `document_metadata`, `document_permissions`).
- **Approval Required:** Yes.

### CF-019: Embedding Model Choice & Hardcoded `vector(1024)`
- **Sources:** BP (§2, §4 M8, §5 `chunk_embeddings`, §7), SRS (§10.2–§10.3, §12.2), SAD (§4, §4.1, §18 ADR-007), DBDD (§6.9, §15, §16.1).
- **Description:** BP keeps the embedding model open behind an interface (`BGE-M3` or `multilingual-e5-large`, benchmark at least two models in M8). SRS treats `BAAI/bge-m3` as a spike-gated candidate. SAD and DBDD treat BGE-M3 and 1024 dimensions as fixed baseline. BP §5 hardcodes `embedding vector(1024)` in both `chunk_embeddings` and `knowledge_claims` (though notes changing dimension means a new `embedding_models` row and re-index — in PostgreSQL/pgvector, changing vector dimension also requires schema alteration or per-dimension columns/tables).
- **Impact:** M2 vector column strategy, M6 indexing, M8 benchmarking, M12 `knowledge_claims.embedding`.
- **Current Status:** Open (intentionally deferred to M8 benchmark per BP).
- **Proposed Resolution:** Preserve provider interface; evaluate ≥ 2 multilingual 1024-dim models (or record ADR if a non-1024-dim model wins).
- **Approval Required:** Yes (at M8 gate).

### CF-020: Japanese Lexical Search & Morphological Tokenization
- **Sources:** BP (§2, §7), SRS (§5.4, §10.2–§10.3, §10.6), SAD (§8.5), DBDD (§9.2).
- **Description:** BP starts with PostgreSQL `pg_trgm` and `pg_bigm` n-gram indexes; **Sudachi or MeCab** is an optional upgrade benchmarked at M8. SRS designates **Sudachi + PostgreSQL `simple` configuration** as a P0 candidate (spike-gated: ≥ 5 pp Recall@10 improvement over trigram-only) and `pg_trgm` as P1. SAD and DBDD omit Sudachi/MeCab.
- **Impact:** M5/M6 indexing pipeline, M7 query normalization, M8 retrieval benchmark.
- **Current Status:** Open (benchmark-gated at M8 per BP).
- **Proposed Resolution:** Start with n-gram indexes behind the retrieval interface per BP; benchmark Sudachi (and MeCab/fugashi fallback if needed) in M8 using the SRS comparison rule as a measurement guideline.
- **Approval Required:** Yes (at M8 gate).

### CF-021: Automatic Query Translation Variant
- **Sources:** BP (§4 M7), SAD (§8.3), SRS (§5.5).
- **Description:** BP M7 contract (`ProcessedQuery`) includes "language, normalised text, terms, expansions, **translated variant**". SAD §8.3 explicitly states: "The system will not automatically translate every query into another language before retrieval." SRS does not mandate query translation.
- **Impact:** M7 query understanding implementation, latency, LLM/translation cost, and cross-language lexical recall.
- **Current Status:** Unresolved.
- **Proposed Resolution:** Keep `translated_variant` as an optional nullable field on `ProcessedQuery` (configurable/feature-flagged) until M8 benchmark proves whether translated keyword queries help cross-language retrieval.
- **Approval Required:** Yes.

### CF-022: Default LLM Provider
- **Sources:** BP (§2), SRS (§10.2, §12.1), SAD (§4, §18 ADR-011), DBDD (§6.12, §6.17).
- **Description:** BP specifies a pluggable LLM provider interface with **Claude API by default**. Supporting documents specify a hosted LLM via provider adapter without naming a vendor.
- **Impact:** M10 default adapter implementation and environment secret names.
- **Current Status:** Open; **BP (Claude API default behind provider interface)** is primary baseline.
- **Approval Required:** Yes (if changing default provider).

### CF-023: REST API Endpoint Paths & Missing Endpoints
- **Sources:** BP (§6), SAD (§12.2), SRS (§5.1–§5.9).
- **Description:** BP nests several resources under `/workspaces/{id}/...` (`POST /workspaces/{id}/documents`, `POST /workspaces/{id}/search`, `GET /workspaces/{id}/graph`, `GET /workspaces/{id}/conflicts`) and uses `/versions/{id}/status`, `/versions/{id}/reprocess`, `/messages/{id}/citations`, `/messages/{id}/trace`, `/eval/runs`. SAD §12.2 lists top-level `/documents`, `/search`, `/answers/{answer_id}`, `/evaluations`, `/feedback`. Additionally, BP §6 table omits endpoints required by SRS (e.g., version activation/rollback, individual version deletion, document listing, conversation listing/history, feedback submission, evaluation dataset management, account deactivation, ownership transfer, member removal/update).
- **Impact:** `docs/api/openapi.json`, frontend generated API client, and M3/M14/M15/M16 route design.
- **Current Status:** Open; **BP §6 paths** are canonical baseline; SRS-only endpoints are flagged as **proposed/unresolved** in `openapi.json`.
- **Approval Required:** Yes.

### CF-024: Numerical Performance, Quality & Operational Targets
- **Sources:** BP (§1 Rule 7, §2, §4, §6, §7), SRS (§4.5, §6.1, §8.11, §8.13, §10.3, §11), SAD (§8.6, §17).
- **Description:** BP insists on **real metrics only** from M16 on a labelled en-ja test set and does NOT commit to fixed Recall/latency targets. BP *does* specify: RRF top 50 → rerank best 8, HNSW `m = 16, ef_construction = 64`, 3 Celery retries with exponential backoff, 1024 embedding dims. Supporting sources (SRS/SAD) add **provisional** numerical targets: Retrieval P95 ≤ 2s, E2E P95 ≤ 10s, Recall@5 ≥ 85%, Recall@10 ≥ 92%, Citation correctness ≥ 95%, Citation coverage ≥ 95%, Evidence faithfulness ≥ 95%, Abstention accuracy ≥ 90%, RRF `k = 60`, ~275 eval cases, ~30 spike docs / ~40 Japanese queries, 50 MB / 500 pages upload limits, 60s presigned URL TTL, 30-day backup retention.
- **Impact:** Acceptance criteria for M8, M9, M10, M16, M17.
- **Current Status:** Open — all SRS/SAD quality/latency numbers are preserved strictly as **provisional targets** (not frozen BP guarantees or achieved metrics).
- **Approval Required:** Yes (calibrated and approved at M16).

### CF-025: Observability Stack & Reverse Proxy
- **Sources:** BP (§2, §3, §4 M1, §6), SRS (§5.9, §6.5), SAD (§15.3, §16.3).
- **Description:** BP specifies **Structured JSON logs, OpenTelemetry, Prometheus, Grafana**, `GET /metrics`, and `infra/nginx, grafana`. SRS and SAD specify structured logs and health checks only (no OTel/Prometheus/Grafana/Nginx).
- **Impact:** M1 Docker Compose services, M17 deployment stack, and telemetry instrumentation.
- **Current Status:** Open; **BP** is primary baseline. Note BP §3 refers to "five Docker services ... plus MinIO" (6 core services), while `nginx`, `prometheus`, and `grafana` appear in BP §2/§3 `infra/` layout — exact container profiles (e.g., Compose profiles for observability) should be clarified in M1.
- **Approval Required:** Yes.

### CF-026: Password Hashing & Refresh Token Mechanics
- **Sources:** BP (§2, §5 `refresh_tokens`), SRS (§5.1), SAD (§11.1), DBDD (§6.2).
- **Description:** BP specifies **Argon2id** password hashing and **rotating refresh tokens** in HttpOnly cookies. SRS requires "securely hashed" passwords and HttpOnly/Secure/SameSite cookies without specifying Argon2id or rotation. SAD/DBDD do not specify the hashing algorithm or rotation.
- **Impact:** M14 security dependencies and session rotation tests.
- **Current Status:** Open; **BP (Argon2id + rotating refresh tokens)** is primary baseline.
- **Approval Required:** Yes.

### CF-027: Repository Directory Structure
- **Sources:** BP (§3), SAD (§5.3, §6.3).
- **Description:** BP uses `backend/app/{core,db,documents,parsing,chunking,indexing,query,retrieval,ranking,generation,evidence,graph,synthesis,auth,chat,evaluation}` (each exposing `interfaces.py` and `service.py`), `backend/tests/`, `frontend/src/{app,components,lib/api,messages}`, `infra/`, `eval/`, `docs/`. SAD uses `backend/app/{api/v1,core,modules,infrastructure,repositories,schemas,utils}`, `backend/workers/`, `backend/migrations/`, `frontend/src/features/`.
- **Impact:** M1 scaffold, `import-linter` contract rules, and module ownership.
- **Current Status:** Open; **BP §3 layout** is primary baseline.
- **Approval Required:** Yes.

### CF-028: Baseline Versioning & DBDD Table-Count Discrepancy
- **Sources:** BP (Header, §7), SRS (Header, §18), SAD (Header, §23.3), DBDD (Header, §5, §16.3).
- **Description:** BP (Dec 18, 2026) instructs "write SRS v1.0 (M0) from sections 1 to 7, then freeze it and begin M1", even though `KIZUNA SRS 1.2.docx` (Dec 7, 2026) already exists as v1.2 (pending approval). SAD references SRS v1.0. All three `.docx` documents remain "Pending Project Owner Approval — Not yet frozen." Additionally, DBDD §5 contains an internal typo: the heading paragraph says "17 core tables" and the sentence below the table list says "The table count is 18, including the evaluation result table." (There are indeed 18 rows listed.)
- **Impact:** Document governance clarity only; no direct code impact.
- **Current Status:** Documentation discrepancy recorded.
- **Proposed Resolution:** Project owner signs off on unified M0 baseline package (`docs/`) as KIZUNA v1.0 baseline.
- **Approval Required:** Yes.

### CF-029: User Feedback Feature
- **Sources:** BP (absent), SRS (§2.1, §3.3, §5.6 FR-GEN-010, §8.9), SAD (§6.3, §10.2, §12.2), DBDD (§6.14).
- **Description:** SRS, SAD, and DBDD include answer feedback (1–5 numeric rating + optional comment, one feedback per user per answer, scrubbed on source purge). BP does not include a `feedback` table, endpoint, or module.
- **Impact:** M2 schema, M15 UI, and M17 purge checks.
- **Current Status:** Unresolved.
- **Proposed Resolution:** Decide whether feedback is included in v1.0 (and if so, add `feedback` table via ADR and assign to M15) or deferred post-v1.0.
- **Approval Required:** Yes.

### CF-030: Library Licensing (PyMuPDF AGPL & Other Dependencies)
- **Sources:** BP (§2), SRS (§12.3).
- **Description:** SRS §12.3 explicitly notes PyMuPDF's **AGPL** license and accepts it for a portfolio project subject to compliance. BP adopts PyMuPDF and adds Docling, Tesseract, NetworkX, Cytoscape.js, and PDF.js without documenting license checks (e.g., commercial SaaS distribution implications of AGPL).
- **Impact:** Legal/release compliance at M17 if KIZUNA is ever distributed externally or commercialized.
- **Current Status:** Open (accepted for portfolio scope in SRS §12.3; requires confirmation for target distribution model).
- **Approval Required:** Yes (before commercial/external release).

### CF-031: `pg_bigm` Extension Discrepancy (Internal BP Gap)
- **Sources:** BP (§2 table vs §5 SQL), DBDD (§2.3).
- **Description:** BP §2 mentions `pg_trgm` **and `pg_bigm`** for Japanese keyword search. BP §5 SQL DDL executes `CREATE EXTENSION IF NOT EXISTS pg_trgm;` (plus `vector` and `pgcrypto`) but omits `pg_bigm`. DBDD mentions only `pg_trgm`. Note that `pg_bigm` is not bundled in stock `pgvector/pgvector:pg16` (confirmed via `pg_available_extensions` on 2026-12-19).
- **Impact:** M2 baseline `CREATE EXTENSION` migration and M6/M8 Japanese keyword indexing.
- **Project Owner Decision (2026-12-19):**
  - Enable `vector` (`1.0.0`), `pg_trgm` (`1.6`), and `pgcrypto` (`1.3`) initially in M2.
  - Do **not** add `pg_bigm` in M2; keep the stock `pgvector/pgvector:pg16` image.
  - Evaluate `pg_bigm` against `Sudachi`/`MeCab` during the **M8 Japanese retrieval benchmark (`OD-002`)**.
  - **Known interim trade-off:** Japanese two-character substring searches (`< 3` characters) may have weaker trigram recall until M8 benchmarking concludes.
- **Current Status:** **RESOLVED**.
- **Approval Required:** Approved by Project Owner (2026-12-19).

### CF-032: `POST /eval/runs` Authorization Scope ("admin only")
- **Sources:** BP (§6), SRS (§3.1, §3.3, §5.8).
- **Description:** BP §6 states `POST /eval/runs` and `GET /eval/runs/{id}` are "(admin only)" without defining whether "admin" means a system-level admin flag (no such column exists on `users`) or workspace `owner`/`admin`. SRS specifies evaluation is run by workspace `owner`/`admin` inside a dedicated non-confidential evaluation workspace, using a dedicated CI service account with Admin access only there.
- **Impact:** M14 authorization and M16 evaluation API / CI identity.
- **Current Status:** Unresolved.
- **Proposed Resolution:** Clarify as workspace `owner`/`admin` on a dedicated evaluation workspace (aligned with SRS §5.8) and record in M2/M14 ADR.
- **Approval Required:** Yes.

### CF-033: `document_versions` & Entity Audit Fields
- **Sources:** BP (§5), DBDD (§6.1–§6.18), SRS (§5.2.1, §5.3 FR-ING-016/017).
- **Description:** DBDD includes `original_filename`, `file_extension`, `mime_type`, `created_by`, `indexed_at` on `document_versions`; `updated_at` on mutable tables; `email_verified`/`last_login_at` on `users`. SRS requires user-defined version labels, OCR-applied flag, extraction warnings, and processing configuration metadata. BP omits these columns from its §5 SQL excerpt.
- **Impact:** M2 migration and M3/M4 metadata persistence.
- **Current Status:** Unresolved.
- **Proposed Resolution:** Review and incorporate required metadata columns in the M2 Schema ADR (keeping additive-only conventions).
- **Approval Required:** Yes.

### CF-034: Re-Indexing Behavior (Atomic Generation Swap vs Stale Citation Marking)
- **Sources:** BP (§5 Isolation rule #4), SRS (§5.2.3).
- **Description:** BP states: "Re-indexing a version creates new chunk ids and marks old answers' citations as stale through the version link rather than editing them silently." SRS §5.2.3 specifies **zero-downtime re-indexing using a new index generation**, switching an active generation pointer atomically and retiring/cleaning up old generation data so the active version never becomes unsearchable during re-indexing.
- **Impact:** M2 schema (index generation pointer / citation staleness flag), M6 re-index worker, M8 query filtering.
- **Current Status:** Unresolved.
- **Proposed Resolution:** Combine both via M2 ADR: preserve zero-downtime generation swap while retaining historical citation version-link/staleness tracking instead of silently mutating old citations.
- **Approval Required:** Yes.

### CF-035: Supporting Operational Controls (Presigned URL TTL, Backup Retention, Sweeper, Cache Policy)
- **Sources:** BP (not specified), SRS (§5.3 FR-ING-018, §5.9 FR-OPS-007/009, §8.10–§8.13), DBDD (§14).
- **Description:** SRS specifies several concrete operational policies absent from BP:
  - Celery Beat periodic sweeper to recover stuck `uploaded`/`queued` jobs.
  - Maximum 60-second TTL for presigned source URLs.
  - No persistent application-level cache of raw document content, chunks, or generated evidence in v1.0.
  - 30-day initial backup retention window with tombstone replay on restore.
  - Evaluation concurrency cap (max 1 heavy run per workspace, configurable global & question limits).
- **Impact:** M6 worker scheduling, M3/M11 source access, M16 evaluation runner, M17 backup/restore runbook.
- **Current Status:** Open — Preserved as supporting requirements from SRS pending project owner confirmation.
- **Approval Required:** Yes.

---

## 4. Open Decisions Intentionally Deferred to Later Modules

Per BP (§1, §2, §4, §7) and SRS (§10), the following are **not conflicts** — they are intentionally deferred decisions that must NOT be prematurely frozen in M0:

| ID | Open Decision | Target Decision Gate | Basis |
|---|---|---|---|
| OD-001 | Final multilingual embedding model (`BGE-M3` vs `multilingual-e5-large` vs alternative) | M8 benchmark | BP §2, §7 |
| OD-002 | Japanese keyword strategy (n-grams only vs `Sudachi` vs `MeCab`/`fugashi`, dictionary & split mode) | M8 benchmark | BP §2, §7; SRS §10.3 |
| OD-003 | Reranker deployment (CPU vs GPU, candidate pool 20/30/50 → best 8) | M9 / M8–M16 benchmark | BP §2; SRS §10.3 |
| OD-004 | Filtered HNSW parameters & `pgvector` iterative scan tuning (vs `m=16, ef_construction=64` baseline) | M8 benchmark | BP §5; SRS §5.5, §10.3 |
| OD-005 | Cloud OCR fallback selection (beyond local Tesseract `jpn`+`eng`) | Post-M4 if needed | BP §2 |
| OD-006 | Migration from Postgres tables + NetworkX to Neo4j | Only if graph size demands it | BP §2 |
| OD-007 | LLM cost and latency budgets | M16 evaluation | BP §7 |
| OD-008 | Exact formal acceptance thresholds (confirming or adjusting provisional SRS targets) | M16 evaluation | BP §4, §7; SRS §6.1 |
| OD-009 | Evaluation dataset composition beyond ~275 target cases and judge model/prompt pinning | M16 (started during P2) | BP §7; SRS §5.8, §11 |
| OD-010 | Table/figure extraction manual-review workflow for low-quality pages | M4 | BP §7 |

---

## 5. Source Coverage Note

All four source documents were accessed and read completely during M0:
- `Kizuna technical blueprint.pdf` — pages 1–19 of 19.
- `KIZUNA SRS 1.2.docx` — pages 1–29 of 29.
- `KIZUNA SAD.docx` — pages 1–28 of 28.
- `KIZUNA Database Design.docx` — pages 1–23 of 23.
