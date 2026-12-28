# P1 development validation · 27 December 2026

The implementation follows the mission intake, idempotency and event requirements in the PRD, sections 4.3, 8 and 10 of the automation preamble, sections 8 and 33 of the web design specification and the backend pack's separation of authority. The [roadmap](../docs/PROJECT_NEXUS_IMPLEMENTATION_ROADMAP.md) and [API draft](../docs/PROJECT_NEXUS_API_DATA_CONTRACTS.md) define the P1 scope. The API implements bounded text intent and two fixed profiles. The broader ticket, repository and model selection schema remains future work.

| Task | Development evidence |
| --- | --- |
| NX-201 | Binding registration checks the Workflo run and scoped mission plus Handrail tenant, environment and proposal. Server-configured binding, revocation, forced row security, pool reuse, foreign key and scope checks ran on PostgreSQL. |
| NX-202 | Applied 001, preserved a legacy row through 002 and a second migration pass, copied all 14 tables into a new database, compared rows and checked forced RLS. The disposable test administrator performed binary COPY. This is a logical restore test on one PostgreSQL host. |
| NX-203 | Exercised the transition matrix, five-command permutations with repetition, concurrent acceptance, immutable revisions, cancellation during a read, stale versions, mismatched digests, revoked bindings and terminal outcomes. |
| NX-204 | Transactional job enqueue, expired claims, retry exhaustion, interrupted dispatch, inbox duplicates, signed pages, event gaps and signature rejection. Repeated event reads returned identical signed envelopes. |
| NX-205 | Native health probes, authenticated GETs, Workflo inspection submission, Handrail staging shadow submission, receipt of preview digest, source mismatch and failure tests. Engine access uses existing Workflo v2 and Handrail v1 service contracts. |
| NX-206 | FastAPI ASGI test covered role enforcement, strict request validation, creation, concurrent replay, conflict handling, detail, cursor listing, canvas, signed history, replan, accept and cancel. |

## Results

- 67 Python tests passed, including six new P1 tests. The imported Workflo TestCaseResult data class produced a pytest collection warning.
- One end-to-end integration test passed using disposable PostgreSQL 18.4 and the Handrail SQLite pilot harness. FastAPI reported an upstream test-client deprecation warning.
- Ruff checks passed. The OpenAPI document and deployment schema were generated from the application models.
- The final synthetic workflow created Workflo inspection f54eb0c7-384e-46b9-a8bb-eb078fe2a776 and Handrail proposal 99cade71-c96d-4824-991f-7bd4b5c668ad. Nine signed Nexus events were checked. The shadow preview contained one row. No non-preview work entered the Handrail outbox. The customer tier and version were unchanged, as was the parent Workflo run. The verdict stayed unverified.

The test used temporary signing keys and signed the actual preview digest in the test adapter. The native engines did not issue production attestations. The Workflo sandbox executor remained substituted in the upstream fixture. No production identity, deployment, live target or persistent engine configuration was used. Run the [documented commands](README.md) to regenerate evidence with new IDs.
