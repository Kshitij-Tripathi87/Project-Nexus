# Project Nexus — Implementation Roadmap & Repository Task Plan

**Version:** 1.0-draft · 27 December 2026.  
**Planning baselines only:** Workflo `9782c2bd62de38c40d6e1b94506ea85b807cd2df`; Handrail `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa`.

> Proposed plan. Refresh both repo SHAs, PR heads and workflow results before implementation. No item is complete until its diff, tests, evidence and independent review are recorded.

## 0. Solo-founder execution rules

- Max two concurrent agents: one implementer, one independent read-only reviewer/tester.
- One writer per path at a time. Reviewer never patches the change being reviewed.
- Founder reviews every auth, membership, RLS, migration, lease/fencing, runtime isolation, signer/KMS, Edge/action and secret-routing diff.
- Security/lifecycle work is test-first.
- Tasks must have exact repo/base SHA/path allowlist/acceptance/test commands.
- No branch, PR, merge, release, deployment or cloud change without specific authorisation.
- Prefer additive integration and reuse over repo consolidation/framework replacement.

## 1. Repository ownership

| Concern | Canonical location | Current assets | Proposed scope |
|---|---|---|---|
| Nexus coordinator/API | Workflo initially, additive module after ADR | FastAPI CP, Postgres, missions, outbox | Nexus schema, saga, adapters, projections |
| Workflo execution | Workflo | Python worker-engine, graph/mission, sandbox/runtime | Code agent profiles, QA, attestation |
| Workflo frontend | Workflo `apps/dashboard` candidate | Next.js | Canonical app only after ADR-NX-001 |
| Handrail governance | Handrail | TS proposal/policy/Edge/worker/evidence | Verify Workflo attestation via native API |
| Handrail frontend | Handrail `apps/web` | React/Vite | Do not create parallel Nexus dashboard |
| Harness | Workflo worker-engine/contracts | Mission/graph/model primitives | Tool gateway, grants, checkpoint, QA/trace |
| Infra | Reviewed deployment directory after ADR | Starter infra/compose not production approved | Private network, DB, KMS, runner/Edge, recovery |

## 2. Day 0 — Baseline and source truth

**NX-000:** Read both repos' AGENTS/CONTEXT/README/ADR/STATUS/release docs; refresh exact branch heads and PRs; run frozen build/typecheck/lint/unit/PG/security/eval suites; record commands, environment, exit codes, test counts and NOT_RUN. Inspect Workflo mission/graph/model/runner and Handrail proposal/policy/Edge/OpenAPI paths. Reconcile source F-01..F-14 register; do not invent missing finding descriptions.

Acceptance: baseline matrix with full SHAs, current CI state, path map, release blockers and reviewer disposition.

## 3. Required ADRs

| ADR | Decision | Content required |
|---|---|---|
| NX-001 | Canonical frontend | Compare Next.js Workflo dashboard vs Handrail React/Vite; choose one, no third UI |
| NX-002 | Coordinator placement | Additive module vs separate deployable; worker role; DB roles |
| NX-003 | Saga/events | Outbox/inbox, auth, event version, retry, idempotency, reconciliation |
| NX-004 | Trust bridge | Workflo signed attestation, key rotation, Handrail verifier, deployment receipt |
| NX-005 | Orchestration | Extend Workflo graph; Temporal/LangGraph only if justified by measured need |
| NX-006 | Model router | Local/cloud, consent, region, data class, spend cap |
| NX-007 | Memory | Provenance schema, tenant filter, retention and vector/graph choice |
| NX-008 | Runtime profile | KVM strict, dev, CI, browser, observer; no fallback |
| NX-009 | Runner/Edge enrollment | Outbound identity, heartbeat, capability, lease/fencing |
| NX-010 | Data/RLS | Nexus schema/database owner, runtime roles, migrations |
| NX-011 | Region/cost | Exact India region, service inventory and pricing calculation |
| NX-012 | Evidence retention | Data classification, deletion, legal hold, export/signature |

## 4. Phase P0 — Safety regressions first (D1–D2)

### NX-101 Handrail completion fencing tests
- Repo: Handrail `packages/proposal-domain/src/service.ts` and relevant Edge worker paths.
- Tests: stale lease with receipt, missing lease token, wrong epoch, duplicate completion, old owner after reassign.
- Do not patch production code in test-only task.
- Acceptance: stale/no-token completion rejected; old completion cannot overwrite current operation.

### NX-102 Handrail shadow/live safety tests
- Prove current shadow environment blocks target writes and protected approve/apply/undo paths.
- No request-body flag or agent token can bypass shadow configuration.

### NX-103 Workflo QA result truth
- Fixtures: zero tests, malformed/truncated/missing report, wrong attempt, guest-created pass report, exit/report mismatch, stale report, upload interruption.
- Acceptance: all negative fixtures are fail/inconclusive/invalid; never pass.

### NX-104 Workflo runner/lease/teardown review
- Map current lease/fencing and strict host code; ensure no duplicate Firecracker host implementation.
- Acceptance: exact path and test gaps linked to Workflo G0–G14.

## 5. Phase P1 — Nexus durable control plane (D3–D5)

### NX-201 Identity binding
Engine mapping for Nexus org/workspace/project/environment to Workflo and Handrail native IDs. Verify via APIs, immutable binding digest, revocation state, FORCE RLS and composite FK tests. Mismatch blocks admission.

### NX-202 Nexus migration
Create missions, steps, plans, engine refs, events, outbox/inbox, evidence, attention, idempotency and usage tables. Separate migration/runtime roles. Fresh/upgrade/restore tests. No migration that resets existing data.

### NX-203 State machine
Legal transition table, CAS version, immutable accepted plan versions, cancellation and terminal verdict semantics. Property tests for illegal/replayed/reordered transitions.

### NX-204 Transactional outbox/inbox
Outbox commit atomically with mission transition, durable retry/lease/DLQ; inbox dedupe and signature/schema verification. Test crashes before/after publish and duplicate/out-of-order events.

### NX-205 Engine adapters
Typed Workflo and Handrail API clients with proper audiences, contract version, timeouts, retry classes and health probes. No direct DB access or fabricated engine state.

### NX-206 Public mission APIs
Create/list/detail/workflow/events/plan accept/cancel/replan. Tenant mapping server-side, cursor paging, strict schema and idempotency tests.

## 6. Phase P2 — Harness and intelligence (D5–D8)

### NX-301 Agent profile and grant schema
Extend Workflo registry with immutable profile IDs/versions/digests. Capability grant task-bound, short-lived, exact tools/paths/network/budget. Delegation narrowing only.

### NX-302 Tool gateway
Implement approved tools only. No generic shell, SQL or arbitrary HTTP. Per-call auth/schema/scope/budget and pre/post trace. Prompt injection cannot escape path or tool policy.

### NX-303 Task envelope/checkpoint/resume
Typed AgentTask, immutable graph version, encrypted checkpoint, lease epoch. Restart/resume requires new grant/lease validation; stale completion rejected.

### NX-304 Model router
Provider profiles, local/cloud adapters, consent/data classification, spend limit and model trace. External egress blocked unless explicitly allowed; outage cannot select unapproved/weak profile.

### NX-305 Memory v1
Start with structured provenance store + tenant/project filters; vector/graph index only after ADR. Tests for deletion, expiry, revocation, tenant isolation and no permission effect.

### NX-306 Eval harness
Versioned dataset, model/agent/harness/prompt digest, task/trajectory/adversarial evaluation. Hard security failure blocks profile promotion.

## 7. Phase P3 — QA/evidence/trust bridge (D7–D10)

### NX-401 QA profiles
Signed manifests, pinned toolchain, minimum test inventory and report schema. Full negative fixtures.

### NX-402 Host-observed execution
Record exact registered command profile, process identity, host-observed exit, timing, resource and artifact channel. Guest report is untrusted.

### NX-403 Teardown verifier
Integrate existing Workflo host teardown. No duplicate host. Residue or unknown blocks trust receipt.

### NX-404 Workflo attestation
Bind tenant/project/environment/mission/step, plan, source SHA/tree, runtime profile, runner, toolchain, test profile, QA/trust result, artifact/evidence digests, expiry and signer. Reject mismatch/revocation.

### NX-405 Deployment proof
Exact artifact digest, deployment ID, environment, identity, rollout and health. Manual demo proof labelled `human_reported_demo`. Mismatch blocks repair.

### NX-406 Handrail trust admission
Handrail validates attestation and environment/action binding. Run ID + digest supplied by caller alone must never establish trust.

### NX-407 Repair set
Five rows initial cap; one proposal per row; preview/approval per row; sequential apply; stop on failure/stale; no atomicity claim; reconcile before retry; no automatic set rollback.

## 8. Phase P4 — UI projection/Agent Trace (D8–D11)

### NX-501 Frontend ADR and shell
Choose one existing UI. Implement v1.2 design only there; dual theme, desktop viewports; no parallel dashboard.

### NX-502 Overview projections
Seven founder-selected KPI definitions, denominator/time window/freshness; engine-health strip separate. Fixture tests compare UI projection with event/SQL outputs.

### NX-503 Mission history and workflow canvas
Seven selected columns; server-projected two-lane graph and inspector; display-only drag/layout; unknown states visible.

### NX-504 Contextual approval / global attention
Pending approval discoverable globally; exact proposal review inside Mission Detail/Handrail. Human session+CSRF+SoD; no bulk approval or agent decision.

### NX-505 Agent Trace + Evidence Tree
Structured redacted trace; provenance/verification fields; no CoT/secrets. Cross-check event counts and digests.

### NX-506 Audit export
Tenant-scoped redacted export, digest/signature, expiry, access audit and independent verification.

## 9. Phase P5 — Qualification

### NX-601 Synthetic golden path
One bug, code fix, QA, demo deployment confirmation, five typed repairs, individual approvals, readback and postcheck. Three clean reset runs.

### NX-602 Failure injection
Stale row, Edge crash after commit, expired approval, runner loss, provider outage, corrupted evidence. Fail closed and reconcile.

### NX-603 Usage and cost
Meter model tokens, compute, storage, API/action; caps and reconciled totals.

### NX-604 Pilot readiness
Map to Workflo G0–G14 and Handrail release gates; record exact candidate SHA, env, test counts, artifacts, independent reviewer and GO/NO-GO.

## 10. Task graph

```mermaid
flowchart TD
 BASE[NX-000 baseline] --> ADR[NX-001..012 ADRs]
 ADR --> REG[NX-101..104 regressions]
 REG --> CORE[NX-201..206 identity / DB / saga / API]
 CORE --> HAR[NX-301..306 harness / AI]
 HAR --> QA[NX-401..407 QA / trust / repair]
 QA --> UI[NX-501..506 UI / trace / export]
 UI --> QUAL[NX-601..604 qualification]
```

UI mocks may advance in parallel, but live states and metrics cannot be marked authoritative before the read models and event contracts exist.

## 11. Demo vs shadow pilot vs live pilot vs public beta

| Capability | Demo | Shadow pilot | Limited live pilot | Public beta |
|---|---|---|---|---|
| Source | Synthetic repository | Approved source observation | Strict qualified runner | Qualified capacity and support |
| QA | Full deterministic fixture | Observe approved tests | Source-bound strict QA | Supported profile matrix |
| Handrail writes | Synthetic DB only | No customer writes | Exact allowlisted action | Feature manifest |
| Approval | Synthetic reviewer | Observe only | Real human/SoD | Full role/MFA controls |
| Evidence | Demo/dev label | Shadow evidence | Production trust chain | Retention/independent verifier |
| Deployment proof | Human demo confirmation | Observe provider receipt | Signed exact artifact receipt | Provider integrations |
| Memory | Synthetic project | Approved scoped data | Tenant memory + delete tests | Governed memory support |

## 12. Release no-go conditions

Any false QA pass, cross-tenant access, unauthorised target mutation, stale lease completion, ambiguous target effect treated as success, signer mismatch, KVM fallback, unverified teardown or hidden missing evidence is immediate NO-GO.

## 13. Coding-agent task envelope

```markdown
Task ID:
Repository:
Base SHA:
Branch:
Role: implementer | read-only reviewer
Allowed paths:
Forbidden paths:
Read first:
Goal:
Invariants:
Tests and exact commands:
Acceptance:
Do not:
Report: diff, test exit/counts, artifacts, NOT_RUN, risk, next dependency
```

## 14. Status report template

| Field | Required |
|---|---|
| Task ID | Exact |
| Repo/base/head SHA | Full hash |
| Changed paths | Exact file list |
| Tests | Command, environment, exit, counts |
| Security checks | Evidence |
| Artifacts | Path + SHA-256 |
| NOT_RUN/SKIPPED | Reason and owner |
| Remaining risk | Explicit |
| Reviewer | Independent |
| Verdict | PASS / FAIL / BLOCKED / NOT_RUN |
