# KIZUNA

**Multilingual, Evidence-Grounded Technical Research Platform**

> **Current Implementation Status:** **M0 (Specification and Architecture)** is complete and pending review.  
> **Modules M1–M17 have NOT started.** No application code, database models, migrations, infrastructure services, or application dependencies exist in this repository yet.

---

## Project Overview

KIZUNA enables researchers and engineering teams to ingest English (`en`) and Japanese (`ja`) technical documents, search across languages using hybrid semantic and lexical retrieval, connect concepts via a knowledge graph, surface conflicting claims with source reliability context, and generate answers backed by verifiable, character-range-level citations — or explicitly abstain when evidence is insufficient.

## Main Objectives

1. Evidence accuracy and citation reliability first, retrieval quality second, knowledge graph and conflict features third.
2. Full cross-language English ↔ Japanese ingestion, retrieval, and grounded answering.
3. Strict multi-tenant workspace isolation enforced by backend RBAC and PostgreSQL Row-Level Security (RLS).
4. Contract-before-code modular monolith with one-way dependencies, additive migrations, and idempotent processing.
5. Reproducible evaluation using real measured metrics from a labelled English–Japanese test set.

## Architecture Overview

KIZUNA is a **modular monolith with asynchronous background workers**, run local-first via Docker Compose across four boundaries:

- **Client:** Next.js 15 / React 19 / TypeScript web app (`en`/`ja` via `next-intl`, PDF.js viewer, Cytoscape.js graph, SSE client, OpenAPI-generated API client).
- **Application:** FastAPI backend (Python 3.12, Pydantic v2, SQLAlchemy 2 async, Alembic) sharing one codebase with Celery 5 workers.
- **Persistence & Broker:** Single PostgreSQL 16 instance (`pgvector`, `pg_trgm`, `pgcrypto`, RLS) + Redis 7 + MinIO (S3-compatible object storage).
- **External AI (backend adapters only):** Pluggable OCR (Tesseract `jpn`+`eng`), Embedding (`BGE-M3` or `multilingual-e5-large`, benchmarked at M8), Reranker (`bge-reranker-v2-m3`), and LLM (Claude API default).

*Note: Several cross-document differences (e.g., PostgreSQL 16 vs 17, Next.js 15 vs 16, SSE vs non-streaming, Japanese UI, role name `editor` vs `contributor`, schema differences) are explicitly tracked in [docs/source-conflicts.md](docs/source-conflicts.md).*

## Technology Stack (Primary Blueprint Baseline)

| Layer | Technology |
|---|---|
| Database & Search | PostgreSQL 16, pgvector (HNSW), PostgreSQL FTS (`fts_en`), `pg_trgm` (`pg_bigm` / Sudachi open — `CF-020`, `CF-031`) |
| Queue & Storage | Redis 7, Celery 5, MinIO (S3-compatible) |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async), Alembic |
| Parsing & OCR | PyMuPDF (primary), Docling (layout/tables), Tesseract (`jpn` + `eng`, pluggable) |
| AI / Retrieval | Pluggable Embedder (1024 dims), Reranker, LLM (Claude API default), RRF |
| Knowledge Graph | PostgreSQL tables + NetworkX in memory (Cytoscape.js UI) |
| Auth | Argon2id, JWT access tokens, rotating refresh tokens in HttpOnly cookies, RLS |
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS, `next-intl`, PDF.js, Cytoscape.js |
| Testing & CI | Pytest, Hypothesis, Vitest, Playwright, `import-linter`, GitHub Actions |
| Observability & Infra | Structured JSON logs, OpenTelemetry, Prometheus, Grafana, Docker Compose |

## Module Roadmap (18 Modules)

| Module | Name | Status |
|---|---|---|
| M0 | Specification and Architecture | Complete — In Review |
| M1 | Application Foundation | Not Started |
| M2 | Database | Not Started |
| M3 | Document Management | Not Started |
| M4 | Document Parsing | Not Started |
| M5 | Chunking | Not Started |
| M6 | Indexing | Not Started |
| M7 | Query Understanding | Not Started |
| M8 | Hybrid Retrieval | Not Started |
| M9 | Reranking | Not Started |
| M10 | Grounded Generation | Not Started |
| M11 | Evidence Inspection | Not Started |
| M12 | Knowledge Graph | Not Started |
| M13 | Conflicts and Synthesis | Not Started |
| M14 | Authentication and Workspaces | Not Started |
| M15 | Chat and UI | Not Started |
| M16 | Evaluation | Not Started |
| M17 | Security and Release | Not Started |

## Milestones

| Milestone | Modules | Gate Summary | Status |
|---|---|---|---|
| **P0 Foundation** | M0, M1, M2 | One-command stack startup, migrations up/down, RLS isolation test green | M0 in review; M1–M2 not started |
| **P1 Document Pipeline** | M3, M4, M5, M6 | 50-page EN & JA PDFs reach `ready`, offsets verified, crash recovery passes | Not Started |
| **P2 Multilingual RAG** | M7, M8, M9, M10 | Cross-language Q&A with verified citations; unanswerable questions abstain | Not Started |
| **P3 Evidence and Knowledge** | M11, M12, M13 | Citation click highlights exact span; graph builds; seeded conflict detected | Not Started |
| **P4 Application** | M14, M15 | Two isolated workspaces complete full browser flow with zero leakage | Not Started |
| **P5 Evaluation and Release** | M16, M17 | Real labelled-set metric report, security review closed, backup restore tested | Not Started |

## Documentation Index

- **SRS:** [docs/srs.md](docs/srs.md)
- **System Architecture:** [docs/architecture.md](docs/architecture.md)
- **Module Specifications (M0–M17):** [docs/module-specifications.md](docs/module-specifications.md)
- **Requirements Traceability Matrix:** [docs/requirements-traceability.md](docs/requirements-traceability.md)
- **Acceptance Criteria & Testing Strategy:** [docs/acceptance-criteria.md](docs/acceptance-criteria.md)
- **Source Conflict Register & Open Decisions:** [docs/source-conflicts.md](docs/source-conflicts.md)
- **API Conventions:** [docs/api/api-conventions.md](docs/api/api-conventions.md)
- **OpenAPI Skeleton:** [docs/api/openapi.json](docs/api/openapi.json)
- **ADRs:** [docs/adr/README.md](docs/adr/README.md), [docs/adr/ADR-0001-architecture.md](docs/adr/ADR-0001-architecture.md)
- **Diagrams:**
  - [docs/diagrams/system-architecture.mmd](docs/diagrams/system-architecture.mmd)
  - [docs/diagrams/module-dependencies.mmd](docs/diagrams/module-dependencies.mmd)
  - [docs/diagrams/document-pipeline.mmd](docs/diagrams/document-pipeline.mmd)
  - [docs/diagrams/query-pipeline.mmd](docs/diagrams/query-pipeline.mmd)

## Python Virtual Environment and Dependency Management (`uv`)

KIZUNA enforces a single shared Python 3.12 virtual environment located at `.venv/` inside the project root (`Project KIZUNA/.venv/`), managed exclusively with `uv`.

### Mandatory Rules

- **Single shared environment:** Always use `Project KIZUNA/.venv` across all modules (M0–M17). Never create per-module virtual environments.
- **No global installs:** Never install project packages globally or run project code with system Python.
- **Reproducible locking:** Add/update dependencies only via `uv add` / `uv add --dev` so `pyproject.toml` and `uv.lock` stay pinned and synchronized.
- **Incremental module scope:** Install only packages required by the current module (no future-module dependencies prematurely). Currently at **M0**, `.venv` has **zero** runtime/dev application packages installed.
- **Ignored in Git:** `.venv/` is listed in `.gitignore`.

### Setup and Activation (Windows PowerShell)

```powershell
# 1. Create the project virtual environment using Python 3.12
uv venv .venv --python 3.12

# 2. Activate the environment
.venv\Scripts\Activate.ps1

# 3. Sync locked dependencies (empty during M0; installs M1+ dependencies as added)
uv sync --frozen
```

### Verification

```powershell
python --version
python -c "import sys; print(sys.executable)"
uv pip list
```

`sys.executable` must resolve to:

```text
<path-to>\Project KIZUNA\.venv\Scripts\python.exe
```

## Frozen Engineering Principles

1. Contract before code (`interfaces.py` and `service.py` per backend module).
2. One-way module dependencies enforced by `import-linter`.
3. Additive Alembic migrations only (deprecate-then-drop across releases).
4. Idempotent and resumable pipeline stages.
5. Versioned documents, chunks, embeddings, prompts, and models.
6. Acceptance gate passed before the next module starts.
7. Real evaluation metrics only (from M16).
8. Stack, schema, or contract changes require an approved ADR in `docs/adr/`.

## Source Documents (Read-Only Reference)

Located outside this workspace directory in `../project documents/`:
- `Kizuna technical blueprint.pdf` (primary authoritative source, Dec 18, 2026)
- `KIZUNA SRS 1.2.docx` (supporting reference, Dec 7, 2026)
- `KIZUNA SAD.docx` (supporting reference, v1.0)
- `KIZUNA Database Design.docx` (supporting reference, v1.0)
