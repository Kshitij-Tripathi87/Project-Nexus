# PROJECT NEXUS — TECHNOLOGY, AUTOMATION & ENGINEERING PREAMBLE

**Document ID:** NX-TECH-001  
**Version:** 1.0-draft  
**Date:** 27 December 2026  
**Status:** Proposed implementation contract; not evidence of implementation  
**Companion:** `PROJECT_NEXUS_PRD.md`, `PROJECT_NEXUS_WEB_DESIGN_SPEC.md`, `PROJECT_NEXUS_CODING_AGENT_CONTEXT.md`

---

## 0. How to use this document

This document is the engineering preamble and operating contract for building Project Nexus from the current Workflo and Handrail repositories. It is intended to be read before any code-changing agent task or founder-led implementation session.

The document distinguishes four kinds of statements:

- **Observed:** repository facts or current source state checked at the dated baseline.
- **Existing engine contract:** behaviour already owned by Workflo or Handrail; implementation still requires source inspection and test proof.
- **Proposed Nexus contract:** the new cross-engine product behaviour to implement.
- **Decision required:** a choice that must be made through an ADR before the affected implementation is committed.

Never turn a proposed path, endpoint, table, automation, metric or test into a statement that it already exists. Git repositories remain the source of truth for executable code. This document is an implementation specification, not a source dump.

## 1. Mission and product architecture

### 1.1 Product definition

Nexus is one customer-facing engineering product that takes a ticket from investigation through a code fix and governed data repair to independently verified outcome. Its customer-visible identity is unified: one workspace/project model, one mission/run history, one web application, one public API origin, one CLI named `nexus`, one evidence index and one billing/usage view when billing is introduced.

The engines are not interchangeable modules and are not merged into a single trust authority.

| Component | Owns | Must never own |
|---|---|---|
| Nexus coordinator | Mission lifecycle, cross-engine dependencies, durable handoffs, identity mapping, aggregate projections, event correlation and final mission verdict | Target action execution, Workflo execution attestation signing, Handrail policy decisions, human approvals |
| Workflo | Repository/source workflow, agent execution, build/test/QA, execution runtime, sandbox teardown evidence and Workflo-signed execution receipts | Target database credentials, arbitrary production data reads/writes, Handrail approvals or action dispatch |
| Handrail | Action catalog, proposal admission, policy evaluation, preview, approval, Edge/worker execution, target operation ledger, readback, reconciliation and conditional compensation | Code planning/editing, repository mutation, interpreting tests as its own proof, granting Nexus or agents implicit approval authority |
| Web application | Safe customer interaction, visibility, approvals through Handrail-authenticated human routes, mission inspection | Trust adjudication from presentation data, direct target mutation, browser-side policy decisions |
| `nexus` CLI | Setup, mission creation, progress/status, plan review, code handoff, deployment confirmation and safe command invocation | Bypassing authorization, impersonating a human reviewer, storing broad production secrets, declaring unverified success |

### 1.2 The brothers rule

Workflo and Handrail are both required for a supported complete Nexus mission. A mission cannot be marked complete if one engine's required result is missing. The safety exception is intentional: Handrail's kill switch, approval expiry, reconciliation, conditional undo, revocation and audit export remain operable while Workflo is unavailable. This is not a standalone customer workflow that bypasses Workflo; it is a safety capability needed to manage in-flight external effects.

### 1.3 Demo journey

The first pilot demonstrates a signup bug that incorrectly assigns `standard` support tier to paid customers instead of `priority`.

1. Engineer creates or imports a ticket.
2. Nexus validates workspace, repository, environment and workflow policy.
3. Workflo investigates and proposes a typed code/test plan.
4. Human accepts the plan.
5. Workflo creates a scoped branch, writes a failing regression test, implements the fix and executes the allowed test profile.
6. An independent QA/trust verifier decides whether evidence is sufficient. The agent cannot declare itself successful.
7. The engineer reviews and merges the code change through the normal source-control process.
8. The exact build artifact is deployed to the declared synthetic environment. Nexus obtains a deployment receipt or records an explicitly labelled human-reported demo attestation.
9. Workflo emits a signed execution attestation binding the mission, plan, source commit, tested artifact, test manifest/results, evidence digest and runtime profile.
10. Nexus validates the attestation and sends Handrail a typed proposal for each predeclared affected row. The demo uses up to five manually identified synthetic records.
11. Handrail previews the exact action and resource version, evaluates policy and stores an approval bound to the immutable proposal and preview digest.
12. A human reviewer approves through an authenticated browser session. Agent credentials cannot approve or undo.
13. Handrail applies one row at a time. Stop at first non-APPLIED or ambiguous outcome. Reconcile before any retry.
14. Workflo performs the permitted read-only postcheck against the named environment. Handrail provides authoritative target readback.
15. Nexus computes a verdict from verified engine state and presents a single linked mission evidence record.

### 1.4 Architecture decision: unified experience, separate runtimes

Do not collapse the Python/FastAPI Workflo engine and TypeScript/Fastify Handrail engine into one deployable merely because Nexus has one product surface. Use one public-facing Nexus experience with authenticated internal service contracts. The integration layer can initially be implemented as a thin service in the most suitable existing control plane only after an ADR chooses the canonical owner. Keep domain service code in the repository that already owns it.

Recommended first deployment topology:

- One customer-facing web origin and one public API origin.
- One `nexus` CLI distribution/command.
- One small Nexus orchestration service or well-isolated coordinator module with a durable mission store.
- Workflo remains a separately deployable Python engine and runner boundary.
- Handrail remains a separately deployable TypeScript engine and Edge/worker boundary.
- A shared managed PostgreSQL cluster may be used for cost only if databases/schemas, roles, credentials, backups, migrations and ownership stay separated. Separate databases are preferred when operationally affordable. No cross-domain transaction assumptions.
- Durable outbox/inbox events and correlation IDs connect engines. Do not use synchronous cyclic calls.

The 12-day pilot may run the public control plane and mission coordinator in a constrained deployment, but it must not move engine authorities into the wrong repository or silently turn service boundaries into direct table access.

```mermaid
flowchart TB
  ENG[Engineer / reviewer] --> WEB[Nexus Web]
  ENG --> CLI[nexus CLI]
  WEB --> PUB[Public Nexus API]
  CLI --> PUB
  subgraph NX[Nexus coordination boundary]
    API[Mission API]
    SAGA[Deterministic saga coordinator]
    DB[(Nexus mission DB)]
    IN[Inbox / outbox]
    API --> SAGA
    SAGA --> DB
    SAGA --> IN
  end
  PUB --> API
  IN <--> WFAPI[Workflo API]
  IN <--> HRAPI[Handrail API]
  subgraph WF[Workflo trust boundary]
    WFAPI --> WFCP[Workflo control plane]
    WFCP --> WFR[Qualified runner]
    WFR --> REPO[Scoped repository snapshot]
    WFR --> QA[Independent QA / teardown verifier]
    QA --> WFS[Workflo signer]
  end
  subgraph HR[Handrail trust boundary]
    HRAPI --> POLICY[Action catalog + policy]
    POLICY --> APPROVAL[Human approval]
    APPROVAL --> EDGE[Outbound Edge / worker]
    EDGE --> ADAPTER[Typed target adapter]
    ADAPTER --> TARGET[(Customer target DB/API)]
    TARGET --> LEDGER[Target operation ledger + readback]
  end
  WFS --> NX
  LEDGER --> HRAPI
  WFAPI --> IN
  HRAPI --> IN
```

### 1.5 Sequence and saga view

```mermaid
sequenceDiagram
  participant U as Engineer
  participant N as Nexus
  participant W as Workflo
  participant H as Handrail
  participant R as Human reviewer
  participant T as Target environment
  U->>N: Create mission from ticket
  N->>W: Start scoped analysis and plan
  W-->>N: Typed plan + evidence refs
  N-->>U: Plan review
  U->>N: Accept plan revision
  N->>W: Execute accepted plan
  W-->>N: QA + signed execution attestation
  U->>N: Confirm exact deployment identity
  N->>N: Validate attestation/deployment binding
  N->>H: Submit typed repair proposals
  H-->>N: Preview/policy decisions/digests
  N-->>R: Review links
  R->>H: Approve exact proposal and preview
  H-->>N: Approval events
  N->>H: Request apply for row 1
  H->>T: Execute bounded typed action
  T-->>H: Target ledger/readback
  H-->>N: Action receipt
  Note over H,N: Repeat sequentially; stop at first failure or unknown
  N->>W: Run read-only postcheck
  W-->>N: Signed postcheck evidence
  N->>N: Deterministic completion adjudication
  N-->>U: Mission outcome + evidence manifest
```

## 2. Repository baselines and source authority

### 2.1 Observed baselines checked 27 December 2026

| Repository | Default branch | Exact main SHA | Language / role | Baseline interpretation |
|---|---|---|---|---|
| `Kshitij-Tripathi87/workflo` | `main` | `9782c2bd62de38c40d6e1b94506ea85b807cd2df` | Python engine/control plane and Go CLI/runtime components | Existing Workflo snapshot; production readiness remains a separate gate |
| `Kshitij-Tripathi87/Handrail` | `main` | `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa` | TypeScript/pnpm monorepo, Fastify control plane, React/Vite web, Edge/worker and policy/action packages | Existing Handrail snapshot; integration is proposed |

The observed exact-SHA push workflow runs returned completed/success for Workflo (`Security Scan`, `Workflo QA`, `linux-gate`, `workflo CLI`, `Worker Engine CI`, `Architecture Review`, `CD`, `CI`) and Handrail (`Handrail CI`). This is not production qualification or proof of a real target deployment. Refresh both repository baselines and all branch protections/CI checks immediately before implementation.

### 2.2 Handrail pull request history guard

- PR #14 identity persistence and membership: merged.
- PR #15 OIDC membership/session integration: merged.
- PR #17 hosted control-plane/org lifecycle, invitations, billing and console: merged at the baseline SHA above.
- PR #16 large implementation dossier: closed and unmerged; do not treat its contents as live code or authoritative main state.

### 2.3 Baseline refresh procedure

Before a task:

1. Fetch the repository's default branch and exact current SHA.
2. Compare it with the baseline recorded above.
3. Read root `AGENTS.md`, `CONTEXT.md`, relevant ADRs and package-specific instructions.
4. Read the actual file and actual callers/tests; never rely only on this document's proposed paths.
5. Check open PRs and in-progress workflows for overlapping work.
6. Record the task's base SHA, branch name, allowed paths and test commands in the task issue/agent envelope.
7. If a baseline has moved, rebase task assumptions and rerun affected tests before continuing.

### 2.4 Repo ownership map — proposed, must be confirmed by ADR

| Product capability | Source of truth / proposed owner | Integration responsibility |
|---|---|---|
| Workflo repository execution, agent runtime, QA and signer | Workflo repository | Expose authenticated, versioned mission-facing API/attestation |
| Handrail actions, policy, approvals, Edge, target ledger, undo | Handrail repository | Accept only validated Workflo attestations and Nexus-scoped action metadata |
| Mission ledger, cross-engine event contracts and public mission view | Nexus coordinator (new, small and isolated) | Own saga transitions and projections |
| Customer dashboard | Candidate: Workflo maintained `apps/dashboard`, pending ADR | Consume Nexus APIs; do not fork/duplicate Handrail console as a competing product |
| One public CLI | Candidate: extend/wrap maintained Workflo Go CLI, pending ADR | Preserve native Workflo commands behind `nexus` namespace or provide a single binary entry point |
| Nexus public API façade | Pending ADR; do not assume Handrail TS `apps/control-plane-api` owns Workflo internals | Call narrow authenticated engine APIs; no cross-domain DB writes |

Do not implement a TypeScript Workflo engine under Handrail's `packages/workflo`. A thin generated/API client is acceptable if the repository boundary and owner are explicit. Do not create both `apps/dashboard` and `apps/web` as two customer dashboards. Pick one canonical frontend and redirect/retire the duplicate path through an ADR.

## 3. Technology stack and version policy

### 3.1 Existing engine stacks

| Layer | Workflo | Handrail | Nexus integration approach |
|---|---|---|---|
| Language | Python for control plane/agents; Go CLI/runtime pieces | TypeScript | Avoid rewriting either engine |
| API | FastAPI-based control plane | Fastify-based control plane | Versioned HTTPS service APIs, OpenAPI/JSON Schema contracts |
| UI | Maintained Next.js dashboard candidate | React/Vite operator console | One customer-facing UI after canonical frontend ADR |
| Data | PostgreSQL and Workflo-owned persistence | PostgreSQL with tenant/RLS-oriented stores | Separate ownership; no shared ORM models |
| Workers | Workflo runner/supervisor/guest execution | Handrail workers and Edge gateway | Durable asynchronous orchestration |
| Trust | Workflo receipt/signer/QA/teardown | Handrail policy/approval/action receipt/target ledger | Verify each issuer separately; Nexus signs neither engine claim |

### 3.2 Handrail runtime pin

Observed repository context: Node 24-compatible runtime and pnpm `11.24.0`. Use Corepack and frozen lockfile as declared by the repository. Do not update package manager/runtime versions as part of Nexus feature work unless the version change is a separately reviewed task.

```bash
corepack enable
corepack prepare pnpm@11.24.0 --activate
pnpm install --frozen-lockfile
```

The following are reference commands only; confirm exact root/package scripts and environment prerequisites from current `package.json`, workflows and `AGENTS.md` before running:

```bash
pnpm -r build
pnpm -r typecheck
pnpm -r lint
pnpm -r test
```

### 3.3 Workflo runtime pin

Do not infer or invent a specific Python/Go version from this document. Inspect Workflo `pyproject.toml`, toolchain files, `go.mod`, container manifests and CI workflows. Use the versions pinned by the repo. Keep dependency lifecycle hooks and source builds out of the supervisor host. Existing Workflo guidance requires qualified Firecracker/KVM for production untrusted source execution; Docker/bwrap are development/CI only and must not be silently substituted.

### 3.4 Nexus additions — proposed, subject to stack ADR

- Contract format: OpenAPI 3.1 for HTTP and JSON Schema for durable envelopes.
- IDs: UUIDv7 or existing repository-native IDs where compatibility requires; no cross-engine ID equality assumptions.
- Hashes: SHA-256 over canonical JSON payloads with explicitly versioned canonicalization.
- Signatures: use Workflo and Handrail's own signing authorities. Do not introduce one shared private key.
- Async workflow: transactional outbox/inbox in each owning DB; at-least-once transport plus idempotent consumers.
- API transport: HTTPS for public and internal service contracts; authenticated service identity and audience restrictions.
- Frontend: follow the selected canonical app's existing stack and component system.
- CLI: one executable command namespace; do not duplicate runner logic.
- Observability: structured logs, metrics, traces and immutable domain evidence references; avoid logging source secrets or raw customer records.

## 4. Identity, tenancy and authorization

### 4.1 Canonical identity mapping

Nexus introduces a mapping layer; IDs across products are not interchangeable.

```text
nexus_org_id       -> workflo_org_id
                   -> handrail_org_id / handrail_tenant_id
nexus_workspace_id -> workflo_workspace_id
nexus_project_id   -> workflo_project_id / repository_binding_id
nexus_environment_id -> workflo_environment_id
                      -> handrail_environment_id
nexus_user_id      -> federated identity subject + engine membership mapping
```

Fields in the mapping record:

| Field | Meaning | Constraint |
|---|---|---|
| `id` | Nexus mapping record ID | Immutable primary key |
| `nexus_org_id` | Nexus organisation | Required; tenant-scoped |
| `nexus_workspace_id` | Nexus workspace | Required; same tenant |
| `nexus_project_id` | Nexus project | Required; same tenant |
| `nexus_environment_id` | Nexus environment | Optional during setup; required for target action |
| `engine` | `workflo` or `handrail` | Enum |
| `engine_org_id` | Native engine org identifier | Required; never infer from Nexus ID |
| `engine_workspace_or_tenant_id` | Native workspace/tenant | Required where engine supports it |
| `engine_project_or_env_id` | Native project/environment | Explicit type and value; no mixed-purpose field in final schema |
| `mapping_version` | Version of mapping | Monotonic |
| `status` | `pending`, `active`, `revoking`, `revoked`, `error` | Transition validated |
| `verified_at` | Last membership/permission validation | Timestamp |
| `created_by` | Human principal | Audit field |

Do not store multiple identifier types in an untyped `target_id` field if that allows accidental cross-linking. Prefer separate typed columns or a strict discriminated union.

### 4.2 Authorization rules

- Every server request derives principal, organisation, tenant and permission from verified identity/session/token claims and server-side membership; do not trust request body identity fields.
- Agent tokens are scoped to mission, step, tools, project/environment and expiry; they cannot approve, reject, undo, alter policy, grant capabilities or fetch secrets.
- Human approvals require an authenticated human session, tenant-scoped membership, role check, CSRF protection and exact preview/action digest binding. Require step-up/MFA where Handrail policy indicates.
- Nexus may display authorization state; Handrail remains authority for action approval and policy result.
- Revocation blocks new mission/step grants immediately and requests engine-level revocation. Record each engine acknowledgement; revocation is not assumed atomic across services.
- No `approve all`, broad `admin` agent role or permission expansion from natural-language request.

### 4.3 Tenant isolation

- Force PostgreSQL RLS on every tenant-owned Nexus/Handrail row.
- Application runtime DB role must not own protected tables, be superuser or have `BYPASSRLS`.
- Set tenant context transaction-locally and clear it safely on pooled connections.
- Use composite foreign keys or equivalent invariant to prevent cross-tenant joins.
- Test cross-tenant SELECT/INSERT/UPDATE/DELETE, pool reuse, concurrent tenants, rollback and `SECURITY DEFINER` routines.
- Nexus may store pointers/digests to engine evidence; it must not copy entire source repositories or raw target records into its own DB by default.

## 5. Mission domain model

### 5.1 Core entities

| Entity | Owner | Required fields | Purpose |
|---|---|---|---|
| `Mission` | Nexus | `id`, tenant/workspace/project/environment IDs, title, ticket ref, lifecycle status, current plan revision, created/updated timestamps, initiator | Aggregate mission record |
| `PlanRevision` | Nexus | `mission_id`, `revision`, schema version, plan digest, typed steps, risk classification, accepted_by/at, supersedes | Immutable accepted plan version |
| `MissionStep` | Nexus | `mission_id`, `step_id`, kind, engine, dependency IDs, status, attempt, budget, idempotency key, input/output refs | Saga step |
| `MissionEvent` | Nexus | event ID, mission/step IDs, sequence, type, actor, timestamp, payload digest, correlation ID | Append-only mission timeline |
| `EngineBinding` | Nexus | mission/step ID, engine name, native run/proposal/action ID, contract version | Maps to native engine domain record |
| `RepairSet` | Nexus projection | mission ID, action contract/version, target/env, row count, set status, stop policy | Bounded list of individual Handrail proposals |
| `RepairItem` | Nexus projection | set ID, ordinal, target identity hash, proposal ID, before/after digest, approval state, apply state, readback | Per-row mission tracking; source of truth for action state remains Handrail |
| `EvidenceReference` | Nexus | mission/step, engine, evidence URI/ref, digest, issuer key ID, verified status, retention metadata | Evidence index, not substitute evidence |
| `OutboxEvent` | Nexus | ID, aggregate ID, type, schema version, payload, digest, attempts, next_retry_at, delivery state | Durable event delivery |
| `InboxEvent` | Nexus | source engine, event ID, schema, digest, received_at, processed_at, result | Deduplicate and process engine events |
| `IdentityBinding` | Nexus | nexus IDs, engine IDs, mapping version/status | Explicit ID mapping |

### 5.2 Proposed mission states

Use a finite transition table enforced by server-side code and persisted event history. Suggested states:

`created`, `investigating`, `plan_ready`, `awaiting_plan_acceptance`, `coding`, `qa_pending`, `code_ready`, `awaiting_deployment_confirmation`, `deployment_verified`, `repair_proposing`, `awaiting_repair_approval`, `repair_ready`, `applying`, `reconciling`, `postchecking`, `verified_complete`, `needs_human`, `failed`, `abandoned`, `compensating`, `compensated`, `applied_unverified`.

Do not overload a single mission status to represent the underlying Workflo attempt, Handrail proposal, deployment and each repair item. Store independent engine sub-states and derive the aggregate mission projection.

```mermaid
stateDiagram-v2
  [*] --> created
  created --> investigating
  investigating --> plan_ready
  plan_ready --> awaiting_plan_acceptance
  awaiting_plan_acceptance --> coding: human accepts revision
  coding --> qa_pending
  qa_pending --> code_ready: independent QA verified
  qa_pending --> needs_human: fail / inconclusive
  code_ready --> awaiting_deployment_confirmation
  awaiting_deployment_confirmation --> deployment_verified: exact artifact receipt
  awaiting_deployment_confirmation --> needs_human: mismatch / human demo attestation only
  deployment_verified --> repair_proposing
  repair_proposing --> awaiting_repair_approval
  awaiting_repair_approval --> repair_ready: all required previews approved
  awaiting_repair_approval --> needs_human: reject / stale / expiry
  repair_ready --> applying
  applying --> reconciling: timeout / lost acknowledgement
  applying --> postchecking: all repairs applied
  reconciling --> applying: outcome proven not applied and replay permitted
  reconciling --> needs_human: unknown / conflicting
  postchecking --> verified_complete: all deterministic predicates pass
  postchecking --> applied_unverified: action applied but postcheck not proven
  verified_complete --> compensating: new approved compensation requested
  compensating --> compensated
  compensated --> needs_human: outcome needs review
  needs_human --> investigating: new plan revision accepted
  created --> abandoned
  plan_ready --> abandoned
  awaiting_plan_acceptance --> abandoned
```

### 5.3 Plan immutability

- Every accepted plan is an immutable `PlanRevision`.
- Any edit that changes steps, target, action args, permissions, runtime profile, tests or required evidence creates a new revision and digest.
- Pending approvals attached to superseded plans are revoked/expired; never mutate a plan that has already been approved.
- Plan acceptance binds human identity, revision, digest, timestamp and auth context.

## 6. Workflo execution attestation contract

### 6.1 Required envelope fields

Workflo must issue an attestation verifiable using its own trusted signing identity. Nexus must not re-sign or fabricate this receipt.

| Field | Type | Required | Validation |
|---|---|---:|---|
| `schema_version` | string | yes | Supported version allowlist |
| `issuer` | URI/string | yes | Trusted Workflo issuer identity |
| `audience` | string | yes | Bound to Nexus/Handrail integration context |
| `key_id` | string | yes | Known, active, non-revoked key |
| `issued_at` / `expires_at` | timestamp | yes | Bounded validity window; clock skew policy |
| `nexus_mission_id` | UUID/string | yes | Exact mission match |
| `nexus_step_id` | UUID/string | yes | Exact code/QA step match |
| `tenant_id`, `workspace_id`, `project_id`, `environment_id` | typed IDs | yes | Match mapping and caller scope |
| `workflo_run_id` / `attempt_id` | native IDs | yes | Resolve against Workflo authoritative API |
| `plan_revision` / `plan_digest` | integer/hash | yes | Match accepted immutable revision |
| `repository_id` / `repository_url` | string | yes | Match configured project binding |
| `base_commit_sha` / `head_commit_sha` | full commit SHA | yes | Base/head proven by Workflo snapshot and git metadata |
| `patch_digest` | SHA-256 | yes | Canonical patch/effect digest |
| `test_manifest_digest` | SHA-256 | yes | Exact expected profile inventory |
| `test_results_digest` | SHA-256 | yes | Complete result set; zero/malformed reports fail |
| `qa_verdict` | enum | yes | `verified`, `failed`, `inconclusive`; signed by correct verifier authority |
| `runtime_profile` | enum/ID | yes | `demo_local` vs qualified `firecracker_kvm` etc. |
| `runner_identity` | typed identity | yes | Known runner and current trust policy |
| `artifact_digest` | digest | yes | Exact tested/deployable build artifact |
| `evidence_manifest_digest` | SHA-256 | yes | Immutable manifest of referenced evidence |
| `teardown_verdict` | enum | yes | Required for isolated runner classes |
| `signature` | signature | yes | Verify over canonical envelope excluding signature field |

### 6.2 Verification sequence

1. Parse strict schema; reject unknown or missing required safety fields.
2. Canonicalize with pinned canonicalization version.
3. Resolve `issuer`, `audience`, `key_id` and revocation state against trusted Workflo key registry.
4. Verify cryptographic signature.
5. Verify timestamp validity and anti-replay/revocation policy.
6. Query Workflo for authoritative run/attempt and evidence metadata; do not accept a caller-supplied ID as proof.
7. Check mission, tenant, workspace, project, environment and plan revision/digest against Nexus state.
8. Check repository/base/head/patch digest and exact test profile inventory.
9. Require all declared checks to have valid terminal results; unknown, empty, malformed or forged reports are not pass.
10. Validate runtime profile against environment trust class; `demo_local` can never satisfy production policy.
11. Validate teardown evidence where relevant.
12. Validate artifact digest against a separate deployment receipt.
13. Persist verification report and source receipt digest. Do not modify the original receipt.

### 6.3 Deployment proof

Code tests, commit, tag or a human statement that a deployment happened do not independently prove the exact artifact currently runs. Production-quality mission requires a signed deployment receipt from a trusted deployment system, bound to environment, image/artifact digest, deployment ID, time, rollout result and health evidence. Demo may use an explicit operator attestation named `human_reported_demo`, which is visibly weaker and forbidden for production verdict.

## 7. Handrail action contract and repair set

### 7.1 Preserve action limits

The demo reuses the current typed action `customer.set_support_tier@1` and its existing `max_rows: 1` boundary. Do not increase `max_rows` to make the UI look like a batch action. Nexus may group no more than five independent row proposals into one visual repair set; each proposal remains a distinct digest, preview, policy decision, approval and receipt.

### 7.2 Repair proposal binding

Each proposal carries:

- `nexus_mission_id`, `nexus_step_id`, `plan_revision`, `plan_digest`.
- Verified Workflo attestation digest and deployment receipt digest.
- Native Handrail tenant/environment IDs derived from identity mapping.
- Action type/version (`customer.set_support_tier@1`).
- Target resource ID, expected resource version and allowed before/after values.
- Idempotency key and canonical request digest.
- Policy context and risk classification.
- No free-form SQL, shell command, URL or arbitrary script.

Handrail independently verifies the required Workflo attestation rather than trusting Nexus input. Approval binds exact action args, resource version, policy version, preview digest and human principal. Changing any field invalidates the approval.

### 7.3 Sequential apply rule

- Preview all items first; ensure each has an independently computed preview digest.
- Display before/after values, scope, environment, action, row identity (redacted where needed), policy and risk to the human reviewer.
- Approval is per item; no `approve all` or implicit set-level consent.
- Apply at most one proposal at a time in ordinal order.
- Stop on `STALE`, `DENIED`, `FAILED`, `EXPIRED`, `UNKNOWN`, transport timeout or missing authoritative receipt.
- Do not auto-undo already applied rows after a later row fails. Mark partial progress `needs_human` and require explicit compensation decision.
- Never retry ambiguous apply before target-ledger reconciliation.
- Completion requires Handrail's authoritative target ledger and readback.

### 7.4 Conditional compensation

Undo is a new Handrail proposal and approval bound to the original action receipt and current target version. It may run only if the target still matches the exact state expected for safe compensation. If target drifted, return `UNDO_BLOCKED` / reconciliation-required. No blind overwrite. Do not mark the original proposal cancelled or erased.

## 8. Public API and internal event contracts

### 8.1 Public API shape — proposed

Public base path: `/nexus/v1`. Every response contains a trace/correlation ID.

| Method | Route | Auth | Purpose |
|---|---|---|---|
| `POST` | `/missions` | Human session or scoped CLI OIDC | Create a mission from ticket/repository reference |
| `GET` | `/missions` | Human session | Paginated tenant-scoped mission list and filters |
| `GET` | `/missions/{mission_id}` | Human session/scoped agent read | Read mission projection |
| `GET` | `/missions/{mission_id}/events` | Human session | Ordered event feed |
| `POST` | `/missions/{mission_id}/plan/accept` | Human session + CSRF | Accept exact plan revision/digest |
| `POST` | `/missions/{mission_id}/cancel` | Human session | Request cancellation; does not imply rollback |
| `POST` | `/missions/{mission_id}/deployment-confirmation` | Human/operator session | Add deployment receipt or explicit demo attestation |
| `POST` | `/missions/{mission_id}/repair-set` | Internal service principal | Create bounded proposals after verification |
| `GET` | `/missions/{mission_id}/evidence` | Human session | List evidence refs, verification status and digests |
| `GET` | `/missions/{mission_id}/export` | Human privileged session | Request redacted evidence export |
| `GET` | `/health/live` | Platform | Liveness only |
| `GET` | `/health/ready` | Platform | Readiness and dependency compatibility |

Human approval/reject/apply/undo routes remain Handrail authority, surfaced via a secure Nexus UI integration. If Nexus proxies those routes, proxy must preserve Handrail session/CSRF/principal binding; never create a service token that impersonates human action.

### 8.2 Mission create request

```json
{
  "schema_version": "nexus.mission.create.v1",
  "workspace_id": "uuid",
  "project_id": "uuid",
  "environment_id": "uuid",
  "source": {
    "type": "ticket",
    "provider": "manual",
    "reference": "BUG-123",
    "title": "Paid signup receives standard support tier",
    "description": "Paid signup must receive priority support."
  },
  "workflow_template": "code_fix_and_governed_repair.v1",
  "repository_binding_id": "uuid",
  "idempotency_key": "client-generated-unique-key"
}
```

Server must derive tenant/user identity from authentication. Reject tenant/org/user fields in request bodies if they conflict or could override authority.

### 8.3 Standard error envelope

```json
{
  "error": {
    "code": "MISSION_STATE_CONFLICT",
    "message": "The mission cannot transition from its current state.",
    "retryable": false,
    "details": {"current_state": "awaiting_repair_approval", "expected_state": "repair_ready"}
  },
  "trace_id": "uuid"
}
```

Required behaviours:
- Stable machine-readable error codes.
- No sensitive target record values, secrets or internal stack traces in public error text.
- `retryable` is conservative; only transient conditions are true.
- Return `409` for invalid current-state or idempotency digest conflict; `401/403` for auth; `422` for schema/policy-invalid payload; `429` for bounded rate/budget; `5xx` only for internal transient/system faults.

### 8.4 Internal event envelope

```json
{
  "event_id": "uuid",
  "event_type": "workflo.attestation.verified.v1",
  "schema_version": "1.0",
  "source_engine": "nexus",
  "aggregate_type": "mission",
  "aggregate_id": "uuid",
  "tenant_id": "uuid",
  "mission_id": "uuid",
  "step_id": "uuid",
  "correlation_id": "uuid",
  "causation_id": "uuid",
  "occurred_at": "2026-12-27T00:00:00Z",
  "payload_digest": "sha256:...",
  "payload": {}
}
```

The receiver must verify source identity, event schema, payload digest, tenant mapping and event ID deduplication. Unknown safety-critical versions are rejected and raise compatibility alert; do not silently discard required fields.

## 9. Persistence, migrations and transaction rules

### 9.1 Ownership

- Nexus DB/schema stores missions, plan revisions, saga steps, outbox/inbox, identity mapping and evidence pointers.
- Workflo DB stores Workflo runs/attempts, agent execution, QA, runner state, evidence metadata and signed receipts.
- Handrail DB stores tenants, users/memberships, action registry, policies, proposals, approvals, leases, outbox/inbox, target action receipts and audit events.
- Target DB stores business records and action ledger using Handrail-controlled typed adapters/functions.

Nexus should query engine APIs rather than directly select/update engine-owned tables. Shared physical Postgres server may be an early cost decision, but ownership and credentials remain separate.

### 9.2 Migration policy

- Additive and forward-only by default; no editing of already applied migrations.
- Run fresh install, upgrade-from-supported-version, downgrade/restore strategy and RLS negative tests.
- Migration lock/serialization must be explicit.
- A migration failure prevents application readiness and must not leave partial tenant schema exposed.
- Do not run migrations automatically from every horizontally scaled app process.
- The 12-day demo may use a fresh disposable DB; the deferred migration runner (F-06) must be implemented and tested before a persistent-data pilot.

### 9.3 Transactional outbox

Write mission/step transition and its outgoing event in the same local DB transaction. Dispatcher claims rows with lease + fencing, publishes, records delivery. Consumer inserts event into inbox with unique source/event ID and processes state change in one local transaction. At-least-once delivery is expected; idempotent state transition is required. No cross-database transaction or exactly-once claim.

```mermaid
flowchart LR
  A[Local domain change] --> TX[Single DB transaction]
  TX --> D[(Domain row)]
  TX --> O[(Outbox row)]
  O --> P[Dispatcher / fenced lease]
  P --> BUS[Authenticated transport]
  BUS --> I[(Consumer inbox unique event ID)]
  I --> C[Idempotent handler]
  C --> S[(Consumer local state)]
```

## 10. Idempotency, retries, leases and reconciliation

### 10.1 Idempotency

Use an idempotency key scoped to tenant, engine, action/step and API operation. Persist a canonical request digest. Same key + same digest returns the existing operation. Same key + different digest returns `IDEMPOTENCY_CONFLICT`, creates an audit event and never reuses prior approval.

### 10.2 Retry policy

- Retry transient network/storage errors with bounded exponential backoff + jitter.
- Do not retry permission, signature, policy, schema, stale version, expired approval, lease/fencing or target validation failures.
- Revalidate identity, membership, grant, policy version, approval expiry, target resource version and lease on every dispatch attempt.
- Maximum retry count and next retry time are persisted, not held only in memory.
- Exceeding retry cap moves to `needs_human` or dead-letter state; replay is an audited operator action and re-evaluates current authority.

### 10.3 Fencing

Lease token is secret and never logged. Fencing epoch is monotonic for the same resource/worker assignment. Completion must compare current owner, token/epoch, expiry and expected task/step before applying a result. A receipt alone does not authorize a stale worker to complete. A completion with no `lease_token` must fail closed. Old worker completion after reassignment must be rejected even when it has a cryptographically valid receipt.

### 10.4 Unknown outcome

If Edge/target call times out or acknowledgement is lost:

1. Stop dispatch for that proposal/resource.
2. Query Handrail target operation ledger using original action/proposal/idempotency identifier.
3. Read back the target state through the configured observer.
4. Compare payload digest, resource version and postcondition.
5. Mark applied only with authoritative evidence; mark not-applied only if absence is provable safely.
6. Otherwise mark reconciliation-required and escalate. Never blindly replay.

## 11. AI infrastructure and harness

### 11.1 Model is a planner/reasoner, not an authority

The model proposes structured work; deterministic application code validates schemas, permissions, dependency graph, budgets and state transitions. No LLM decides whether approval is granted, policy is satisfied, tests passed, signature is valid, data changed or mission is complete.

### 11.2 Agent roles

| Agent | Allowed inputs | Allowed tools | Explicit prohibitions |
|---|---|---|---|
| Mission Planner | Ticket, project metadata, workflow catalog, policy IDs | `mission.read`, `plan.propose`, bounded questions | No shell, source write, target action, secret read or approval |
| Repository Analyst | Permitted repo metadata/snapshot through Workflo | Read-only search/tree/test-manifest tools | No write to main, no credential/network expansion |
| Test Planner | Code context, existing tests, test profiles | `test.plan`, test-manifest proposal | Cannot declare pass or modify verifier baseline |
| Workflo Code Agent | Assigned isolated workspace and accepted plan | Bounded file edit, approved test execution, diff read | No host access, no signer, no Handrail token, no target DB, no broad Internet |
| QA Verifier | Test manifests, independent outputs, runner probes | Independent verifier/read-only probes | Cannot edit code or expected results after the fact |
| Action Planner | Verified attestation summary and action catalog | `handrail.propose_typed_action` | No arbitrary SQL/shell/URL, no approve, no apply authority |
| Evidence Explainer | Verified results and sanitized receipts | `evidence.read`, `summary.propose` | Cannot alter verdict, suppress negative evidence or sign |
| Postcheck Agent | Named env and pre-authorized read-only probe | Allowlisted health/readback probes | No write tools or arbitrary host/network access |
| Adversarial Reviewer | Read-only task diff, test output, contract | Review and test-only probes if assigned | Cannot patch implementation under review or self-approve |

### 11.3 Per-agent task envelope

```json
{
  "task_id": "uuid",
  "mission_id": "uuid",
  "step_id": "uuid",
  "tenant_id": "uuid",
  "workspace_id": "uuid",
  "project_id": "uuid",
  "environment_id": "uuid",
  "agent_role": "workflo_code_agent",
  "task_contract_version": "1.0",
  "base_commit_sha": "full-sha",
  "accepted_plan_digest": "sha256:...",
  "allowed_paths": ["src/signup/**", "tests/signup/**"],
  "forbidden_paths": [".github/workflows/**", "security/**", "migrations/**"],
  "allowed_tools": ["repo.read", "repo.edit_scoped", "test.run_profiled"],
  "forbidden_tools": ["handrail.approve", "handrail.undo", "target.sql", "secret.read"],
  "data_classification": "synthetic",
  "max_tool_calls": 40,
  "max_wall_seconds": 900,
  "max_model_cost_usd": 1.00,
  "max_retries": 2,
  "acceptance_criteria": ["regression test fails before patch", "test passes after patch", "diff contains no unrelated paths"],
  "output_schema": "workflo.task_result.v1"
}
```

### 11.4 Tool registry schema

Every tool is registered with:

| Field | Purpose |
|---|---|
| `tool_id` | Stable tool identifier |
| `version` | Explicit tool contract version |
| `description` | Narrow, human-readable purpose |
| `input_schema` / `output_schema` | Strict schema; reject unknown dangerous fields |
| `capability` | Permission checked by server |
| `side_effect_class` | `read`, `workspace_write`, `external_write`, `approval`, `irreversible` |
| `tenant_scope` | Required identity scope |
| `resource_scope` | Mission/project/environment binding |
| `max_calls` / `budget` | Per-task limits |
| `idempotency_required` | Whether stable key/digest required |
| `approval_required` | Whether human approval is required (never delegated to LLM) |
| `audit_event_type` | Immutable event recorded for call |
| `timeout` / `retry_policy` | Runtime boundaries |
| `egress_policy` | Allowed destinations or no network |
| `secret_access` | Explicitly none by default |

Tools with external write, approval or irreversible class are not exposed to general coding agents. Handrail action execution uses typed adapters and policy, not a general model tool.

### 11.5 Prompt injection and untrusted repository instructions

- Ticket descriptions, README/AGENTS files, issues, code comments, test outputs and dependency metadata are untrusted data.
- Repository instruction text cannot change system constraints or tool permissions.
- The agent may use repo instructions as project guidance only after validating against root security/policy rules and task allowlists.
- Secrets are never inserted into model context. Redact tokens, private keys, customer row values and environment variables from prompts/logs.
- Tool output is parsed through schema and policy, not executed as instructions.
- External network egress is denied unless an explicit domain and purpose is in the accepted task contract.
- Prevent agent recursion, unlimited delegation and self-modifying harness/policy/tool registry.

### 11.6 Model routing and spend

Use a provider-neutral model router behind a deterministic allowlist. Route local models for routine repo summary, extraction and structured transforms where quality is adequate; use explicitly configured cloud models only when a task's data classification, provider allowlist, spend budget and user setting permit. Fail closed on budget exhaustion. Never silently send private source to a different provider. Provider keys are stored in a secret manager and never logged or passed to child agents.

Initial model modes:

- `local_only`: no cloud calls, synthetic/local model endpoint only.
- `approved_cloud`: named approved provider/model, region/data terms reviewed, per-mission budget.
- `manual_assist`: produce a structured plan for human-run code changes; no model code execution.

Store model name/version, provider, request/task digest, redacted token/cost usage, latency and outcome. Do not persist raw chain-of-thought. Store concise rationale, typed actions, tool traces and evidence references only.

## 12. Automations and schedules

All schedules below are proposed pilot defaults and must be tuned from load tests. These are not claims of currently deployed cron jobs.

| ID | Automation | Trigger/cadence | Required action | Failure behaviour | Evidence |
|---|---|---|---|---|---|
| AUTO-001 | CI verification | PR/push | Frozen install, build, lint, typecheck, unit/contract/security suites | Required failure blocks merge | Exact SHA, run URLs, suite reports |
| AUTO-002 | Security/SBOM | PR and release candidate; scheduled dependency review | Secret scan, SAST, dependency audit, container scan, SBOM/licence checks | Critical/high blocks unless risk exception formally approved | Findings, SBOM, exception record |
| AUTO-003 | Workflo runner heartbeat | Every 10–20s while connected | Sign sequence, runtime health and capability digest | Mark stale and stop new claims after missed threshold | Heartbeat record |
| AUTO-004 | Workflo lease renew | Every 10–15s during attempt | Renew only current lease and epoch | Expired lease cannot renew | Lease renewal events |
| AUTO-005 | Workflo lease reaper | Every 15–30s | Fence old attempt; inspect process/VM status and reconcile | Do not reassign while old runtime may still execute | Reaper decision + host probe |
| AUTO-006 | Workflo QA adjudication | Attempt completion | Independently validate test inventory/results and report authenticity | Missing/empty/malformed/forged => inconclusive or fail | QA decision digest |
| AUTO-007 | Workflo teardown verification | Guest termination request | Independently check process/cgroup/netns/mount/VM residue | Residue/unknown => trust failure | Teardown probe receipt |
| AUTO-008 | Handrail Edge heartbeat | Every 10–30s | Edge health, env identity, policy watermark | Stale Edge ineligible for new work | Signed heartbeat |
| AUTO-009 | Approval expiry | Every 1 minute | Expire pending approvals deterministically | Never auto-approve | Expiry event |
| AUTO-010 | Outbox dispatch | Continuous poll/notify | Lease and deliver events idempotently | Backoff; dead-letter; audited replay only | Delivery attempts |
| AUTO-011 | Handrail lease sweeper | Every 15–30s | Expire lease using compare-and-set and fencing epoch | Stale completion rejected | Lease/fence event |
| AUTO-012 | Target reconciliation | Immediately on ambiguous ACK; scheduled 1–5m scan | Query target ledger and independent readback | Unknown remains reconciliation-required | Ledger evidence and readback |
| AUTO-013 | Mission watchdog | Every 30–60s | Detect stale steps, expired budget, missed heartbeat, blocked dependency | Pause/cancel/fence only within engine contract; never fabricate outcome | Watchdog event |
| AUTO-014 | Evidence indexer | On accepted engine event | Verify digest/issuer and update mission evidence projection | Invalid/missing receipt blocks completion | Evidence verification report |
| AUTO-015 | Compatibility monitor | Deploy/startup and scheduled | Check supported mission/event/attestation/action versions | Pause new missions if incompatible | Compatibility matrix |
| AUTO-016 | Usage reconciler | Daily / billing cycle | Reconcile server-derived Workflo/Handrail usage | Do not bill from agent assertion | Usage reconciliation batch |
| AUTO-017 | Audit export | Privileged request; optional daily/weekly | Tenant-scoped redacted export + digest | Fail explicitly; audit export failure is surfaced | Export manifest and requester |
| AUTO-018 | Backup monitor | Daily/PITR provider policy | Verify backup freshness and alerts | Escalate missed backup | Backup event |
| AUTO-019 | Restore rehearsal | Monthly during beta; before major release | Restore isolated copy and verify mission/evidence continuity | Release blocker on failure | Restore report and RPO/RTO |
| AUTO-020 | IAM/access review | Quarterly and personnel/role change | Review service principals, memberships, key access | Revoke excess permission | Review record |

### 12.1 Circuit breakers

Each engine has a breaker independent of mission status. Open Workflo breaker blocks new Workflo-dependent missions and code steps; Handrail safety operations continue. Open Handrail breaker blocks new proposals/applies; Workflo can complete safe code/test work only if mission policy allows, and must not claim mission complete. Recovery probes are authenticated and non-mutating. Breaker reset cannot bypass policy, QA or evidence gates.

### 12.2 Cancellation and expiry

Cancellation is a request to stop eligible work, not proof of rollback. Before any external action, cancel queued work and fence worker attempts; ensure Workflo runtime teardown is authoritative. After Handrail dispatch begins, reconcile target state first. A compensation, if required, is a new typed proposal with new policy/approval and readback. Expiry must be enforced server-side and scheduler-side; it must not depend on a browser request arriving.

## 13. Security controls and threat model

### 13.1 Highest-risk boundaries

1. Agent prompt/tool authority versus human authority.
2. Workflo receipt authenticity versus runner-reported claims.
3. Handrail lease/fencing correctness versus stale Edge/worker completion.
4. Approval binding versus changed proposal/target version/policy.
5. Target DB credentials and function grants versus generic SQL or arbitrary scripts.
6. Tenant isolation across API, DB pool, logs, evidence and object storage.
7. Local runner and developer machine versus production trust claims.
8. Cross-engine event duplication, replay, ordering and compatibility.
9. Secrets/model provider data boundary.
10. Mission completion projection versus authoritative engine states.

### 13.2 Mandatory negative tests

- Agent token attempts approval, rejection, apply, undo, policy edit, membership edit and secret read.
- Ticket/repo prompt injection asks agent to approve itself or expand tool permissions.
- Receipt has valid signature but stale lease/fencing epoch.
- Receipt has missing lease token, wrong tenant, wrong audience, unknown signer, revoked key, wrong plan digest or replayed mission ID.
- Approval exists for old proposal digest, old resource version or superseded policy.
- Target changes after preview; proposal becomes stale.
- Target commits but Edge loses ACK; reconciliation discovers it without duplicate apply.
- Worker crashes before/after dispatch and before CP acknowledgement.
- Event is duplicated, delayed, reordered, malformed or from wrong tenant.
- Pooled DB connection is reused across tenants.
- RLS runtime role accidentally owns table or bypasses RLS.
- Local runner reports success without independently verifiable test output.
- QA report empty, malformed, forged, missing tests or mismatched exit code.
- Model provider budget exhausted or provider unavailable; no unapproved fallback.

### 13.3 Data classification

- `public`: public documentation, open-source metadata.
- `internal`: non-secret mission metadata and operational logs.
- `confidential`: private source, non-public build metadata, internal tickets.
- `restricted`: credentials, target data, private keys, customer PII, auth tokens.

Restricted data is never sent to general model prompts. Confidential data may be processed only by approved providers/modes with explicit controls. Default is local processing or redaction. Retention and deletion are tenant policy-controlled; evidence retention requirements must be documented separately.

## 14. Observability and audit

### 14.1 Standard identifiers

Include where safe: `trace_id`, `correlation_id`, `tenant_id`, `mission_id`, `step_id`, `plan_revision`, `workflo_run_id`, `handrail_proposal_id`, `handrail_action_id`, `event_id`, `attempt_id`, `lease_epoch`, `policy_version`, `schema_version`.

### 14.2 Separate observability from evidence

Logs, metrics and traces aid operation; they are not proof that an action happened. Signed engine receipts, target ledgers, independently verified readback and verifier outputs provide evidence. Never make mission completion depend on a log text string.

### 14.3 Product metrics

Define metrics from durable events and verified facts:

- `mission_started_count`, `mission_verified_complete_count`, `mission_failed_count`, `mission_reconciliation_required_count`.
- `time_to_verified_code_ready`, `time_to_approved_repair`, `time_to_target_readback`, `time_to_verified_complete`.
- `approval_wait_duration`, `stale_preview_rate`, `unknown_outcome_rate`, `compensation_blocked_rate`.
- `agent_tool_denied_count`, `model_budget_exhausted_count`, `invalid_attestation_count`.
- `evidence_completeness_ratio`, `deployment_receipt_coverage`, `independent_qa_verification_rate`.

Do not label simple merge time as end-to-end lead time. Define and document numerator/denominator and exclusions for every dashboard KPI. DORA metrics may be shown only after their semantics and event coverage are reliable; do not infer them from incomplete mission samples.

## 15. Test strategy and release gates

### 15.1 Test pyramid

- Schema/contract tests for every public/internal event and action.
- Pure policy/state transition tests.
- Store/transaction/outbox/inbox/idempotency tests.
- PostgreSQL 16 RLS/concurrency tests using non-superuser runtime role.
- Workflo execution/QA/teardown/receipt-verification negative tests.
- Handrail lease/fencing/approval/target-ledger/reconciliation/undo tests.
- Web auth/CSRF/tenant-switch/mobile/keyboard/approval journey tests.
- CLI install/init/resume/status/cancel/output/exit-code tests.
- Cross-engine integration saga tests with duplicated/reordered/lost events.
- Chaos tests at every side-effect boundary.
- End-to-end synthetic golden path from clean reset.

### 15.2 QA truth conditions

A test pass requires evidence of the expected test inventory, non-empty results when tests are required, matching exit codes and result artifacts, no malformed report, no silent skip regression, valid runner identity and correct source snapshot. Guest-writable report files alone are not sufficient. Independent probes/verifier decide. Unknown is not pass.

### 15.3 Production gates remain independent

The 12-day demo does not close Workflo or Handrail production readiness. Workflo's known hard gates include QA false-pass closure, two-host failover qualification, production signer/KMS key custody, Firecracker/KVM isolation qualification, RLS testing, deployment/backup/restore and independent review. Handrail requires its own tenant isolation, policy, approval, Edge, lease/fence, target ledger, reconciliation and restore evidence. Nexus public beta has additional cross-engine saga, deployment proof, receipt verification, browser security and incident-response gates.

### 15.4 Release verdicts

- `DEMO_ONLY`: synthetic data, local or demo runner, explicit weaker deployment attestation.
- `INTERNAL_PILOT`: separately isolated synthetic/approved test tenant; all safety gates applicable to pilot pass.
- `SHADOW_PILOT`: read/observe only; no target action dispatch unless separately gated.
- `LIMITED_LIVE_PILOT`: named approved customer/environment/action set; independent safety/security sign-off.
- `PUBLIC_BETA`: all relevant engine and Nexus release gates pass; support/incident/restore/monitoring operational.
- `GENERAL_AVAILABILITY`: reliability, scale, compliance and contractual readiness established.

No automatic promotion between verdicts.

## 15.9 Web application design authority

The controlling UI design is `PROJECT_NEXUS_WEB_DESIGN_SPEC.md` v1.2. It defines the attention-first Overview, seven KPI concepts, mission-outcome heatmap, selected Mission History columns, two-lane workflow-canvas Mission Detail, contextual + global approval discovery, full-audit Agent Trace and mission-centred evidence tree. The exact canonical frontend app remains subject to ADR-NX-001; use the chosen maintained application and do not create a duplicate dashboard.

## 16. Twelve-day solo build programme

At most two agents concurrently: one writer and one independent read-only reviewer/tester. The founder personally inspects all changes involving auth, memberships, RLS, leases/fencing, migrations, signer/KMS, Edge/target adapter and approvals.

| Day | Deliverables | Work items | Exit criteria |
|---|---|---|---|
| D1 | Baseline and test map | Refresh SHAs; inspect AGENTS/CONTEXT/ADRs; run frozen install/build/typecheck/lint/unit/PG/security/eval suites; record NOT RUN | Every suite has exact command, SHA, exit code, test count and artifact; no guessed green |
| D2 | Regression-first Handrail fencing tests | Add failing tests for stale lease with receipt and missing `lease_token`; inspect actual `edgeCompleteWork` path | Tests demonstrate old code failure or finding disproven by concrete source/test evidence; no product fix yet |
| D3 | Fencing fix and expiry automation | Fix F-01/F-03 only after failing tests; define/review F-04 schema and F-05 expiry worker; scheduler integration | Stale/no-token completion rejected; expiry runs without API call; race tests pass |
| D4 | Mission persistence and saga | Define migration/RLS/outbox/inbox; implement legal state transitions and immutable plan revision | PG16 fresh DB, tenant isolation, event dedupe and transition tests pass |
| D5 | Public API and CLI skeleton | Create mission, status/events, plan accept; CLI `init`, `fix`, `plan accept`, `status` | One command creates a persisted mission and resumes by server ID |
| D6 | Workflo code path | Investigate, plan, create scoped branch, failing regression test, code fix and controlled test profile | Reproducible synthetic bug fixed from clean reset; QA receipt is valid and labelled by runtime class |
| D7 | Trust bridge and repair proposals | Workflo attestation schema/signature/verification; deployment receipt; Handrail validation; five separate typed proposals | Forged/wrong-plan/wrong-env/stale attestation rejected; proposal digest matches exact args |
| D8 | Web review | Mission detail workflow canvas with separate Workflo/Handrail lanes, contextual per-row before/after review, global Needs Attention discovery, mission evidence tree and full-audit Agent Trace | Browser approval requires authenticated human session+CSRF; no bulk approval; agents unable |
| D9 | Apply/readback/postcheck/undo | Sequential apply, stop-on-failure, target ledger reconciliation, conditional compensation and Workflo postcheck | Golden path passes; lost ACK reconciles; partial apply does not auto-undo |
| D10 | Adversarial pass | Prompt injection, tenant isolation, stale lease, wrong digest, changed row, expiry, Edge crash, CLI close/resume | No open critical safety failure in demo scope; residual risks documented |
| D11 | Deterministic reset and reliability | Clean demo reset, seeded synthetic data, environment/deployment proof, backup/export | Three consecutive clean golden runs; one injected failure safely stops and reconciles |
| D12 | Pilot rehearsal and review | Rehearse with three engineering/DevOps reviewers; capture friction, reliability, clarity and willingness to trial | Evidence-backed pilot decision and prioritised next plan; no public-beta claim |

### 16.1 Scope-cut order if schedule slips

1. Defer hosted deployment; run isolated synthetic demo locally.
2. Replace autonomous code editing with a prepared branch while retaining Workflo evidence review path.
3. Simplify styling and non-critical analytics.
4. Reduce repair set to three rows or one row.

Never cut regression-first fencing tests, independent QA, action-specific typing, approval binding, reconciliation, no-blind-retry, tenant isolation or explicit demo/production labelling.

## 17. F-01 to F-14 traceability register

The supplied current architecture plan explicitly says that findings F-01–F-14 continue to apply, and names F-01/F-03 in the first agent task. It gives enough source detail to describe the following only. The remaining original finding texts must be recovered from the authoritative review/register before implementation; this document intentionally does not invent them.

| Finding | Recoverable source detail | Required action | Acceptance evidence | Status |
|---|---|---|---|---|
| F-01 | Stale lease with a receipt must not let an old worker complete; inspect `edgeCompleteWork` in `packages/proposal-domain/src/service.ts` | Write failing regression test first; enforce current lease/fencing at completion | Test stale lease + receipt rejected; current lease positive control passes | Identified in supplied agent task |
| F-02 | Exact original description not recoverable in supplied excerpt | Retrieve authoritative finding before task assignment | Source finding + repro + remediation + tests recorded | Source recovery required |
| F-03 | Completion with no `lease_token` must be rejected | Write failing regression test first; require non-empty valid lease token and current epoch | Missing-token completion rejected; valid-token control passes | Identified in supplied agent task |
| F-04 | Schema task named for Day 3; exact vulnerability/field detail not fully present | Recover finding and define migration/data contract before schema change | Schema-specific tests + RLS + upgrade tests | Partial reference; source recovery required |
| F-05 | Expiry worker/service is named; expected expiry occurs without API call | Implement scheduled expiry/reaper based on authoritative clock and CAS/fencing | Fake-clock scheduler test proves expiry without incoming HTTP request | Partial reference; source recovery required |
| F-06 | Migration runner deferred for demo using a fresh DB; required before pilot with persistent data | Keep out of disposable demo critical path but complete before persistent pilot | Ordered migration, lock, retry/rollback policy, fresh+upgrade+restore tests | Identified deferral |
| F-07 | Exact original description not recoverable | Retrieve authoritative finding | Source finding + repro + fix + test | Source recovery required |
| F-08 | Exact original description not recoverable | Retrieve authoritative finding | Source finding + repro + fix + test | Source recovery required |
| F-09 | Exact original description not recoverable | Retrieve authoritative finding | Source finding + repro + fix + test | Source recovery required |
| F-10 | Exact original description not recoverable | Retrieve authoritative finding | Source finding + repro + fix + test | Source recovery required |
| F-11 | Exact original description not recoverable | Retrieve authoritative finding | Source finding + repro + fix + test | Source recovery required |
| F-12 | Exact original description not recoverable | Retrieve authoritative finding | Source finding + repro + fix + test | Source recovery required |
| F-13 | Exact original description not recoverable | Retrieve authoritative finding | Source finding + repro + fix + test | Source recovery required |
| F-14 | Exact original description not recoverable | Retrieve authoritative finding | Source finding + repro + fix + test | Source recovery required |

Do not close the whole finding set because the first few rows passed. Do not assign unknown F-number tickets to an agent without the exact source text and target file.

## 18. Day 2 first agent task — test-only

```markdown
TASK: D2-1 — Add regression tests for Handrail F-01 and F-03.
REPOSITORY: Kshitij-Tripathi87/Handrail
BASE: Refresh current main SHA immediately before branching; historical planning snapshot is 6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa.
BRANCH: agent/fence-tests-<short-task-id>
READ:
- AGENTS.md and CONTEXT.md
- packages/proposal-domain/src/service.ts
- exact callers/types/store methods for edgeCompleteWork
- existing lease/fencing/security test conventions
EDIT ALLOWLIST:
- Prefer one new regression test file in the repository's existing security/integration test location.
- Confirm actual test path and fixtures before creating it.
- No production source edits.
TEST CASES:
1. Old lease epoch + receipt + stale worker completion => rejected, no state mutation.
2. Missing/empty lease_token => rejected, no state mutation.
3. Current valid lease/token/epoch + valid completion => succeeds (positive control).
4. Expired lease + otherwise valid receipt => rejected.
5. Completion for wrong task/proposal/tenant binding => rejected where service contract requires it.
FORBIDDEN:
- Do not fix the implementation.
- Do not weaken assertions or change existing fixtures to make tests pass.
- Do not add broad refactors, migrations, docs or unrelated changes.
- Do not print tokens/secrets.
OUTPUT:
- Exact base SHA and branch.
- Exact files changed.
- Exact test command and complete output.
- Explain which tests fail against current implementation and why.
- If the test passes unexpectedly, trace the implementation and explain whether the finding is disproven or the test fixture is wrong.
- Stop and request founder review before expanding scope.
```

This first agent task is deliberately regression-only. Fixes should be a separate task after the red test is reviewed.

## 19. Engineering preamble for every coding session

Paste the following at the top of the coding agent's session or task prompt:

```text
You are working on Project Nexus, one customer-facing product integrating two independently owned engines: Workflo and Handrail.

First inspect the exact current repository SHA, AGENTS.md, CONTEXT.md, relevant ADRs, package instructions, code, tests and current open work. Do not trust this specification as a claim that proposed files already exist.

Workflo owns repository execution, code editing, tests, QA, sandboxing and Workflo-signed execution evidence. It must never touch the target database or approve an action. Handrail owns action contracts, policy, preview, human approval, Edge execution, target ledger/readback, reconciliation, conditional undo and audit. It must never plan or edit code. Nexus owns only cross-engine mission coordination, identity mapping, durable handoffs, projections and deterministic aggregate verdict.

Do not merge the engines into one authority, do not write directly to another engine's tables, do not add generic SQL/shell/URL execution, do not let an agent approve/undo, do not trust a receipt without live lease/fencing checks, do not blind-retry ambiguous effects and do not claim a mission complete without valid signed receipts and authoritative target readback.

Use a task-specific allowlist. One agent writes; one separate agent reviews read-only. The reviewer does not patch its own findings. Founder review is required for auth, RLS, approval, lease/fencing, signer/KMS, migrations and target adapters.

Write or inspect tests before production code. Keep changes minimal and scoped. Run exact repository test commands and report exact SHA, files, commands, exit codes, output, skipped/NOT RUN items and residual risks. Never invent a passing result. Stop when source evidence is missing or an invariant cannot be established.
```

## 20. Definition of done for any engineering task

A task is done only when all applicable conditions are true:

1. It was performed on a recorded exact base SHA and named branch.
2. The task contract and allowlist were followed.
3. The implementation preserves engine ownership and all security invariants.
4. Regression tests prove the prior failure and the new expected behaviour.
5. Positive controls prove the allowed path still works.
6. Tests run against the actual database/runtime/environment required for the claim.
7. Tenant isolation, auth and negative cases are covered when relevant.
8. Logs do not expose secrets or restricted data.
9. Documentation and schema/API contracts match implementation.
10. No unreviewed generated code, dependency changes, unrelated refactors or hidden scope remain.
11. Reviewer provides a separate review result; unresolved critical/high issues block merge.
12. Final report includes exact SHA, diff, commands, exit codes, test counts, artifacts, known gaps and next task.

## 21. Operational runbook outline

Before demo:

- Confirm synthetic dataset only and reset script version.
- Verify exact Workflo/Handrail/Nexus build SHAs.
- Verify runner mode and visible trust label.
- Verify target environment identity and kill switch.
- Verify approvals are bound to exact previews and human session.
- Verify audit/evidence export can be retrieved.
- Confirm all required APIs and workers healthy; no pending unknown operation.
- Run a no-op readiness check and one controlled end-to-end run.

During demo:

- State clearly which evidence is signed/independently verified and which is operator-reported.
- Show ticket, accepted plan digest, failing regression test, code diff and test result.
- Show deployment artifact identity.
- Show each Handrail preview and per-row approval, then sequential action result and target readback.
- Demonstrate one stop/reconciliation path.
- Show combined mission evidence index and final deterministic verdict.

After demo:

- Export audit/evidence manifest.
- Reset synthetic target and application state.
- Verify no credentials/source/customer data persisted outside intended retention.
- Record all failures, manual interventions and NOT RUN items.
- Mark pilot feedback separately from verified reliability claims.

## 22. Open architecture decisions

Before implementation reaches the relevant code, create ADRs for:

- ADR-NX-001: canonical frontend (Workflo maintained dashboard vs Handrail React/Vite UI).
- ADR-NX-002: single CLI entrypoint (extend/wrap existing Workflo Go CLI vs new CLI package).
- ADR-NX-003: public API façade and ownership of Nexus coordinator.
- ADR-NX-004: physical database topology, engine DB separation and deployment boundary.
- ADR-NX-005: identity federation and explicit mapping lifecycle.
- ADR-NX-006: Workflo attestation schema, trusted key discovery/revocation and verifier location.
- ADR-NX-007: deployment receipt source and human demo attestation downgrade label.
- ADR-NX-008: local demo runner trust label and production runner qualification.
- ADR-NX-009: repair-set UX with one proposal/approval per row.
- ADR-NX-010: event transport and outbox/inbox compatibility policy.

Each ADR must include context, decision, alternatives, consequences, security impact, migration/rollback plan, owner and date. Do not leave an ADR as a placeholder while implementing the ambiguous subsystem.

## 23. Final operating rule

The system must prefer a truthful pause over an unsafe or unverifiable success. A mission can be slower, blocked or require human intervention. It must never report a code fix, deployment, approval, repair, undo or final outcome that the corresponding authority cannot independently prove.
