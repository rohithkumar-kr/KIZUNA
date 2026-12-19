# KIZUNA — Acceptance Criteria and Testing Strategy

**Document ID:** KIZUNA-AC-M0  
**Version:** 1.0 (M0 Baseline Draft)  
**Status:** Draft — Pending Project Owner Approval  
**Primary Authoritative Source:** `Kizuna technical blueprint.pdf` (BP §4, §7)  
**Supporting References:** `KIZUNA SRS 1.2.docx` [SRS §6.1, §8.14, §10.3], `KIZUNA SAD.docx` [SAD §17], `KIZUNA Database Design.docx` [DBDD §15]

> **Implementation Status Notice:** Only **M0** is currently active. Modules **M1–M17** have **not started** and have **not passed** any tests or gates.

---

## 1. Per-Module Acceptance Gates (BP §4)

A module is complete **only** when its unit tests, integration tests, and acceptance criteria pass. The next dependent module must not begin before that gate passes [BP §1 Rule 6].

| Module | Name | Depends On | Deliverable Contract | Acceptance Gate (Must Pass) | Current Status |
|---|---|---|---|---|---|
| **M0** | Specification and Architecture | none | SRS, architecture, module specs, ADRs, OpenAPI skeleton, conventions, diagrams, conflict register | SRS reviewed and frozen; every requirement has a unique ID, source, module, and test idea; conflicts logged transparently | In Review (M0) |
| **M1** | Application Foundation | M0 | Runnable API & web app, config loader, structured JSON logging, error model, `/health`, `/metrics` | `docker compose up` starts all services; health endpoint green; lint, type checks, and `import-linter` pass in CI | Not Started |
| **M2** | Database | M1 | All reconciled tables (BP §5 + M2 ADR), Alembic baseline, RLS workspace isolation | Migrations apply and roll back cleanly on an empty database; isolation test proves workspace A cannot read workspace B | Not Started |
| **M3** | Document Management | M2 | Upload API, validation (type, size, page count, hash), versions, storage, deletion/purge | Duplicate hash detected; version chain correct; purge removes file and every derived row *(see `CF-014`, `CF-015`)* | Not Started |
| **M4** | Document Parsing | M3 | `ParsedDocument`: pages, blocks with bounding boxes, tables, language tags, quality score | Page and character offsets round-trip: text sliced by offset equals extracted text on a sample set | Not Started |
| **M5** | Chunking | M4 | Chunks with page, char range, heading path, parent link, language | No chunk crosses a page-offset error; every chunk maps back to a source range; parent-child links complete | Not Started |
| **M6** | Indexing | M5 | Embeddings, HNSW & FTS/n-gram indexes, `processing_jobs` tracker, retry and re-index | Killing a worker mid-job and restarting leaves no partial or duplicate chunks; version sync verified | Not Started |
| **M7** | Query Understanding | M2 | `ProcessedQuery`: language, normalized text, terms, expansions, optional translated variant | Japanese and English test queries detected correctly; technical terms kept intact | Not Started |
| **M8** | Hybrid Retrieval | M6, M7 | Ranked candidates from dense + keyword paths fused by RRF, filtered by workspace and version | Recall@5 and MRR measured on the labelled set; no result ever leaks across workspaces; ≥2 embedding models benchmarked (`OD-001`) | Not Started |
| **M9** | Reranking | M8 | Reranked, deduplicated context set with confidence score | Reranked MRR beats the M8 baseline on the same set; low-confidence path triggers abstention | Not Started |
| **M10** | Grounded Generation | M9 | Answer with claim-level citations, verification result, or abstention | Every cited claim passes verification against its chunk; unanswerable questions abstain; `en` and `ja` answers both work | Not Started |
| **M11** | Evidence Inspection | M10 | Citation-to-range data, viewer highlights, retrieval trace | Clicking a citation highlights the exact page and character range | Not Started |
| **M12** | Knowledge Graph | M5 | Entities, relations, claim & evidence nodes, graph query API | Extraction precision spot-checked on a labelled sample; graph rebuilds idempotently | Not Started |
| **M13** | Conflicts and Synthesis | M12, M9 | Conflict records, numeric comparison, reliability scores, summaries | Seeded contradictory documents are flagged; false-positive rate measured | Not Started |
| **M14** | Auth and Workspaces | M2 | Users, sessions, workspaces, roles, permission checks | Role matrix tests pass; expired and revoked tokens rejected | Not Started |
| **M15** | Chat and UI | M10, M11, M14 | Streaming chat, history, document explorer, graph view, `en` and `ja` UI | End-to-end Playwright flow: sign in, upload, ask, see highlighted citation | Not Started |
| **M16** | Evaluation | M8–M13 | Metrics runner, datasets, dashboards, cost tracking | One command produces Recall@5, MRR, citation correctness, abstention accuracy, and latency report | Not Started |
| **M17** | Security and Release | all | Full test suites, security review, backups, CI/CD, deployment | Full suite green; delete-and-purge verified; backup restored to a clean environment | Not Started |

---

## 2. Milestone Acceptance Criteria (BP §7)

A milestone closes only when **every** module gate in it passes **and** the milestone integration test passes.

| Milestone | Modules | Milestone Test (Must Pass to Proceed) | Current Status |
|---|---|---|---|
| **P0 Foundation** | M0, M1, M2 | Fresh clone to running stack with one command; migrations up and down; workspace isolation test green | M0 in review; M1–M2 not started |
| **P1 Document Pipeline** | M3, M4, M5, M6 | Upload a 50-page English PDF and a Japanese PDF; both reach `ready`; offsets verified; crash-recovery test passes | Not Started |
| **P2 Multilingual RAG** | M7, M8, M9, M10 | Ask `en` and `ja` questions across both documents; answers carry verified citations; unanswerable questions abstain | Not Started |
| **P3 Evidence and Knowledge** | M11, M12, M13 | Citation click highlights exact span; graph builds; seeded conflict detected | Not Started |
| **P4 Application** | M14, M15 | Two users in separate workspaces complete the full flow in the browser with no data leakage | Not Started |
| **P5 Evaluation and Release** | M16, M17 | Full metric report from a real labelled set; security review closed; backup restore tested | Not Started |

*Note (BP §7):* Start M16's metric runner early during **P2** so retrieval and generation model choices are driven by real measurements.

---

## 3. Provisional Quantitative Targets (Unvalidated — Supporting Sources Only)

> **Important (BP §1 Rule 7, §4; `CF-024`):** The numerical targets below originate from **SRS §6.1 / §10.3** and **SAD §17**. They are **provisional targets**, NOT achieved measurements and NOT frozen BP guarantees. Formal acceptance thresholds must be calibrated against real hardware, datasets, and the M16 harness.

| Metric | Provisional Target | Source |
|---|---|---|
| Retrieval P95 latency | ≤ 2 seconds | SRS NFR-PERF-001; SAD §17 |
| End-to-end answer P95 latency | ≤ 10 seconds | SRS NFR-PERF-002; SAD §17 |
| Recall@5 | ≥ 85% | SRS NFR-PERF-003; SAD §17 |
| Recall@10 | ≥ 92% | SRS NFR-PERF-004; SAD §17 |
| Citation correctness | ≥ 95% | SRS NFR-PERF-005; SAD §17 |
| Citation coverage | ≥ 95% | SRS NFR-PERF-006; SAD §17 |
| Evidence faithfulness | ≥ 95% | SRS NFR-PERF-007; SAD §17 |
| Unanswerable abstention accuracy | ≥ 90% | SRS NFR-PERF-008; SAD §17 |
| Initial labelled evaluation dataset size | ~275 manually reviewed cases | SRS FR-EVAL-011, §11 |
| Spike Japanese tokenizer comparison | Sudachi hybrid ≥ +5 pp Recall@10 vs trigram-only | SRS §10.3 |
| Spike filtered HNSW recall | ≥ 95% of exact-search Recall@10 | SRS §10.3 |
| Spike LLM structured-output compliance | ≥ 95% schema-valid responses | SRS §10.3 |
| Spike Japanese human-reviewed answer rubric | ≥ 90% meet correctness/citation rubric | SRS §10.3 |

*Fixed/baseline engineering parameters from BP (not quality measurements):*
- RRF top candidates sent to reranker: **50** → best **8** [BP §2].
- RRF smoothing constant $k$: **60** (provisional from SAD §8.6).
- Baseline vector dimension: **1024** [BP §5].
- Baseline HNSW parameters: **`m = 16, ef_construction = 64`** [BP §5].
- Pipeline retry policy: **3 retries with exponential backoff** [BP §6].
- Supporting upload limits (`CF-006`): **50 MB**, **500 PDF pages** [SRS §4.5].
- Supporting presigned URL max TTL (`CF-035`): **60 seconds** [SRS §8.11].
- Supporting backup retention (`CF-035`): **30 days** [SRS §8.13].

---

## 4. Testing Layers (BP §7)

1. **Unit tests (`pytest`, `Hypothesis`, `Vitest`):** Pure logic — chunk boundaries, offset math, RRF formula, query normalization, error formatting, RBAC role matrix, metric calculations, UI components.
2. **Contract tests:** Shared suite proving every provider implementation (`EmbeddingProvider`, `RerankerProvider`, `LLMProvider`, `OCRProvider`, `StorageClient`) conforms to its interface protocol.
3. **Integration tests (real Docker services — never mocks):** PostgreSQL + pgvector (migrations up/down, RLS isolation, FTS/trigram/HNSW queries), Redis + Celery (crash recovery, retries), MinIO (upload, access control, purge).
4. **Golden-set regression tests:** Small fixed corpus with known answers run in CI; any drop in Recall@5 or citation correctness beyond configured tolerance fails the build.
5. **End-to-end tests (`Playwright`):** Full browser flows — sign in, upload, wait ready, ask, inspect highlighted citation — in both `en` and `ja` UI languages (`CF-003`), plus two-workspace isolation.
6. **Security tests:** Workspace/RLS isolation, prompt injection via uploaded document text, malicious/spoofed upload validation, expired/revoked token replay, canary delete-and-purge verification (including in-flight worker race — SRS §8.14).

---

## 5. Release Acceptance Conditions (M17)

1. All module gates M0–M16 and milestones P0–P4 passed with recorded evidence.
2. Full test suite (unit, contract, integration, golden-set, Playwright E2E, security) green in CI.
3. M16 evaluation report generated by one command from a real labelled English–Japanese dataset (zero fabricated metrics), with cost and latency budgets recorded.
4. Security review closed (no unresolved Critical/High issues; secret scan clean; prompt-injection tests passed; private MinIO & TLS verified).
5. Delete-and-purge canary check verified (zero remaining rows/objects/Redis payloads/log leaks per resolved `CF-015` policy).
6. Backup restored successfully into a clean environment (including deletion tombstone replay per `CF-035`).
7. Open licensing compliance reviewed (including PyMuPDF AGPL scope — `CF-030`).
8. All Critical/High conflicts in `source-conflicts.md` formally resolved via approved ADRs.

---

## 6. Anti-Break Checklist for Every Pull Request (BP §7)

- Does the change alter an interface? If yes, update the contract, bump its version, regenerate OpenAPI/frontend client if applicable, and fix all callers in the same PR.
- Does it alter the schema? If yes, add an additive Alembic migration with a tested downgrade and note re-indexing impact.
- Does it change a model or prompt? If yes, bump its version ID and run the golden set before merging.
- Does CI pass lint, typechecks, `import-linter` boundary check, unit, integration, and golden-set tests? Merge only if all pass.
