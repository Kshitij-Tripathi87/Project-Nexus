# Pilot preservation register

## P8 · Mission evidence integrity · 2026-12-31

Preserved P7 main 897b7f18f7a79a8ce0f38654e55d78eb0935b184ef6d1454128314f535b8e383 and v1 audit semantics. Migration 017 adds tenant-scoped append-only records. No production migration performed. [Qualification and rollback](../integration/P8-qualification.md).

## P7 · 2026-12-30

P6 base 6df25d1 preserved. No changes to external engines or their existing local pilot patches. P7 adds migration 016, control-plane response handling, console and tests. [Qualification record](../integration/P7-qualification.md).

## P6 · 2026-12-30

P5 base 8848897 preserved. No upstream engine edits. Workflo checkout 9782c2b with existing pilot edits. Handrail checkout HEAD 1f83128 with staged tree matching 6f291be and existing working-tree pilot edits. Qualification uses these local fixtures only. See [P6](../integration/P6-qualification.md).

## Managed identity increment

[Local regression evidence](../integration/identity-qualification.md) covers the original All missions and read-only shadow paths alongside an optional managed console. Keep the disposable demo separate. Drain legacy processes before enrolling a tenant. No customer writes or external inference.

## Frozen references

Repository [Project Nexus](https://github.com/Kshitij-Tripathi87/Project-Nexus), branch `feat/mission-console-evidence`. The working tree was clean at intake. No branch reset or historical checkout was performed.

| Reference | What was inspected |
|---|---|
| Historical `7a079bec8e804d1ecaa62c109552d94a5c55bac9800f79cc77d08f303e9a9552` | Tree `f27477f90cd148d1f6367824819675af262cd0a9c5147a7f7e5c6e13c2fd1d30`. API, coordinator, verifier, export table and [historical validation](../integration/console-validation.md). Reproduced unit checks in a separate Git archive. |
| `43c2d5c` | Added signed shadow permissions, four ordered reservations, worker session revalidation and migration 004. Preserve these too. |
| Intake `6330701bbc54f64a2de4974d496ad89f4af99eb5813ac2c43b6b6106894992f8` | Added CI. [PR 2](https://github.com/Kshitij-Tripathi87/Project-Nexus/pull/2) open with this exact head at inspection. [Both CI jobs passed](https://github.com/Kshitij-Tripathi87/Project-Nexus/actions/runs/52229356986). CI uses simulated engine HTTP responses. |
| Engine dependencies | Workflo `9782c2bd62de38c40d6e1b94506ea85b807cd2df` and Handrail `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa`. Local integration checkouts with the repository patches. See [setup](../integration/setup.ps1). |

## Regression contract

Each row is a release invariant. Paths are relative to the repository root. Evidence IDs refer to the [validation record](../integration/production-readiness.md). Require review and explicit owner approval before weakening a row.

| Capability and owner | Source and dependency | Required check and evidence | Current limit |
|---|---|---|---|
| Console and identity · Nexus | console/main.jsx, nexus/runtime.py, nexus/api.py, /console/, /nexus/v1/me, configured grants | integration/browser.mjs and api_checks.py. Reader cannot create, sign-out clears session, stale decisions fail, no simulated data fallback. C | Opaque bearer, one binding per deployment. Reload signs out. |
| Mission lifecycle · Nexus | nexus/api.py, control.py, /missions, /workflow, /plan/accept, /replan, /cancel. PostgreSQL 001–002 | test_p1.py, test_engines.py, api_checks.py. Check version, digest, expiry, idempotency and cancellation races. A, B, C | Fixed profiles. Plan review conveys no business authority. |
| Tenant boundaries and recovery · Nexus | control.transaction, runtime.connections, migrations 001–004. Owner separate from runtime | integration/recovery.py, test_engines.py, api_checks.py. Reapply, preserve event IDs, compare all rows and forced RLS, reject foreign mappings. B, C | Logical restore on a single host. Process selects tenant context. |
| Workflo inspection · Workflo | nexus/engines.py, observe.py, /v2/runs/{run}/missions and /v2/missions/{id} | test_observe.py, test_p1.py and test_engines.py. Fail closed on wrong run, commit, incomplete evidence or timeout. A, C | Admission inspection on an existing run. Upstream sandbox executor substituted. |
| Typed preview · Handrail | engines.execute_shadow, integration/shadow.mts, /v1/change-proposals, staging Edge fixture | test_engines.py and browser.py. Require one preview row, same tier and version, zero non-preview tasks. C | No live authority, approval or undo. |
| Dispatch · Nexus | dispatch.py, control.checkpoint, runtime.worker, outbox and dispatch_grants | test_dispatch.py, api_checks.py. Reject stale worker, reordered calls, expired grants and session replacement. C checks four reservations. B covers concurrent calls. | Fixed worker only. No delegation, filesystem or model tools. |
| Events, evidence and audit · Nexus | events.py, audit.py, /internal/v1/events, /events, /export, Ed25519 pins | test_audit.py, api_checks.py, browser.py. Reject wrong scope, altered content, gaps and expiry. Verify downloaded JSON with external key and expected version. A, B, C | Snapshot integrity only. Stored file remains readable after expiry. |
| Standalone design demo · separate Node process | domain.js, server.js, tests/*.test.js, SQLite | npm test. Preserve expiry, cancellation and replay checks. A | No production evidence. |

## Durable flow and recovery

001 stores bindings, missions, plans, events, outbox and observations. 002 adds mission_steps, engine_refs, evidence_refs, attention, usage_ledger, idempotency, inbox and deliveries. 003 records snapshot issuance in exports. 004 stores dispatch_grants privately. Use migration filename order, transaction-local tenant scope, composite foreign keys and forced RLS. See [operator guidance](../nexus/README.md).

Creation validates existing engine references. Replanning appends a revision while awaiting review. Acceptance enqueues work atomically. Leases fence the worker and expire after 45 seconds. Pure reads have bounded retries. After dispatch starts, an uncertain effect or cancellation requires review before any further command. Observation never implies resolution. Signed events provide facts only. Restore into a separate database, compare rows and isolation policies, then reconcile native records before resuming a queue. Never replay an ambiguous command to test recovery.

## 2026-12-30 authenticated mission intake and shadow review

Preserve newest-first keyset ordering across status changes, scoped cursors, plan revision and stale-command checks, signed human attestation history, blocked deployment on digest mismatch, and customer ID redaction. The inspector reads a single native support-tier preview per mission. Independent shadow feedback annotates observed missions only. No dispatch, approval or target operation is defined for feedback. The disposable BUG-101 journal and synthetic apply flows remain separate. See integration/production-readiness.md.

## 2026-12-30 mission history compatibility

Keep the original ascending UUID traversal for unversioned clients. All missions selects chronological order explicitly. Preserve immutable first-event dates, undated rows last, scoped search totals, signed exclusive cursors, same-key create recovery, and session clearing on access loss. Review the PostgreSQL and Edge checks in integration/production-readiness.md. The customer path creates a Nexus observation plan only.

## P9 · 31 December 2026 · Shadow only

Baseline 2d02f358112b370f9d58f1e13c816f96fed813aa5208aee24c4e2b5481d86f48. Preserve migration 018, per-record history, actor separation, stale and completed signed sets, restore order and the mission/outbox claim lock. See [P9 qualification](../integration/P9-qualification.md) for reproduction and rollback. Managed multi-record evidence uses provider doubles. Joined native managed acceptance, trusted regression receipts, customer identity qualification, independent review and Gate B remain open. Production NO-GO. No customer writes, autonomous repair or external inference enabled.

## P10 · 31 December 2026 · Local staging

Preserve P9 at 27081fd, migration 018, source-bound inspection readback, role separation and signed record history. [P10 qualification](../integration/P10-qualification.md) records the native authenticated local run, live GitHub check, matched source package and five feedback decisions with zero target changes. Independent QA, managed identity with native engines, external deployment verification, key custody, independent review and Gate B remain open. Production NO-GO. Shadow only.


## P11 | 31 December 2026

[Staging evidence](../integration/P11-qualification.md) covers five Workflo regressions, concurrent reads and the native shadow journey with zero target changes. Defect-specific QA, independent key custody, live deployment proof and independent review remain blocked. Production and customer writes remain closed.

## P12 · 31 December 2026

Preserve P11 at 16dd527 and the [P12 evidence boundaries](../integration/P12-qualification.md). Handrail ca81267 staging, Workflo revision-retention regression and a separate local observation process. Keep the five-row target read-only. Customer defect coverage, external rollout, independent key custody, enterprise identity, independent review and Gate B remain open. Production NO-GO.

## P13 · 31 December 2026

Preserve P12 at 36bd413 and both pinned app commits in [P13 qualification](../integration/P13-qualification.md). Native Workflo probes and loopback staging cover active Pro routing. Handrail remains read-only. Independent external deployment, key custody, enterprise identity, independent review and Gate B remain outstanding. Production NO-GO.

## P14 · 31 December 2026

Preserve P13 and both app commits. [P14 qualification](../integration/P14-qualification.md) adds a private immutable AWS staging version with independently fetched package and invocation evidence. Same-account observation does not establish independently administered trust. Workflo service deployment, enterprise identity, external review, independently managed signing and Firecracker/KVM Gate B remain open. Shadow only. Production NO-GO.

## P15 · Staging observation guard

P14 base 5e360d5. Separate signed staging receipts gate AWS shadow reviews. Preserve prior journals. Production NO-GO pending independent identity custody, durable rollback protection, supervised observer qualification, external review and Gate B. See integration/P15-qualification.md.

## P16 · Private AWS observation

P15 base f5bce2e. KMS-signed synthetic shadow review, scheduled heartbeat and single-host replay protection. Preserve signed journals. Separate administration, multi-host recovery, independent QA, hardware isolation and sustained subscriber operation remain open. See integration/P16-qualification.md.

## P17 · Shadow review continuity

Baseline d7d73ff. See integration/p17/RELEASE.md and baseline.json. Gate B, isolated change, independent QA, supervised staging endurance and customer qualification remain open. No business authority.

## P18 · Preservation

Rechecked the archived P17 mission at baseline 6f476a6 with stricter JUnit validation. Five historical shadow agreements remain intact. [Results and limits](../integration/p18/README.md).

## P19 · Shadow only

[Preflight and worker diagnostics](../integration/p19/README.md) on the P18 parent. No application, engine or authority changes.

P19.1–6 preserved the P19 source baseline and signed historical evidence. New UI evidence is synthetic and does not alter the approval decision. See integration/p19/README.md.

P20 preserves P19 at a288caf and pins Workflo 313f558. [Local evidence](../integration/p20/README.md) remains synthetic and outside release assurance.

P21 retains Nexus 8ac7f1f and consumes Workflo 36ce7e1. [Reproduction](../integration/p21/README.md) covers scoped lease recovery and signed HTTP comparisons.

P22 adds a separate opt-in shipping lab over cb5db3c with Workflo 133d5fc. [Runbook](../integration/p22/README.md). Preserve previous rehearsal modes.

P23 preserves 26dba15 with Workflo cd2e695. [Local revision workflow](../integration/p23/README.md) requires explicit development mode.

## P24 · Synthetic two-file review

Workflo 148d4d81 and Nexus integration/p24 add optional local inference, semantic retrieval and static QA. Preserve the P23 profile. No customer writes or external inference. Independent administrative custody and Gate B remain unproven. Production NO-GO. See integration/p24/README.md.

## P25 · Offline model qualification

Workflo d1b51f2 and Nexus integration/p25 add an opt-in CLI with four seeded method completions and two signed reference evaluations. P24 web routing unchanged. No target execution or external inference. Gate B, independent custody and package-level tests outstanding. Production NO-GO. See integration/p25/README.md.

## P26 · Historical console lab

Workflo e9d1e3f and integration/p26 add opt-in, local shadow repairs for two historical cases. Signed static comparison only, with a narrowed Click reference. Preserve P25. Gate B, independent custody, package execution and recovery remain open. Production NO-GO.

## P27 · Blind historical qualification

Workflo 64121bb9 and integration/p27 add dependency ranking, a pinned 1.5B local model and single-host durable shadow jobs. Zero exact repairs across six primary blind cases. Separate named diagnostic also missed. Preserve P26. No customer or production execution. Gate B and production remain blocked.

## P28 · Hybrid function retrieval and twenty-case historical evaluation

Workflo e8db13c1 and integration/p28 add lexical and local statistical retrieval, dependency expansion, two-round offline proposals and an experimental indexed-statement protocol. Twenty fresh historical cases attempted, 11 correct top files, 19 correct shortlist files, 9 complete shortlist coverages, 5 returned model responses, zero valid or exact patches and 15 blocked attempts. No historical package tests or proposals executed. P24 authenticated regression preserved; P27 console and durable scheduler untouched. Separate indexed diagnostics returned two real 3B responses: one valid wrong-file patch, one syntax rejection, zero exact repairs. Larger-model cohort completion and repair accuracy remain unqualified. See integration/p28/README.md. Gate B, independent behavioral QA, customer access and production release remain NO-GO.


## P29 · Hierarchical retrieval, bounded patch protocol and separate QA

Workflo 50f0559 and integration/p29 add AST module/class/function/statement indexing, ranking, iterative local exploration, bounded replacement and signed independent static audit. All 20 fresh historical inputs returned genuine local results (40 calls, 18 actual 3B and 2 actual 7B after resource fallback); five valid static candidates; zero exact historical fixes. Paired same-cohort P28/P29 full line coverage fell from 7/20 to 0/20, so P29 remains opt-in and accuracy gate FAIL. Historical behavioral QA was not run: Gate B and independent custody blocked. Real synthetic 8-test before/after QA and authenticated P24 preservation passed. Shadow-only, no customer/production writes, no external inference. See integration/p29/README.md for evidence and qualification limits.

## P30 · Adaptive context and QA authority hardening

Workflo 2b96dcd (draft PR #192) introduces bounded read-only context and stricter anchor validation. Nexus rejects QA role-key reuse and non-shadow or ambiguous signature metadata. On the previously studied P29 cohort, complete changed-line coverage rose from 0/20 to 12/20; this is not a fresh blind run or repair-success result. P29 accuracy gate remains FAIL. Selected Nexus regression: 116 passed; real disposable PostgreSQL: 48 passed, 1 skipped, schema replay and restore 42 tables. Full Workflo suite: 230 passed, 10 baseline-reproduced AF_UNIX host restriction failures, 3 skipped. No new inference or historical code execution. Gate B, independent custody, behavioral historical QA, customer access and production execution remain blocked. See integration/p30/README.md for reproducibility and limitations.

### P30 shadow review follow-up

The authenticated five-record browser journey passed twice under the original deadline. Handrail's full security suite passed all 79 tests on the current development pin with PostgreSQL and serial workers. Workflo CI passed 240 worker tests with three skips. Offline evidence verification now enforces each review action, outcome and proposer binding. A separate native rehearsal reproduced the synthetic defect through Workflo and obtained five read-only previews on the P12 Handrail integration pin. Gate B and independent behavioral QA remain open. See integration/p30/README.md.
