# ADR-0003: M2 Database Schema Reconciliation and Migration Strategy

**Status:** `PROPOSED — AWAITING PROJECT OWNER APPROVAL`  
**Date:** 2026-12-19  
**Module Affected:** M2 (`backend/app/db/`), downstream contracts for M3–M16  
**Primary Authoritative Source:** `Kizuna technical blueprint.pdf` (§5, §1 Rules 3–5) [BP]  
**Supporting References:** `KIZUNA SRS 1.2.docx` [SRS], `KIZUNA SAD.docx` [SAD], `KIZUNA Database Design.docx` [DBDD], [source-conflicts.md](../source-conflicts.md)  
**Precondition for M2:** **No SQLAlchemy models, Alembic migrations, repositories, or M2 tests may be created until the project owner explicitly approves this ADR.**

---

## 1. Decision Classification Summary

### Already Approved by Project Owner (2026-12-19)

| Conflict / ADR | Approved Decision | Verification Evidence |
|---|---|---|
| **CF-001** | **PostgreSQL 16** (`pgvector/pgvector:pg16`, pinned digest `sha256:e6d8e5e37ceb25639628e11ca011b90ff6f2b7beb9c2698b2575f3b0038a4c30`); `pgvector >= 0.8.0` and `hnsw.iterative_scan` mandatory | Verified `PostgreSQL 16.16`, `vector 1.0.0`, `hnsw.iterative_scan = strict_order` (rolled-back txn; DB left empty) |
| **CF-031** | Enable **`vector`, `pg_trgm`, `pgcrypto`** initially in M2. Do **not** add `pg_bigm` in M2; keep stock PG16 image; benchmark `pg_bigm` vs `Sudachi`/`MeCab` in M8 (`OD-002`) | Confirmed `pg_available_extensions`: `vector 1.0.0`, `pg_trgm 1.6`, `pgcrypto 1.3` (`pg_bigm` absent) |
| **ADR-0002** | `pgsty/silo:RELEASE.2026-12-16T00-00-00Z` approved **with conditions** (digest/commit verified; generic S3 `StorageClient` required in M3) | Digest `sha256:e4c99e238f95c277084ff4ea3d1767cda5cd53739d1405d86f5bb6cfa5022d8f`, commit `863e1f307ed264f79dbb4a54f49e31d99c9c9e2e` |

### Still Requiring Project Owner Approval (This ADR)

All **14** schema/policy conflicts detailed in Section 2 below (`CF-008`, `CF-009`, `CF-010`, `CF-011`, `CF-012`, `CF-013`, `CF-014`, `CF-015`, `CF-016`, `CF-017`, `CF-018`, `CF-029`, `CF-033`, `CF-034`) remain **PROPOSED — NOT YET APPROVED**.

*(Note: `CF-019` embedding model choice and `CF-020` Japanese tokenization remain intentionally deferred to M8 per `OD-001` / `OD-002`, with baseline `vector(1024)` and `fts_en` + `pg_trgm` preserved for M2.)*

---

## 2. Conflict-by-Conflict Recommendations (14 Conflicts)

### CF-008: Workspace Role Naming (`editor` vs `contributor`)
1. **Conflicting requirements:** BP defines `owner | admin | editor | viewer`. SRS, SAD, and DBDD define `owner | admin | contributor | viewer`. SRS §3.3 also includes an 18-action permission matrix; BP has none.
2. **Source & section:** BP §5 (`workspace_members`); SRS §§3.1–3.3; SAD §11.2; DBDD §§6.4, 8.1.
3. **DB objects affected:** `workspace_members.role` `CHECK` constraint, `audit_log` role details, API enum in `openapi.json`.
4. **Recommended resolution:** Adopt **`editor`** (`('owner','admin','editor','viewer')`) to follow primary BP §5 authority, and map SRS's 18-action permission matrix onto `editor` (equivalent to `contributor`) in M14. Document `contributor` as a deprecated alias in documentation only.
5. **Alternative & consequences:** Using `contributor` aligns with SRS/SAD/DBDD prose but diverges from BP §5 DDL and OpenAPI skeleton (`AddMemberRequest`).
6. **Migration / integrity implications:** Changing `CHECK` values later requires an additive constraint swap + row backfill across releases.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-009: Database Schema Divergence (28 BP Tables vs 18 DBDD Tables)
1. **Conflicting requirements:** BP defines **28 tables** (full 18-module platform including KG, conflicts, pages, page elements, claims, traces, permissions, metadata, audit). DBDD defines **18 tables** (9 shared, 6 renamed equivalents, 13 BP-only, 3 DBDD-only: `answers`, `feedback`, `evaluation_results`).
2. **Source & section:** BP §5; DBDD §§5–6.
3. **DB objects affected:** Entire M2 table inventory, FKs, and naming conventions (`idx_*`, `uq_*`, `ck_*`, `fk_*` from DBDD §11).
4. **Recommended resolution:** Adopt **BP §5 (28 tables)** as the structural baseline (required to support frozen 18-module scope), **plus** adopt DBDD's integrity improvements: explicit constraint/index naming convention (`idx_*`, `uq_*`, `ck_*`, `fk_*`) and composite FK `(current_version_id, id) → (document_versions.id, document_versions.document_id)` so a document can never point to another document's version. *(Include `feedback` only if `CF-029` is approved; include `eval_results` or keep JSONB per `CF-016`.)*
5. **Alternative & consequences:** Adopting DBDD's 18 tables drops M4 `pages`/`page_elements`, M11 `retrieval_traces`/`claims`, M12 KG tables, M13 `conflicts`, and `audit_log` — breaking BP's frozen 18-module platform.
6. **Migration / integrity implications:** Determines baseline Alembic migration shape; avoids massive schema rewrite after M2.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-010: Messages vs Separate Answers Table & Claim-Level Citations
1. **Conflicting requirements:** BP stores both `user` and `assistant` turns in `messages`, links `claims` (`supported`/`partial`/`unsupported`) to `message_id`, and links `citations` to `claim_id` (`page_no`, `char_start`, `char_end`, `support_score`). DBDD separates `messages` (`user`/`system`) from `answers` and links `citations` directly to `answer_id` + `chunk_id` (`UNIQUE(answer_id, chunk_id)` — blocks citing the same chunk twice with different spans).
2. **Source & section:** BP §5 (`messages`, `claims`, `citations`); DBDD §§6.11–6.13; SRS §5.6.
3. **DB objects affected:** `messages`, `claims`, `citations`, `retrieval_traces` (and omission of DBDD `answers`).
4. **Recommended resolution:** Adopt **BP model (`messages` + `claims` + `citations`)**, which natively supports claim-level verification and multiple character-range citations from the same chunk. Add DBDD's useful metadata columns additively (`requested_language` / `abstention_reason` on `messages`, `llm_provider` on `retrieval_traces`, optional `citation_label` on `citations`).
5. **Alternative & consequences:** Separate `answers` table matches DBDD and SRS single-turn terminology, but forces an awkward retrofit to support M10/M11 claim-level verification and SSE streaming.
6. **Migration / integrity implications:** Avoids breaking FK graph across M10, M11, M15, and M16.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-011: Row-Level Security (RLS) vs Application-Layer Isolation
1. **Conflicting requirements:** BP mandates PostgreSQL RLS (`workspace_id = current_setting('app.workspace_id')::uuid`) on every tenant table. DBDD and SRS rely solely on backend/application-layer workspace filtering and FK constraints.
2. **Source & section:** BP §4 M2, §5 Isolation rule #1; DBDD §§3, 7, 13; SRS §§5.1, 5.5, 6.3.
3. **DB objects affected:** All tenant-owned tables (RLS policies, `ENABLE ROW LEVEL SECURITY`, `FORCE ROW LEVEL SECURITY` decision, DB role privileges).
4. **Recommended resolution:** Implement **both** (defense-in-depth): PostgreSQL RLS on all tenant tables **plus** explicit backend `workspace_id` filters and composite FKs. Use **`NULLIF(current_setting('app.workspace_id', true), '')::uuid`** in policies so missing session variables fail closed (return 0 rows instead of raising an unhandled SQL error during probes/migrations). Migrations run under an owner/migration role; app/worker runtime uses a non-superuser role subject to RLS.
5. **Alternative & consequences:** App-layer-only filtering simplifies worker sessions but violates BP §4 M2 acceptance gate ("isolation test proves workspace A cannot read workspace B" at DB level).
6. **Migration / integrity implications:** Requires creating RLS policies cleanly in M2 baseline migration and adding an explicit session-context setter helper in M2 `db/session.py`.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-012: Normalized Text Storage & Character Offset Anchor
1. **Conflicting requirements:** BP stores canonical extracted text in PostgreSQL `pages.text` and says `chunks.char_start`/`char_end` index `pages.text` of `page_start` (leaving multi-page `char_end` ambiguous). SRS FR-ING-012/013 stores normalized extracted text as a version-specific object-storage artifact and anchors offsets into that artifact. DBDD omits `pages` and char offsets.
2. **Source & section:** BP §5 (`pages`, `chunks`); SRS §5.3 (FR-ING-012, FR-ING-013); DBDD §6.8.
3. **DB objects affected:** `pages`, `chunks` (`page_start`, `page_end`, `char_start`, `char_end`), optional `document_versions.normalized_text_storage_key`.
4. **Recommended resolution:** Keep **`pages.text` in PostgreSQL as the canonical offset anchor** (per BP §5, enabling fast transactional offset slicing & M11 highlighting without extra S3 round-trips), AND **explicitly define multi-page offset semantics:** `char_start` is the 0-based offset into `pages.text` of `page_start`, and `char_end` is the 0-based exclusive offset into `pages.text` of **`page_end`** (identical to `page_start` for single-page chunks). Optionally store a version-level `normalized_text_storage_key` column (nullable) for archival export/debugging without shifting canonical offsets.
5. **Alternative & consequences:** Object-storage-only normalized text reduces PG row size for huge corpora but breaks SQL-only verification of offsets and adds S3 latency to M11 citation inspection.
6. **Migration / integrity implications:** Must freeze offset semantics before M4/M5 to prevent corrupt citation highlights.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-013: Document & Version Status Enums and Active-Version Policy
1. **Conflicting requirements:**
   - `documents.status`: BP `('active','archived','deleting')` + `deleted_at`; SRS §8.2 `active → deletion_pending → purge_processing ↔ retry_pending → purged`; DBDD `is_deleted` boolean.
   - `document_versions.status`: BP `('uploaded','parsing','chunking','indexing','ready','failed')`; SAD/DBDD `('uploaded','queued','processing','indexed','failed','deleted')`.
   - `processing_jobs.status`: BP `('queued','running','succeeded','failed','cancelled')` + `stage`; DBDD `ingestion_jobs` uses `('queued','processing','completed','failed','cancelled')` with no `stage`.
   - SRS §5.2.2–§5.2.4 defines transactional auto-activation, opt-out, concurrent race lock, manual rollback, and active-version deletion fallback.
2. **Source & section:** BP §5; SRS §§5.2.2–5.2.4, §8.2; SAD §7.5; DBDD §§6.6–6.7, §§8.2–8.3.
3. **DB objects affected:** `documents.status` (+ `purge_status`), `document_versions.status` (+ `auto_activate` boolean, `deleted_at`), `processing_jobs.status` & `stage`.
4. **Recommended resolution:** Keep **BP canonical enums** (`documents.status`: `'active','archived','deleting'`; `document_versions.status`: `'uploaded','parsing','chunking','indexing','ready','failed'`; `processing_jobs.status`: `'queued','running','succeeded','failed','cancelled'`) **and add additive lifecycle columns** to support SRS safely: `documents.purge_status` (nullable, `'deletion_pending','purge_processing','retry_pending','purged'`), `document_versions.deleted_at`, and `document_versions.auto_activate boolean NOT NULL DEFAULT true`. Implement SRS transactional monotonic activation in M3.
5. **Alternative & consequences:** Replacing BP enums with DBDD/SRS breaks M0 `openapi.json` and BP pipeline terminology (`ready` vs `indexed`). Ignoring SRS purge states leaves partial-failure purge recovery untracked.
6. **Migration / integrity implications:** Clean `CHECK` constraints in M2; avoids future destructive enum rewrites.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-014: Duplicate Checksum Constraint vs Failed/Deleted Re-Upload
1. **Conflicting requirements:** BP puts unconditional `UNIQUE (workspace_id, file_sha256)` on `document_versions`. SRS §4.6 requires failed and deleted versions **not** to permanently block re-uploading the same file (and allows rollback re-upload). DBDD uses a non-unique index on `file_checksum`.
2. **Source & section:** BP §5 (`document_versions`); SRS §§4.6, 5.2.5; DBDD §6.6.
3. **DB objects affected:** `document_versions` unique index on `(workspace_id, file_sha256)`.
4. **Recommended resolution:** Replace the unconditional `UNIQUE (workspace_id, file_sha256)` constraint with a **partial unique index**:
   ```sql
   CREATE UNIQUE INDEX uq_document_versions_ws_sha_active
   ON document_versions (workspace_id, file_sha256)
   WHERE status IN ('uploaded', 'parsing', 'chunking', 'indexing', 'ready')
     AND deleted_at IS NULL;
   ```
   Enforces atomic duplicate prevention for active/in-flight versions while permitting retry/re-upload after failure or deletion.
5. **Alternative & consequences:** Unconditional `UNIQUE` blocks legitimate re-upload of failed/deleted files. Removing uniqueness entirely creates a race condition allowing duplicate concurrent uploads.
6. **Migration / integrity implications:** Zero downside; strictly cleaner integrity in M2 and M3.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-015: Citation Deletion / Tombstone Policy vs FK Constraints
1. **Conflicting requirements:** BP claims deleting a document version cascades through FKs and purge yields zero remaining rows/objects — **yet** `citations.chunk_id NOT NULL REFERENCES chunks(id)` defaults to `NO ACTION` (blocks cascade!). DBDD sets `ON DELETE RESTRICT`. SRS §8.5–§8.7 mandates a **tombstone policy** (`chunk_id` becomes `NULL`, source text/metadata scrubbed, affected answers redacted, record kept marked `purged`) + canary purge test.
2. **Source & section:** BP §5 (`citations`, Isolation rules #2–#4); SRS §§8.4–8.8, §8.14; DBDD §§6.13, 10.2–10.3.
3. **DB objects affected:** `citations` (`chunk_id` nullability + `ON DELETE SET NULL`, `document_version_id`, `is_purged`, `is_stale`, nullable `page_no`/`char_start`/`char_end`/`support_score`), `claims` (`is_redacted`), `messages` (`is_redacted`).
4. **Recommended resolution:** Adopt the **SRS tombstone policy** (resolving the internal BP DDL contradiction while preserving confidentiality and auditability):
   - Make `citations.chunk_id` **nullable** with `ON DELETE SET NULL` (fixing the cascade deadlock).
   - Add `citations.version_id uuid` (for stable purge identification independent of chunk UUIDs per SRS §8.7), `citations.is_purged boolean NOT NULL DEFAULT false`, and `citations.is_stale boolean NOT NULL DEFAULT false` (supporting `CF-034`).
   - Make `page_no`, `char_start`, `char_end`, `support_score` nullable (zeroed/nulled when `is_purged = true`).
   - On purge: scrub all text, ranges, identifying metadata, dependent `messages.content` (placeholder), and `claims.claim_text` so the canary phrase returns **zero matches** across DB/storage/Redis/logs while preserving non-content tombstones.
5. **Alternative & consequences:**
   - Pure hard delete (BP Rule 3): leaves zero rows, but silently erases historical conversation turns or fails on FK `NO ACTION` unless carefully ordered.
   - `ON DELETE RESTRICT` (DBDD): prevents users from ever purging confidential documents that were cited once — conflicts with SRS §8/BR-015 security requirement.
6. **Migration / integrity implications:** Must decide before M2 baseline; changes nullability and FK `ON DELETE` clauses on `citations`.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-016: Evaluation Ground Truth & Corpus Purging
1. **Conflicting requirements:** BP `eval_cases` and DBDD `evaluation_questions` store `gold_chunk_ids uuid[]` / `expected_chunk_ids UUID[]`. SRS FR-EVAL-007/008/012 forbids relying solely on chunk UUIDs (requires stable source ranges: version, page, `char_start`, `char_end`, optional quote), requires corpus pinning, question types, judge model/prompt versioning, and `corpus_purged` run status.
2. **Source & section:** BP §5 (`eval_datasets`, `eval_cases`, `eval_runs`); SRS §5.8, §8.8, §11; DBDD §§6.15–6.18.
3. **DB objects affected:** `eval_datasets`, `eval_cases`, `eval_runs`, proposed `eval_results` (per-case granularity from DBDD §6.18).
4. **Recommended resolution:** Keep BP table names (`eval_datasets`, `eval_cases`, `eval_runs`) and **enrich additively** for SRS reproducibility:
   - `eval_datasets`: add `workspace_id NOT NULL`, `version int NOT NULL`, `is_immutable boolean NOT NULL DEFAULT false`, `UNIQUE (workspace_id, name, version)`.
   - `eval_cases`: add `case_type text CHECK (case_type IN ('answerable','unanswerable','version_sensitive','conflicting'))`, `gold_spans jsonb NOT NULL DEFAULT '[]'` (stable `{version_id, page_no, char_start, char_end, quote}`), `is_retired boolean NOT NULL DEFAULT false`, keep `gold_chunk_ids` deprecated/nullable (or omit in favor of `gold_spans`!).
   - `eval_runs`: add `workspace_id NOT NULL`, `status text CHECK (status IN ('queued','running','completed','failed','cancelled','corpus_purged'))`, `pinned_version_ids uuid[] NOT NULL DEFAULT '{}'`, `judge_model text`, `judge_prompt_version text`, `executed_by uuid REFERENCES users(id)`.
   - Add **`eval_results`** (from DBDD §6.18) with `(run_id, case_id)` uniqueness so metrics are reproducible per question.
5. **Alternative & consequences:** Keeping chunk UUIDs only breaks evaluation history whenever chunking config changes (violates SRS BR-012).
6. **Migration / integrity implications:** Additive design keeps M16 clean without retrofitting live evaluation tables later.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-017: Per-Document Permissions vs Workspace-Only RBAC
1. **Conflicting requirements:** BP defines `document_permissions (document_id, user_id, can_read, can_edit)`. SRS, SAD, and DBDD enforce workspace-level RBAC only.
2. **Source & section:** BP §5 (`document_permissions`); SRS §3.3; SAD §11.2; DBDD §6.4.
3. **DB objects affected:** `document_permissions` table (add `workspace_id NOT NULL` per `CF-018`).
4. **Recommended resolution:** **Create `document_permissions` in M2** (keeping BP schema intact, with `workspace_id NOT NULL` + RLS). Default behavior in M3/M14: when no row exists for a `(document_id, user_id)` pair, workspace role governs; explicit override semantics finalized in M14 ADR.
5. **Alternative & consequences:** Dropping the table saves 1 tiny table but deviates from BP §5 and forces a migration if per-document restrictions are needed.
6. **Migration / integrity implications:** Negligible cost to include now with RLS; additive and backward compatible.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-018: Missing `workspace_id` on Tenant/Audit Tables (Internal BP Gap)
1. **Conflicting requirements:** BP §5 states *"Every tenant-owned table carries `workspace_id`, and row-level security policies filter on it"*, yet omits `workspace_id` on `document_metadata`, `document_permissions`, `eval_datasets`, `eval_cases`, and `eval_runs`, and leaves `audit_log.workspace_id` nullable.
2. **Source & section:** BP §5 DDL vs Isolation rule #1; SRS §§3.1, 5.8; DBDD §6.15.
3. **DB objects affected:** `document_metadata`, `document_permissions`, `eval_datasets`, `eval_cases`, `eval_runs`, `eval_results`, `audit_log`.
4. **Recommended resolution:** Explicitly classify tables into **Global** vs **Tenant-Scoped (RLS enabled)**:
   - **Global (no `workspace_id`):** `users`, `refresh_tokens` (user-scoped), `embedding_models`, `workspaces` (root tenant table, filtered via `id` / membership in app layer).
   - **Tenant-scoped (add `workspace_id uuid NOT NULL` + RLS):** `document_metadata`, `document_permissions`, `eval_datasets`, `eval_cases`, `eval_runs`, `eval_results` (matching SRS dedicated evaluation workspace), plus all 18 BP tables already carrying `workspace_id`.
   - **`audit_log`:** Keep `workspace_id uuid NULL` (system/auth events like failed login may precede a workspace context); enable RLS allowing access only when `workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid` (or via restricted system-audit role).
5. **Alternative & consequences:** Leaving `workspace_id` off `eval_*`/`document_metadata`/`document_permissions` leaves real gaps in RLS isolation and contradicts BP §5 Rule #1.
6. **Migration / integrity implications:** Prevents retrofitting NOT NULL columns + RLS onto populated tables after M2.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-029: User Feedback Feature (`feedback` Table)
1. **Conflicting requirements:** SRS (FR-GEN-010, P1), SAD (§6.3, §10.2, §12.2), and DBDD (§6.14) include answer feedback (1–5 rating, optional comment, unique per user per answer, scrubbed on purge). BP omits `feedback`.
2. **Source & section:** SRS FR-GEN-010, §8.9; SAD §12.2; DBDD §6.14.
3. **DB objects affected:** Optional `feedback` table (`id`, `workspace_id`, `message_id`, `user_id`, `rating CHECK 1..5`, `comment`, `is_redacted`, `created_at`, `UNIQUE(message_id, user_id)`).
4. **Recommended resolution:** **Include `feedback` table in M2** (additive, tiny, zero impact if UI defers it to post-v1.0) with `workspace_id NOT NULL` + RLS and `is_redacted` support so M15/M17 can implement or purge cleanly without another baseline migration. *(Alternative: defer creating `feedback` until an approved M15 ADR if strictly minimizing M2 tables.)*
5. **Alternative & consequences:** Deferring keeps M2 strictly minimal (28+1 tables vs 28+2), but adds a migration later if P1 feedback is built.
6. **Migration / integrity implications:** Very low risk either way because `feedback` is purely additive.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-033: `document_versions` & Entity Audit Fields
1. **Conflicting requirements:** DBDD adds `original_filename`, `file_extension`, `mime_type`, `created_by`, `indexed_at` on `document_versions`, `updated_at` on mutable tables, and `email_verified`/`last_login_at` on `users`. SRS requires user-defined `version_label`, `ocr_applied`, extraction warnings, and processing config metadata. BP §5 omits them.
2. **Source & section:** BP §5; DBDD §§6.1–6.18; SRS §§5.2.1, 5.3 (FR-ING-016/017).
3. **DB objects affected:** `users`, `workspaces`, `documents`, `document_versions`, `pages`, `chunks`.
4. **Recommended resolution:** Include the **practical, source-backed metadata columns** in M2 baseline:
   - `document_versions`: `original_filename text NOT NULL`, `file_extension text NOT NULL`, `mime_type text NOT NULL`, `version_label text NULL`, `created_by uuid NOT NULL REFERENCES users(id)`, `indexed_at timestamptz NULL`, `ocr_applied boolean NOT NULL DEFAULT false`, `extraction_warnings jsonb NOT NULL DEFAULT '[]'`, `processing_config jsonb NOT NULL DEFAULT '{}'`.
   - `chunks`: `chunking_config_version text NOT NULL` (SRS FR-ING-014).
   - `updated_at timestamptz NOT NULL DEFAULT now()` on mutable entities (`users`, `workspaces`, `documents`, `conversations`).
   - `users.last_login_at timestamptz NULL` (omit `email_verified` since SRS §2.2 explicitly excludes email verification).
5. **Alternative & consequences:** Omitting these forces additive follow-up migrations in M3, M4, and M5.
6. **Migration / integrity implications:** Safe additive columns matching M3–M5 specs from day one.
7. **Status:** **PROPOSED — Requires Approval**.

### CF-034: Re-Indexing Behavior (Atomic Generation Swap vs Stale Citation Marking)
1. **Conflicting requirements:** BP says re-indexing creates new chunk IDs and marks old answers' citations as stale via version link. SRS §5.2.3 mandates zero-downtime re-indexing using a **new index generation** with atomic pointer swap so the active version never becomes unsearchable during re-indexing.
2. **Source & section:** BP §5 Isolation rule #4; SRS §5.2.3.
3. **DB objects affected:** `document_versions` (`active_generation int NOT NULL DEFAULT 1`), `chunks` (`generation int NOT NULL DEFAULT 1`), `UNIQUE (version_id, generation, level, seq)`, `citations.is_stale`.
4. **Recommended resolution:** **Combine both** cleanly:
   - Add `active_generation int NOT NULL DEFAULT 1` on `document_versions` and `generation int NOT NULL DEFAULT 1` on `chunks` (default `1` keeps single-generation behavior trivial).
   - Retrieval filters `chunks.generation = document_versions.active_generation`.
   - Re-indexing builds `generation = active_generation + 1` in the background, validates it, atomically switches `active_generation`, marks citations referencing older generations `is_stale = true` (never silently rewriting them), and retires old generation rows (respecting `CF-015` tombstones).
5. **Alternative & consequences:** In-place overwrite creates search downtime during re-index and silently breaks historical citation pointers.
6. **Migration / integrity implications:** Must include `generation` in `chunks`'s unique constraint `(version_id, generation, level, seq)` at M2 to avoid painful constraint replacement in M6.
7. **Status:** **PROPOSED — Requires Approval**.

---

## 3. Proposed Reconciled M2 Table Inventory (30 Tables)

| # | Table | Owner | Tenant `workspace_id` + RLS | Origin |
|---|---|---|---|---|
| 1 | `users` | M14 | Global | BP + DBDD (`last_login_at`) |
| 2 | `workspaces` | M14 | Root tenant | BP + DBDD (`updated_at`) |
| 3 | `workspace_members` | M14 | Yes (`workspace_id` + RLS) | BP (`role` per `CF-008`) |
| 4 | `refresh_tokens` | M14 | User-scoped (global) | BP |
| 5 | `documents` | M3 | Yes + RLS | BP + SRS (`purge_status`), DBDD (composite FK) |
| 6 | `document_versions` | M3 | Yes + RLS | BP + DBDD/SRS metadata (`CF-013`, `CF-014`, `CF-033`, `CF-034`) |
| 7 | `document_metadata` | M3 | Yes + RLS *(added per `CF-018`)* | BP |
| 8 | `document_permissions` | M3/M14 | Yes + RLS *(added per `CF-018`)* | BP (`CF-017`) |
| 9 | `pages` | M4 | Yes + RLS | BP (`CF-012`) |
| 10 | `page_elements` | M4 | Yes + RLS | BP |
| 11 | `chunks` | M5 | Yes + RLS | BP + `generation` (`CF-034`) + `chunking_config_version` (`CF-033`) |
| 12 | `embedding_models` | M6 | Global | BP |
| 13 | `chunk_embeddings` | M6 | Yes + RLS | BP (`vector(1024)`) |
| 14 | `processing_jobs` | M6 | Yes + RLS | BP |
| 15 | `conversations` | M15 | Yes + RLS | BP + DBDD (`updated_at`) |
| 16 | `messages` | M15 | Yes + RLS | BP + `requested_language`, `abstention_reason`, `is_redacted` (`CF-010`, `CF-015`) |
| 17 | `retrieval_traces` | M10/M11 | Yes + RLS | BP + `llm_provider` (`CF-010`) |
| 18 | `claims` | M10 | Yes + RLS | BP + `is_redacted` (`CF-015`) |
| 19 | `citations` | M10/M11 | Yes + RLS | BP + tombstone/stale fields (`CF-015`, `CF-034`) |
| 20 | `entities` | M12 | Yes + RLS | BP |
| 21 | `entity_mentions` | M12 | Yes + RLS | BP |
| 22 | `relations` | M12 | Yes + RLS | BP |
| 23 | `knowledge_claims` | M12 | Yes + RLS | BP (`vector(1024)`) |
| 24 | `conflicts` | M13 | Yes + RLS | BP |
| 25 | `eval_datasets` | M16 | Yes + RLS *(added per `CF-018`)* | BP + SRS (`CF-016`) |
| 26 | `eval_cases` | M16 | Yes + RLS *(added per `CF-018`)* | BP + SRS `gold_spans` (`CF-016`) |
| 27 | `eval_runs` | M16 | Yes + RLS *(added per `CF-018`)* | BP + SRS pinning/judge/status (`CF-016`) |
| 28 | `eval_results` | M16 | Yes + RLS *(added per `CF-018`)* | DBDD §6.18 (proposed in `CF-016`) |
| 29 | `feedback` | M15 | Yes + RLS | DBDD §6.14 (proposed in `CF-029`) |
| 30 | `audit_log` | M14/M17 | Nullable `workspace_id` + RLS | BP (`CF-018`) |

*(28 BP tables + 2 proposed supporting tables: `eval_results`, `feedback`. All PKs are UUID via `gen_random_uuid()`, except `audit_log.id bigserial`. All timestamps are UTC `TIMESTAMPTZ`.)*

---

## 4. Index, Extension, RLS, and Alembic Baseline Strategy

### Extensions (Approved: `CF-001`, `CF-031`)
```sql
CREATE EXTENSION IF NOT EXISTS vector;    -- verified 1.0.0 (>= 0.8.0; hnsw.iterative_scan supported)
CREATE EXTENSION IF NOT EXISTS pg_trgm;   -- verified 1.6
CREATE EXTENSION IF NOT EXISTS pgcrypto;  -- verified 1.3
-- pg_bigm intentionally omitted in M2; evaluated in M8 (OD-002).
```

### Index Strategy
- **Vector (`chunk_embeddings`):** `idx_chunk_embeddings_hnsw` using `hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)` (tuned later in M8 `OD-004`).
- **Lexical (`chunks`):** `idx_chunks_fts_en` (`GIN (fts_en)` generated stored `to_tsvector('english', text)`) + `idx_chunks_trgm` (`GIN (text gin_trgm_ops)`).
- **Filtering & Uniqueness:** `idx_chunks_ws_ver_gen_lvl` on `(workspace_id, version_id, generation, level)`; `uq_chunks_ver_gen_lvl_seq`; partial unique index `uq_document_versions_ws_sha_active` (`CF-014`); standard B-tree indexes on all FK columns and status columns (`processing_jobs`, `documents`, `document_versions`, `conflicts`).
- **Naming convention (DBDD §11):** `idx_<table>_<cols>`, `uq_<table>_<cols>`, `ck_<table>_<rule>`, `fk_<table>_<ref>`.

### RLS Policy & Migration Ordering
1. **Revision 0001 (Baseline DDL):** Create extensions → create global tables (`users`, `embedding_models`) → create root tenant table (`workspaces`) → create remaining tables in FK dependency order (adding deferred composite FK `fk_documents_current_version` after `document_versions` exists) → create indexes.
2. **RLS Enablement (inside baseline or immediately paired Revision 0002):** Enable RLS on every tenant-owned table using fail-closed expression:
   ```sql
   workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
   ```
   Use a dedicated non-superuser runtime DB role for app/worker connections in tests/prod so RLS cannot be bypassed accidentally; run Alembic migrations under the migration owner role.
3. **Downgrade Testing:** M2 acceptance requires `alembic upgrade head` → `alembic downgrade base` → `alembic upgrade head` cleanly on an empty PostgreSQL 16 (`pgvector 1.0.0`) container, **plus** a real cross-tenant isolation test proving Workspace A cannot read/write Workspace B rows.
4. **Additive-Only Rule (BP §1 Rule 3):** All post-M2 migrations are additive; destructive changes require two-step deprecate-then-drop across releases.

### Items Remaining for Project-Owner Approval
1. Approve or amend proposed resolutions for **`CF-008`, `CF-009`, `CF-010`, `CF-011`, `CF-012`, `CF-013`, `CF-014`, `CF-015`, `CF-016`, `CF-017`, `CF-018`, `CF-029`, `CF-033`, `CF-034`**.
2. Specifically confirm:
   - Role name: `editor` (recommended) vs `contributor` (`CF-008`).
   - Citation purge behavior: SRS tombstone (`chunk_id NULL`, redacted text) vs pure hard delete (`CF-015`).
   - Include `eval_results` and `feedback` tables in M2 (`CF-016`, `CF-029`) or defer `feedback`.
   - Pin `pgvector/pgvector:pg16@sha256:e6d8e5e37ceb25639628e11ca011b90ff6f2b7beb9c2698b2575f3b0038a4c30` in `infra/docker-compose.yml` during M2 (`CF-001`).

**No M2 code, models, or migrations have been written.**
