# Project Nexus — Backend Architecture & Control Plane Specification

**Version:** 1.0-draft · 27 December 2026 · **Status:** Proposed target, not implemented.  
**Planning baselines:** Workflo `9782c2bd62de38c40d6e1b94506ea85b807cd2df`; Handrail `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa`.

> **Architecture thesis:** one product and one mission experience, not one monolithic execution authority. Nexus owns cross-engine orchestration, durable mission state, customer-facing APIs and projections. Workflo owns source analysis, code execution, software QA and execution/trust evidence. Handrail owns typed actions, policy, approvals, Edge dispatch, target effects, reconciliation and compensation. Models propose and explain; deterministic systems enforce.

## 0. Founder decisions applied

| Decision | Selected architecture |
|---|---|
| Product boundary | Unified Nexus product with reusable production agent and QA platform |
| Deployment | Managed control plane plus customer-hosted Workflo runner and Handrail Edge |
| Isolation | Tiered; Firecracker/KVM for untrusted repository execution; no silent downgrade |
| Orchestration | Durable saga/state machine plus bounded specialist agent graphs |
| Autonomy | Policy-tiered; A0–A3 default for pilot; A4 disabled by default; A5 human-authorised |
| QA | Code QA, agent evaluations, adversarial tests, independent proof, post-deploy and quality intelligence |
| Memory | Project, episodic, procedural, knowledge graph, policy knowledge and evaluation memory |
| Models | Hybrid local/cloud router, consent, privacy, quality-tier and spend guards |
| Tools | Git/issues, CI/artifacts, sandbox, MCP/APIs, browser, typed actions and cloud observability |
| Launch | Lean India-first pilot; customer-runner capacity; do not weaken controls for cost |

### 0.1 Unified means

- One customer sign-in, workspace/project/environment discovery, web application, API domain and `nexus` CLI.
- One mission ID correlated to native Workflo run/attempt/task IDs and Handrail proposal/action/receipt IDs.
- One workflow canvas, mission history, evidence index, usage projection and support experience.
- One public contract, with engine-specific native contracts behind private adapters.

### 0.2 Unified does not mean

- One process, one schema, one signer, one credential set or shared target DB connection.
- Nexus writing Workflo or Handrail tables directly.
- Workflo approving or executing Handrail changes.
- Handrail planning or editing source code.
- AI agent output determining policy, QA, trust or final mission verdict.
- Exactly-once execution across independent transaction domains.

## 1. Golden mission workflow

1. Engineer starts a mission from ticket, CLI or API.
2. Nexus resolves authenticated user, org, workspace, project, repository and environment bindings.
3. Mission Planner proposes typed plan; deterministic validator checks schema, graph, resource scope, dependencies, policy and budgets.
4. Human accepts exact plan version/digest.
5. Workflo snapshots immutable source, creates scoped branch/worktree, adds/updates regression tests, patches code and executes approved test profiles in qualified runtime.
6. Independent QA adjudicator validates host-observed execution, test inventory and report. Guest-generated report alone is not proof.
7. Workflo issues signed attestation bound to tenant/project/environment, mission/plan, exact source, test profile, runtime, artifact and evidence manifest.
8. Deployment receipt proves the exact tested artifact is live in the target environment. A manual synthetic demo confirmation is labelled `human_reported_demo`.
9. Action Planner selects only registered Handrail actions and creates bounded proposals.
10. Handrail evaluates deterministic policy and computes exact preview. An eligible human approves each consequential proposal individually.
11. Handrail Edge applies typed actions and records target ledger/readback.
12. Workflo runs declared read-only postconditions.
13. Nexus verifies evidence references and computes deterministic aggregate verdict.
14. UI renders mission canvas, Agent Trace, evidence tree and final status; CLI resumes by mission ID.

**Order:** fix and deploy code before repairing data when the bug can recreate bad data. First demo repair set: five separate row proposals, `max_rows:1`, per-row preview and approval, sequential apply, stop on first stale/failed/unknown. It is non-atomic. Never auto-undo the set.

## 2. Context and service boundaries

```mermaid
flowchart TB
 H[Engineer / reviewer] --> UI[Nexus Web]
 H --> CLI[nexus CLI]
 UI --> API[Nexus API / BFF]
 CLI --> API
 subgraph NX[Nexus Control Plane]
  IAM[Identity bridge]
  SAGA[Mission saga + plan compiler]
  OUT[Outbox / inbox]
  READ[Read models / evidence index]
 end
 API --> IAM --> SAGA
 SAGA --> OUT
 SAGA --> WF[Workflo adapter]
 SAGA --> HR[Handrail adapter]
 WF --> WCP[Workflo Control Plane]
 WCP --> RUN[Customer Workflo Runner]
 RUN --> VM[Qualified isolated runtime]
 HR --> HCP[Handrail Control Plane]
 HCP --> EDGE[Customer Handrail Edge]
 EDGE --> TARGET[Typed target API/function]
 TARGET --> LEDGER[Target ledger + readback]
 WCP --> WFEV[Workflo attestation]
 HCP --> HREV[Handrail receipts]
 WFEV --> OUT
 HREV --> OUT
 OUT --> READ
 READ --> UI
```

### 2.1 Authority matrix

| Responsibility | Nexus | Workflo | Handrail | Human |
|---|---|---|---|---|
| Mission lifecycle | Owns saga | Consumes | Consumes | Initiates |
| Source acquisition / code edit | Coordinates | Owns | Forbidden | Accepts plan/reviews code |
| Code execution / QA | Projects | Owns | Forbidden | Sets scope |
| Workflo receipt signature | No | Owns | Verifies | Governs trust anchors |
| Typed target proposal | Coordinates | No target writes | Owns | May request |
| Policy evaluation | No | No | Owns | Policy governance |
| Approval/reject | No | No | Enforces | Performs if authorised |
| Apply/undo/reconcile | No | No | Owns | Requests/approves as policy dictates |
| Mission verdict | Deterministic aggregate | Supplies native state | Supplies native state | Handles exceptions, does not rewrite facts |
| Tool permissions | Never from memory/model | Enforces Workflo grants | Enforces Handrail scopes | Sets approved policies |

### 2.2 Trust zones

| Zone | Trust boundary |
|---|---|
| Public web/API/CLI | Authenticated requests only; body tenant IDs are untrusted |
| Nexus control | Cross-engine lifecycle, correlation and projections; not execution authority |
| Workflo control | Source, run/attempt, QA/trust and Workflo receipt authority |
| Workflo host | Host-level runtime control and teardown measurement after qualification |
| Workflo guest | Untrusted code, tests, agent process and reports |
| Handrail control | Action registry, deterministic policy, approval and proposal lifecycle |
| Handrail Edge | Assigned typed actions within current lease/epoch |
| Target system | Authoritative mutation commit and readback |
| Model provider | Untrusted candidate output only |

## 3. Deployment and service placement

### 3.1 Lean-pilot placement

Recommended: add Nexus coordinator/API routes and services to the maintained Workflo control-plane deployment after ADR approval, using its own `nexus` schema or separate DB and a dedicated runtime role. Run saga/projection workers as a separate process/role. This avoids another always-on control-plane fleet without merging Workflo execution authority. Handrail remains a separate TypeScript/Fastify API, database, policy runtime, Edge and evidence authority. Workflo strict runner and Handrail Edge are customer-side processes.

| Logical service | Pilot placement | Runtime/data owner |
|---|---|---|
| Nexus API/BFF | Additive Workflo CP module (ADR first) | Python/FastAPI; Nexus rows only |
| Nexus saga worker | Separate process, potentially same image | Python; Nexus outbox/mission |
| Workflo engine | Existing Workflo deployment | Python; Workflo DB and signer |
| Workflo runner | Customer host | Python host runtime; host-local scratch |
| Agent graphs/model gateway | Extend Workflo worker-engine | Python; Workflo task evidence |
| Handrail CP | Existing Handrail deployment | Node/TypeScript; Handrail DB/policy |
| Handrail Edge | Customer network, outbound-only | Node/TypeScript; typed target adapter |
| Memory retrieval | Initially bounded module; storage ADR required | Tenant-scoped provenance store |
| Frontend | One existing maintained app after ADR-NX-001 | Do not create third dashboard |

Do not combine the two engines into one deployable. Shared physical Postgres, if ever chosen for cost, still requires isolated DBs/roles and no cross-engine writes. No direct cross-engine SQL.

### 3.2 Existing source paths to extend

**Workflo:**
- `apps/control-plane/app/api/v2_missions.py`
- `apps/control-plane/app/services/agent_mission_service.py`
- `apps/control-plane/app/api/agent_graphs.py`
- `apps/worker-engine/src/workflo_worker/mission/`
- `apps/worker-engine/src/workflo_worker/model/`
- `packages/workflo-schema/`, `packages/contracts/`, `packages/events/`
- `worker/` for strict host work; honor product boundary and ADR-0022.

Current Workflo mission/graph surface has useful primitives but the narrow admission-consistency mission is not a general customer code agent or customer application QA. Extend versioned profiles; do not claim broader capability already exists. Do not create a second Firecracker host under `apps/sandbox-executor`.

**Handrail:**
- `apps/control-plane-api/`
- `packages/proposal-domain/`, `packages/policy/`, `packages/action-contracts/`
- `apps/workers/`, `apps/edge-gateway/`, `packages/edge-gateway/`
- `packages/evidence/`, `packages/verify/`, `packages/connectors/`
- `db/migrations/`, `db/target/`, `docs/openapi/control-plane.v1.yaml`.

Current Handrail OpenAPI describes shadow pilot. Live action paths remain gated; new Nexus work cannot imply production writes are enabled.

### 3.3 Extraction triggers

Extract Nexus into its own deployable only when measured independent scaling, SLO, release cadence, security requirement, resource contention or operating ownership justifies it. Do not introduce a microservice per module for a low-concurrency solo pilot.

## 4. Backend bounded contexts

| Module | Owns | Must not own |
|---|---|---|
| IdentityBridge | Nexus-to-native org/workspace/project/environment mappings | Workflo/Handrail membership source of truth |
| MissionAdmission | Validate input and create durable mission | Source execution / target mutation |
| PlanRegistry | Versioned plan and digest | Permission authority |
| WorkflowCompiler | Validate DAG and compile registered steps | Model-generated arbitrary executable graph |
| SagaCoordinator | Cross-engine state, retry and reconciliation | Native engine internals |
| WorkfloAdapter | Native Workflo API and attestation reads | Direct Workflo DB access |
| HandrailAdapter | Native Handrail proposal/status/receipt APIs | Duplicate policy or approval logic |
| EvidenceIndex | Index digests and references | Re-signing engine receipts |
| MissionAdjudicator | Deterministic aggregate verdict | LLM judgement |
| AttentionProjection | Needs-human and stale state for UI | Approval authority |
| UsageLedger | Deduplicated metering from source event IDs | Security permission |
| AuditExport | Scoped, redacted evidence bundle | Cross-tenant query |

## 5. Mission state and saga

Keep separate dimensions; do not flatten them into one status.

| Dimension | States |
|---|---|
| Mission | `investigating`, `planned`, `accepted`, `running`, `waiting_human`, `verifying`, `done`, `needs_human`, `failed`, `abandoned` |
| Workflo execution | `not_started`, `queued`, `running`, `completed`, `failed`, `cancelled`, `unknown` |
| QA | `not_evaluated`, `pass`, `fail`, `inconclusive`, `invalid` |
| Trust | `unverified`, `verified`, `degraded`, `failed`, `revoked` |
| Deployment | `not_required`, `pending`, `human_reported_demo`, `receipt_verified`, `mismatch`, `unknown` |
| Target outcome | `not_applied`, `applied`, `stale`, `failed`, `unknown`, `reconciliation_required`, `undone`, `undo_blocked` |
| Postcheck | `not_started`, `pass`, `fail`, `inconclusive`, `pending` |
| Aggregate verdict | `in_progress`, `awaiting_approval`, `verified_complete`, `completed_with_limitations`, `failed`, `reconciliation_required`, `applied_unverified` |

```mermaid
stateDiagram-v2
 [*] --> investigating
 investigating --> planned: plan validated
 planned --> accepted: human accepts exact digest
 accepted --> workflo_running
 workflo_running --> workflo_qa: execution completed
 workflo_running --> needs_human: runner / lease unknown
 workflo_qa --> deployment_pending: QA pass + trust verified
 workflo_qa --> needs_human: fail / inconclusive
 deployment_pending --> handrail_preview: exact artifact proof
 deployment_pending --> needs_human: mismatch / manual demo proof
 handrail_preview --> awaiting_approval
 awaiting_approval --> applying: exact approval
 applying --> target_verify: receipt/readback
 applying --> reconciliation_required: ACK unknown
 target_verify --> postcheck
 postcheck --> verified_complete: predicates pass
 postcheck --> applied_unverified: target changed, QA failed
 reconciliation_required --> target_verify: authoritative reconciliation
 verified_complete --> compensation_pending: separately requested
```

### 5.1 Transition invariants

- Compare-and-set on state version; reject illegal transitions.
- Idempotency key scoped to mission/step/version and canonical request digest.
- Persist outbox before external side effect; inbox dedupes engine events.
- Never blindly retry ambiguous target apply.
- A plan revision never mutates an accepted version. Old pending approvals expire/revoke.
- Cancel is a request, not proof of cleanup or rollback.
- `verified_complete` requires mandatory receipts, target readback, postchecks and verifier success.

### 5.2 Failure handling

| Failure | Mission outcome | Required handling |
|---|---|---|
| Model unavailable | Paused/needs-human | Approved local route only; otherwise wait |
| Workflo runner lost | needs-human | Fence, teardown and reconcile before retry |
| Missing/malformed/zero report | QA inconclusive/invalid | No pass; preserve report and host evidence |
| Invalid Workflo signature | Failed/blocked | No Handrail proposal |
| Deployed artifact mismatch | needs-human | Block repair until exact artifact verified |
| Edge unavailable before apply | Waiting | No write; bounded retry |
| Target ACK ambiguous | reconciliation_required | Query target ledger/readback; no blind replay |
| One row stale | needs-human | Stop repair set; no automatic compensation |
| Workflo offline after target apply | applied_unverified | Keep Handrail receipt; resume read-only postcheck |
| Nexus DB/outbox unavailable | No new cross-engine side effect | Restore durable records, reconcile native systems |

## 6. Identity, tenant and environment mapping

Never assume native IDs match. Maintain explicit mappings:

`nexus_org_id -> workflo_org_id -> handrail_tenant_id`  
`nexus_workspace_id -> workflo_workspace_id`  
`nexus_project_id -> workflo_project_id -> Handrail project/environment`  
`nexus_environment_id -> workflo profile/environment -> handrail_environment_id`

Mapping fields: UUID mapping ID, Nexus org/workspace/project/environment IDs, engine enum, native org/tenant/project/environment IDs, connection ID (reference only), status, verified time, binding digest, created/updated timestamps. Mappings are server-verified, tenant-scoped and immutable after verification except through audited remap workflow.

Auth is server-derived. Nexus grant does not replace engine-native membership. Service identities use separate audience, scope, workload identity and short TTL. Revocation is propagated with per-engine acknowledgements, not assumed atomic.

## 7. Database and consistency

Nexus owns a `nexus` schema or distinct DB with migration/runtime roles. Candidate tables:

`organizations`, `workspaces`, `projects`, `environments`, `engine_bindings`, `missions`, `mission_steps`, `plan_versions`, `outbox`, `inbox`, `mission_events`, `engine_refs`, `evidence_refs`, `attentions`, `agent_runs`, `agent_trace_refs`, `usage_ledger`, `audit_exports`, `idempotency`, `memory_refs`.

FORCE RLS on tenant rows; runtime role non-superuser/non-owner/no BYPASSRLS; transaction-local tenant context reset on connection return; composite foreign keys; pooled multi-tenant tests; security-definer functions fixed `search_path`; migration fresh/upgrade/restore tests.

Cross-engine event delivery is at-least-once. Nexus does not claim distributed exactly-once. The target ledger and engine-native idempotency provide safe replay; reconciliation resolves unknowns.

## 8. Public API and frontend read model

REST/JSON commands and queries under `/nexus/v1`; SSE or WebSocket for updates with durable cursor. `202` means accepted, not completed. Cursor pagination; bounded payloads; evidence blobs fetched by scoped reference.

Public routes:
- `POST/GET /missions`, `GET /missions/{id}`
- `GET /missions/{id}/workflow`, `/events`
- `POST /missions/{id}/plan/accept`, `/cancel`, `/replan`
- `GET /overview`, `/attention`, `/activity/heatmap`
- `GET /evidence/tree`, `/agent-traces`, `/usage`
- `POST /audit-exports`, `GET /audit-exports/{id}`

No Nexus-owned `/approve`, `/apply` or `/undo` authority. Exact Handrail proposal operations remain native Handrail endpoints.

### 8.1 Approved frontend v1.2 data contracts

| UI | Data definition |
|---|---|
| Active missions | Count non-terminal missions in selected workspace/window |
| Needs attention | Pending human action, stale evidence, unknown state or reconciliation |
| Verified outcomes | Numerator = `verified_complete`; denominator and time window visible |
| Reconciliation required | Active Handrail actions with unresolved authoritative outcome |
| Failed missions | Aggregate mission failed, not merely a failed test stage |
| Usage | Usage ledger by unit and period |
| Approval wait | Median from pending to decision; pending/censored sample treatment shown |
| Engine health | Separate strip: Workflo API/runners, Handrail CP/Edge, Nexus queue/outbox |

Mission History default columns remain Mission, Repository, Environment, Engine Status, Final Status, Created, Agent. Heatmap intensity = daily mission count; outcomes are separate markers/counts. Workflow canvas is a display-only server projection with Nexus band and distinct Workflo/Handrail lanes. Agent trace is full redacted operational audit, never chain-of-thought. Evidence tree groups Nexus/Workflo/Handrail provenance.

## 9. Security and reliability

- OIDC PKCE, short-lived human sessions, CSRF, step-up/MFA for sensitive operations.
- Separate audiences for human, CLI, Nexus service, Workflo runner, Handrail agent and Edge.
- mTLS/workload identity between services; no service secret in task/model context.
- Typed actions; no arbitrary SQL/shell target operation.
- Approval binds exact action/version/args/preview/resource version/policy/environment/expiry.
- Agent tokens cannot approve, reject or undo.
- Evidence redacted before UI/model/export; all downloads digest-verified.
- Circuit breakers pause new mission admission if engine unavailable; cleanup/reconciliation remain available.
- Unknown side effect remains unknown until target reconciliation; no optimistic success.

### Initial pilot SLOs (proposed, unmeasured)

| Signal | Target | Notes |
|---|---|---|
| Nexus API | 99.5% monthly | Excludes customer runner/provider |
| Admission latency | p95 <1.5 sec | Does not include execution |
| Event-to-projection freshness | p95 <10 sec | Display freshness timestamp |
| Acknowledged event loss | Zero | Outbox/inbox crash test |
| Cross-tenant access | Zero | Hard release gate |
| Evidence download | 100% digest verified | Fail closed |
| RPO/RTO | Define before pilot | Measured restore drill required |

## 10. Infrastructure and launch posture

Managed API, worker, private Postgres, encrypted object store, secrets/KMS, telemetry and CI/CD. Workflo strict KVM runner and Handrail Edge run near customer repo/target with outbound-only control channels. India region chosen only after exact service availability, model-provider residency and cost validation. Do not claim AWS <$50 is a complete production budget; it may be a constrained control-plane experiment excluding customer compute, model tokens, storage, support and independent security qualification.

## 11. Non-goals for pilot

- Multi-region active-active control plane.
- Arbitrary agent marketplace or unrestricted agent-to-agent messaging.
- Arbitrary SQL/shell tools for target systems.
- Automatic production rollback/deployment.
- Fully air-gapped/self-hosted platform.
- Unreviewed online model/prompt/policy self-modification.
- Mobile approve/undo (approved frontend is desktop-only pilot).

## 12. Release gates

1. Identity mapping verified.
2. Mission state/outbox/inbox crash-resumable.
3. Engine adapters use native API, contract and audience.
4. Workflo attestation signed and semantically verified by Handrail.
5. Deployment receipt matches tested artifact.
6. QA false-pass fixtures all fail closed.
7. Strict KVM and independent teardown qualification passes.
8. Handrail approvals, apply/readback/reconciliation and compensation qualified.
9. Agent capability, prompt injection, tool, budget and memory isolation tests pass.
10. Evidence tree/export digest-verifiable and tenant-scoped.
11. Backup/restore, monitoring, incidents and privacy review pass.
12. Exact candidate SHA receives GO/NO-GO review.

## 13. Source links

- [Workflo baseline](https://github.com/Kshitij-Tripathi87/workflo/tree/9782c2bd62de38c40d6e1b94506ea85b807cd2df)
- [Workflo release readiness](https://github.com/Kshitij-Tripathi87/workflo/blob/9782c2bd62de38c40d6e1b94506ea85b807cd2df/docs/release/WORKFLO-PRODUCTION-READINESS-AND-BETA-EXIT-PLAN.md)
- [Workflo product boundaries](https://github.com/Kshitij-Tripathi87/workflo/blob/9782c2bd62de38c40d6e1b94506ea85b807cd2df/PRODUCT_BOUNDARIES.md)
- [Handrail baseline](https://github.com/Kshitij-Tripathi87/Handrail/tree/6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa)
- [Handrail OpenAPI](https://github.com/Kshitij-Tripathi87/Handrail/blob/6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa/docs/openapi/control-plane.v1.yaml)
- [Handrail proposal service](https://github.com/Kshitij-Tripathi87/Handrail/blob/6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa/packages/proposal-domain/src/service.ts)
- [Firecracker documentation](https://github.com/firecracker-microvm/firecracker/tree/main/docs)
- [OpenTelemetry](https://opentelemetry.io/docs/)
