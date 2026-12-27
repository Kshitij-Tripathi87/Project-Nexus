# 01 · Nexus Backend Architecture & Control Plane
**Version:** 1.0 · **Status:** normative design, implementation pending · **Owner:** Nexus integration repository

## Purpose and boundaries
Nexus provides **one product, one mission, one API, one CLI and one audit narrative** for a software defect that also caused business-data damage. It does not subsume independent Workflo execution/QA or Handrail policy and target-write authority. The API is the customer-facing gateway; adapter services are integration boundaries, not alternate implementations of engines.

### Context diagram
```mermaid
flowchart LR
 User[Engineer / Reviewer / Auditor] --> UI[Nexus Web / nexus CLI]
 UI --> API[Nexus API: identity + authorization + projections]
 API --> Saga[Durable mission saga]
 Saga --> WA[Workflo adapter]
 Saga --> HA[Handrail adapter]
 WA --> W[Workflo Python API / runner / verifier]
 HA --> H[Handrail TypeScript control plane]
 H --> Edge[Customer outbound Edge]
 Edge --> PG[(Synthetic target PostgreSQL)]
 W --> Runner[Customer-controlled execution runner]
 Saga --> EV[(Nexus mission event store)]
 EV --> API
```

### Ownership table
| Responsibility | Authority | Nexus may do | Nexus must not do |
|---|---|---|---|
| Mission ID, tenant mappings, state and process coordination | Nexus | Create durable mission, wait, correlate, reconcile | Invent downstream QA or action outcomes |
| Code investigation, patch, test runtime, signed execution receipt | Workflo | Submit immutable source reference and inspect verified result | Rewrite Workflo Python runtime as TS |
| Deterministic QA evaluation | Workflo trusted verifier / independent QA | Ingest verifiable claims with exact digest | Label agent narrative as verified |
| Typed action registry, preview, approval, policy, live/undo dispatch | Handrail | Request proposal and render actions | Preapprove or bypass Handrail policy |
| Execution on business target | Handrail Edge | Observe readback receipts | Connect Nexus API directly to target DB |
| Source deployment | Customer CI/CD / deployment authority | Link deployment proof, reject mismatch | Merge, deploy or attest automatically as trusted |
| Kill switch and reconciliation | Handrail independent services | Surface current state | Depend on Workflo or model availability |

## Components (proposed)
- **API gateway**: route contracts under `/v1`, OIDC session validation, tenancy checks, RBAC, rate limits, correlation IDs, error translation and server-generated idempotency.
- **Mission domain**: transitions, append-only ledger, mutable read projections, safety conditions, outbox and inbox.
- **Workflow coordinator**: durable saga with leases, fencing tokens, step deadlines, retry-classification, deduplication and compensating human workflows.
- **Workflo adapter**: exact source SHA and policy digest, run initiation, receipt retrieval and offline verifier, status normalization; no fork of Python runtime.
- **Handrail adapter**: typed action proposals, preview display, approval evidence, Edge execution outcomes, conditional undo; respects shadow write lock.
- **Deployment verifier**: independent signed provenance intake, image digest, rollout identity, environment, health checks, freshness and revocation.
- **Evidence service**: manifest builder linking source, tests, artifact, rollout, preview, approvals, record outcomes and signatures.
- **Read model projector**: mission overview, pending review queue, per-action history, timeline, evidence tree, deployment panel and incident export.
- **Policy coordination**: extra Nexus gates are restrictive only; never overrule Workflo verification or Handrail deny.

## Mission state machine
```mermaid
stateDiagram-v2
 [*] --> CREATED
 CREATED --> INVESTIGATING
 INVESTIGATING --> FIX_PROPOSED
 FIX_PROPOSED --> VERIFYING_CODE
 VERIFYING_CODE --> CODE_VERIFIED: verified QA and receipt
 VERIFYING_CODE --> NEEDS_HUMAN: fail / inconclusive
 CODE_VERIFIED --> DEPLOYMENT_PENDING
 DEPLOYMENT_PENDING --> DEPLOYMENT_VERIFIED: artifact and runtime binding
 DEPLOYMENT_PENDING --> NEEDS_HUMAN: stale or unattested
 DEPLOYMENT_VERIFIED --> REPAIR_PREVIEWING
 REPAIR_PREVIEWING --> PENDING_REVIEW
 PENDING_REVIEW --> APPLY_READY: per-action approvals valid
 PENDING_REVIEW --> NEEDS_HUMAN: deny/expire/mismatch
 APPLY_READY --> APPLYING
 APPLYING --> RECONCILING
 RECONCILING --> RESOLVED: all postconditions independently observed
 RECONCILING --> NEEDS_HUMAN: stale/partial/unknown
 NEEDS_HUMAN --> REPAIR_PREVIEWING: explicit restart with fresh binding
 NEEDS_HUMAN --> RECONCILING: read-only inspect
 RESOLVED --> [*]
```
A mission's aggregate state is **not** the same as a Handrail proposal state or Workflo run lifecycle. Maintain explicit mapping tables and retain raw state/attempt history.

## Database architecture
One PostgreSQL **cluster** may host separate databases `nexus_cp`, `workflo_cp` and `handrail_cp`; each has its own migration user, runtime credential, backup/restore boundary, RLS and key management. Nexus may not join across engine DBs. It communicates over authenticated APIs and durable events.

Nexus schema candidates:
- `organizations(id, issuer, status, created_at)`
- `identity_links(nexus_org, workflo_org, handrail_tenant, valid_from, revoked_at, verified_by)`
- `projects(id, organization_id, source_repository, policy_version)`
- `environments(id, organization_id, classification, external_binding)`
- `missions(id, org_id, project_id, ticket_external_ref, generation, state, version, created_by, created_at)`
- `mission_steps(id, mission_id, step_type, intent_digest, external_ref, attempt, status, deadline_at)`
- `mission_events(id, org_id, mission_id, sequence, type, payload_json, payload_hash, previous_hash, emitted_at)`
- `outbox(id, aggregate_id, sequence, type, payload, ready_at, delivered_at, attempts)`
- `inbox(issuer, message_id, digest, processed_at, result)`
- `evidence_refs(id, mission_id, media_type, uri, sha256, signer, retention_class)`
- `deployment_bindings(id, mission_id, source_sha, image_digest, deployment_id, environment_id, evidence_digest, freshness_until)`
- `repair_sets(id, mission_id, plan_digest, state, stop_reason)`
- `repair_action_links(id, set_id, sequence, external_proposal_id, expected_row_version, preview_digest, action_digest, status)`
- `projections(mission_id, version, json, projected_at)`, `api_idempotency(tenant, key, request_digest, response_digest)`.

Constraints: `UNIQUE(mission_id,sequence)`; `UNIQUE(issuer,message_id)`; `UNIQUE(tenant,key)` with digest conflict; all tenant scoping in policy tests; no cascaded deletion of incident evidence before retention policy; create migration rollback rehearsals.

## Durable orchestration semantics
1. Persist intent plus outbox in one transaction; dispatch after commit.
2. Receiver authenticates issuer and confirms tenant mapping; inbox deduplicates verified message and envelope digest.
3. Advance saga only after an authoritative downstream acknowledgment, not just HTTP 202.
4. Timeouts and unknown effects become `RECONCILING`, never assumed failed or succeeded.
5. Per-mission lease has epoch/fencing; a stale worker cannot resume/commit after lease transfer.
6. Retries use stable idempotency key and bounded exponential delay with jitter; only classified safe-to-retry calls.
7. Out-of-order upstream events are stored and normalized using sequence, revision and verification; ambiguous order is quarantined.
8. Approval expiration, revocation, actor role change and policy version changes invalidate apply eligibility.
9. Partial repair outcome stops remaining dispatch, does not roll back applied records automatically; conditional undo needs a separately reviewed proposal.
10. Cancellation must be acknowledged by each downstream execution authority; request accepted is not confirmed shutdown.

## Identity and authorization
OIDC PKCE for humans; service workload identity via mutually authenticated credentials or short-lived audience-bound signed assertions. Auth is enforced at Nexus and re-enforced by each engine. Organization mapping is an explicitly administered relationship, not same-name or same-ID guessing. Allowed personas: engineer (investigate/submit), reviewer (preview/approve but not submit own change), auditor (read/export), platform admin (bindings/policy, cannot silently override safety). A model service has no human reviewer capability.

Every write route requires an organization, project/environment boundary, role check, request digest, idempotency and audit. Separation of duties binds engineer principal and reviewer principal, not browser role labels. Grant revocation and identity removal propagate to queued actions before dispatch.

## Deployment proof protocol
Accept Workflo signed attestation only after verification of signature, key status, audience, tenant, project, source SHA, run result, test outcome, evidence hashes, plan and expiration. Cross-check independently verified build artifact digest with deployment system provenance. Match `deployment_id + environment + image_digest + source_sha + health`; deny repair on missing, contradictory, revoked or stale proof. Human attestation, if permitted during synthetic demo, must be clearly marked `HUMAN_ATTESTED / NOT_CRYPTOGRAPHICALLY_VERIFIED` and must never satisfy strict production gates.

## Repair-set semantics
Five **independent** `customer.set_support_tier@1` proposals; `max_rows: 1` is retained. Each proposal binds exact ID, expected version, new value, preview digest, tenant, environment, policy and deployment proof. Reviewer inspects and individually approves or rejects. Dispatch sequentially. C stale => A/B `APPLIED`, C `STALE`, D/E `NOT_APPLIED`, aggregate `NEEDS_HUMAN`. Do not synthesize an atomic transaction.

## API and projections
Nexus owns `/v1/missions`, `/v1/approvals/inbox`, `/v1/mission-events`, `/v1/evidence`, `/v1/deployments/verify`, `/v1/repair-sets`; concrete request/response models live in [05](05_API_EVENT_AND_DATA_CONTRACTS.md). Web and CLI both consume the same authorization rules and projections. Projection staleness, source health and partial outages are always shown. If Handrail is unreachable, review actions are disabled but **Handrail's independent safety control must remain accessible in its own service**.

## Failure mode test matrix
| Failure | Safety behavior | Acceptance |
|---|---|---|
| Workflo unavailable | No fabricated QA; existing Handrail safety remains | isolate Workflo, exercise Handrail stop + reconcile |
| Handrail unavailable | No new apply; mission blocked | 503 with retry-safe tracking, no target write |
| Nexus restarts after apply | Re-read authoritative action | exactly one effect, correct projection |
| Duplicate/replayed outbox | Inbox idempotent | no duplicated approval/apply |
| Revoked signer | Reject attestation | no repair authorization |
| Mismatched deployment digest | Block approval/apply | explicit mismatch evidence |
| Tenant substitution | Block before downstream call | zero cross-tenant reads |
| Third record stale | Stop 2/1/2 | no automatic undo, D/E untouched |
| Readback missing | Needs human | never infer success from ACK |
| Signer or evidence store down | Degrade to untrusted/incomplete | no verified outcome |
| Lost worker lease | Fencing prevents old worker apply | single authoritative dispatcher |

## Design gates
- D1 schema, identity mapping and contracts approved before coding.
- D2 mission saga restart/fencing tests and reconciliation.
- D3 signed Workflo attestation + independently checked deployment.
- D4 Handrail adapter and synthetic five-record completion/stale flow.
- D5 adversarial tenant/identity/replay tests; no customer writes before Handrail G7.
