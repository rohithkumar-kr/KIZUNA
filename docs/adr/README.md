# Architecture Decision Records (ADRs)

This directory stores KIZUNA's Architecture Decision Records (ADRs).

Per `Kizuna technical blueprint.pdf` (§1), **any change to the technology stack, database schema, module contracts, or cross-module architecture requires an ADR reviewed and approved before merging**.

## Numbering Convention

- Sequential 4-digit prefix: `ADR-XXXX-short-kebab-title.md` (e.g., `ADR-0001-architecture.md`).
- Numbers are never reused. Superseded ADRs remain in the repository for audit history.

## Decision Status Lifecycle

| Status | Meaning |
|---|---|
| `Frozen` | Settled in `Kizuna technical blueprint.pdf` (§1–§2) as primary project baseline |
| `Proposed` | Recommended direction pending explicit project owner approval |
| `Accepted` | Explicitly approved by the project owner (recorded with approver & date) |
| `Open` | Intentionally deferred pending benchmark/spike evidence (e.g., M8) or conflict resolution |
| `Superseded` | Replaced by a later accepted ADR (link to replacement) |

## Ownership and Approval Rules

- Any engineer or agent proposing a stack, schema, API, or contract change drafts the ADR.
- **Project Owner** holds final approval authority for baseline and architectural changes.
- **Do not fabricate approval dates or signatures.** Until signed off, decisions imported from draft supporting documents remain `Proposed` or `Open`.

## ADR Index

| ADR | Title | Status | Notes |
|---|---|---|---|
| [ADR-0001](ADR-0001-architecture.md) | Baseline System Architecture and Technology Stack | Mixed (`Frozen` BP baseline + `Proposed`/`Open` items) | Consolidates BP §1–§7 vs supporting SAD §18 ADRs; flags conflicts `CF-001`–`CF-035` |
| [ADR-0002](ADR-0002-object-storage-image.md) | Local Object Storage Image Replacement (`pgsty/silo` for `minio/minio`) | `APPROVED WITH CONDITIONS` (2026-12-19) | Pinned `pgsty/silo:RELEASE.2026-12-16T00-00-00Z`, digest & commit `863e1f307ed2` verified; generic S3 `StorageClient` required in M3 |
| [ADR-0003](ADR-0003-m2-database-schema.md) | M2 Database Schema Reconciliation and Migration Strategy | `PROPOSED — AWAITING PROJECT OWNER APPROVAL` | Reconciles `CF-008`–`CF-018`, `CF-029`, `CF-033`, `CF-034`; incorporates approved `CF-001` (PG 16 / `pgvector 1.0.0`) & `CF-031` (no `pg_bigm`) |

### Planned Future ADRs (Before M2/M8)

- **M8 Retrieval Benchmark ADR:** Record final embedding model (`OD-001`), Japanese tokenizer/n-gram/pg_bigm choice (`OD-002`), reranker config (`OD-003`), and filtered HNSW tuning (`OD-004`).
