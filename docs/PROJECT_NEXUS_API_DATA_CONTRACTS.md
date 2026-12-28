# Project Nexus — API, Event & Data Contracts

**Version:** 1.0-draft · **Date:** 27 December 2026 · **Status:** Proposed contracts; align with live engine OpenAPI before implementation.

## 0. Contract rules

1. Server derives tenant and principal from identity; body tenant IDs are ignored/rejected.
2. Strict request schemas reject unknown fields.
3. Every mutating command uses idempotency key + canonical payload digest.
4. `202 Accepted` means persisted/queued, not executed or successful.
5. Native Workflo/Handrail IDs remain native; Nexus stores correlated references.
6. All cross-engine actions use authenticated APIs; no direct DB access.
7. Cursor pagination and sequence numbers enable resumable event consumption.
8. Evidence is a scoped reference with digest and provenance; no giant blobs in list APIs.
9. Approval/apply/undo authority remains Handrail-owned.
10. OpenAPI, generated schema, SDK and UI projection are contract-tested together.

## 1. Public API catalogue

Base: `/nexus/v1`. Human OIDC session, scoped CLI token or registered integration token. Cookie-auth browser mutations require CSRF and may require step-up/MFA.

| Method | Path | Purpose |
|---|---|---|
| GET | `/me` | Principal, workspace and permissions |
| GET | `/workspaces` | Workspace discovery |
| GET | `/projects` | Projects/repositories |
| GET | `/environments` | Environment inventory/classification |
| POST | `/missions` | Admit mission, idempotent |
| GET | `/missions` | Cursor-paged history |
| GET | `/missions/{id}` | Mission read model |
| GET | `/missions/{id}/workflow` | Read-only workflow canvas projection |
| GET | `/missions/{id}/events` | Ordered events by durable cursor |
| POST | `/missions/{id}/plan/accept` | Accept exact version/digest |
| POST | `/missions/{id}/cancel` | Request safe cancellation |
| POST | `/missions/{id}/replan` | Create new immutable plan revision |
| GET | `/overview` | KPI and engine health projection |
| GET | `/attention` | Needs-human projection |
| GET | `/activity/heatmap` | Daily mission volume/outcomes |
| GET | `/evidence/tree` | Mission-centred evidence tree |
| GET | `/agent-traces` | Filtered redacted trace index |
| GET | `/usage` | Usage ledger projection |
| POST | `/audit-exports` | Start redacted export |
| GET | `/audit-exports/{id}` | Export status/download metadata |
| GET | `/integrations` | Connector status |
| POST | `/integrations/{id}/revoke` | Revoke connector |

Do not introduce Nexus `/approve`, `/apply` or `/undo` endpoints that duplicate Handrail authority. UI discovers approvals globally but makes the exact proposal decision only against Handrail's human API/session.

## 2. Common request/response

### Request headers

| Header | Rule |
|---|---|
| `Authorization` | Authenticated human/CLI/service; no raw provider or target secret |
| `Content-Type` | `application/json` |
| `Idempotency-Key` | Required for mutating commands; tenant/operation scoped |
| `X-Request-ID` | Optional correlation only; server issues authoritative request ID |
| `X-CSRF-Token` | Required for cookie-auth browser mutations |
| `If-Match` | Expected resource version for conditional transitions |

Response:
```json
{"data":{},"meta":{"request_id":"uuid","api_version":"1","server_time":"2026-12-27T05:00:00Z","next_cursor":null}}
```

Error:
```json
{"error":{"code":"STATE_CONFLICT","message":"Resource changed since supplied version.","request_id":"uuid","retryable":false,"details":{"current_version":4}}}
```

No secrets, stack traces or cross-tenant existence signals in errors.

## 3. Create mission

`POST /missions`, `Idempotency-Key` required.

```json
{
  "workspace_id":"uuid",
  "project_id":"uuid",
  "environment_id":"uuid",
  "source":{"provider":"github","repository_id":"repo_123","repository_url":"https://github.com/org/repo","ref":"refs/heads/bugfix/input","commit_sha":null},
  "intent":{"type":"ticket","external_ref":"SUP-1847","title":"Repair paid customer support tier regression","description":"...","acceptance_criteria":["Paid customers receive priority support","Existing standard customers remain unchanged"]},
  "workflow_profile":"code-and-governed-repair.v1",
  "requested_risk_tier":"normal",
  "model_preferences":{"profile":"balanced","external_provider_allowed":false},
  "requested_deadline":"2026-12-27T14:00:00Z"
}
```

Do not accept `org_id`, native engine tenant IDs, raw credentials, tool lists, approval state, runtime identity or mission verdict from caller. Resolve those from server records.

Response `202` returns `mission_id`, state `investigating`, plan status, version, `workflow_url` and `events_url`. Errors include `UNAUTHENTICATED`, `FORBIDDEN`, `PROJECT_NOT_FOUND`, `ENVIRONMENT_MISMATCH`, `REPOSITORY_NOT_CONNECTED`, `IDEMPOTENCY_CONFLICT`, `QUOTA_EXCEEDED` and `WORKFLOW_PROFILE_UNAVAILABLE`.

## 4. Plan acceptance

`POST /missions/{id}/plan/accept`:
```json
{"plan_version":2,"plan_digest":"sha256:...","acceptance_reason":"Reviewed the code plan and affected-data scope.","acknowledged_risks":["repair_set_non_atomic","deployment_confirmation_required"]}
```
Server verifies digest/version, user eligibility, MFA/step-up, project/environment access, expiry and current policy. A stale digest cannot be accepted. Any change creates a new plan version requiring re-acceptance.

## 5. Mission detail response

```json
{
  "mission_id":"uuid","title":"Repair paid customer support tier regression","status":"running","aggregate_verdict":"in_progress","version":8,
  "workspace":{"id":"uuid","name":"Platform"},
  "project":{"id":"uuid","name":"billing-api","repository":"org/billing-api"},
  "environment":{"id":"uuid","name":"staging","classification":"staging"},
  "source":{"commit_sha":"...","tree_digest":"sha256:..."},
  "engines":{"workflo":{"run_id":"...","execution":"completed","qa":"pass","trust":"verified"},"handrail":{"proposal_count":5,"applied_count":2,"pending_approval_count":3,"reconciliation_required":false}},
  "timestamps":{"created_at":"...","started_at":"...","updated_at":"...","completed_at":null},
  "agent_summary":{"task_count":8,"completed":6,"blocked":1,"failed":0},
  "attention_reasons":["awaiting_approval"],
  "evidence_summary":{"required":12,"verified":9,"pending":3,"failed":0}
}
```

Engine fields are projections; native engine remains the authority.

## 6. Workflow canvas projection

`GET /missions/{id}/workflow` returns:

```json
{
  "schema_version":"nexus.workflow-projection.v1","mission_id":"uuid","projection_version":12,
  "layout_hint":{"direction":"LR","lanes":["nexus","workflo","handrail"]},
  "nodes":[
    {"node_id":"nexus.plan","lane":"nexus","owner":"nexus","kind":"plan","label":"Accepted plan","status":"verified","evidence_refs":["ev-1"],"blocking_reasons":[]},
    {"node_id":"wf.qa","lane":"workflo","owner":"workflo","kind":"qa","label":"Code QA","status":"verified","evidence_refs":["ev-2"]},
    {"node_id":"hr.repair.1","lane":"handrail","owner":"handrail","kind":"action","label":"Repair customer 101","status":"awaiting_approval","native_ref":{"type":"handrail_proposal","id":"..."},"evidence_refs":["ev-3"]}
  ],
  "edges":[{"from":"nexus.plan","to":"wf.qa","kind":"depends_on"},{"from":"wf.qa","to":"hr.repair.1","kind":"evidence_gate"}],
  "permissions":{"can_request_cancel":true,"can_accept_plan":false},"computed_at":"..."
}
```

Canvas is read-only. Dragging/layout does not mutate DAG/state. Unknown state remains visibly unknown.

## 7. Event contracts

`GET /missions/{id}/events?cursor=120&limit=100` returns `event_id`, `sequence`, `event_type`, `aggregate_version`, timestamps, actor, engine, step, correlation/causation IDs, payload digest, safe summary and evidence refs.

Ordering is sequence ascending; cursor exclusive. Client dedupes by ID and detects gaps. SSE reconnect starts from durable last sequence.

Initial event vocabulary: `mission.created`, `plan.proposed`, `plan.validated`, `plan.accepted`, `workflo.run.requested`, `workflo.run.admitted`, `workflo.step.started`, `workflo.step.completed`, `workflo.qa.completed`, `workflo.attestation.issued`, `deployment.receipt.verified`, `handrail.proposal.created`, `handrail.preview.ready`, `handrail.approval.pending`, `handrail.approval.granted`, `handrail.approval.rejected`, `handrail.apply.started`, `handrail.action.applied`, `handrail.action.stale`, `handrail.reconciliation.required`, `handrail.reconciliation.completed`, `postcheck.started`, `postcheck.completed`, `evidence.verified`, `mission.needs_human`, `mission.adjudicated`, `mission.completed`, `mission.cancel_requested`, `mission.cancelled`, `mission.replanned`.

Unknown event types are retained and rendered generically; never drop safety-related unknown events.

## 8. Overview KPI and heatmap

`GET /overview` returns window/timezone, seven KPI values, deltas, metric definition versions, numerators/denominators, engine health and freshness. KPI concepts:

- Active missions = non-terminal mission count.
- Needs attention = human action, stale evidence, pending approval, unknown or reconciliation.
- Verified outcomes = `verified_complete` numerator / valid mission denominator.
- Reconciliation required = unresolved Handrail target outcome.
- Failed missions = aggregate mission failed, not merely a QA-failed step.
- Usage = usage ledger, explicit unit and period.
- Approval wait = median from pending to decision; pending samples and censoring are documented.

`GET /activity/heatmap` returns date, mission count, outcome counts, data coverage and latest event. Cell intensity encodes mission volume; outcome markers are separate. Missing telemetry means incomplete data, not zero.

## 9. Attention and approval projection

Attention reason examples: `approval_pending`, `plan_review_required`, `qa_failed`, `qa_inconclusive`, `workflo_runner_lost`, `deployment_mismatch`, `handrail_edge_unavailable`, `target_reconciliation_required`, `partial_repair_set`, `evidence_invalid`, `receipt_expired`, `budget_exhausted`, `policy_revoked`, `security_event`.

Fields: ID, mission ID, reason, severity, owner engine, native ref, created/due/resolved timestamps, safe navigation links, requires-human, freshness and digest binding. A link to a proposal does not create an approval authority in Nexus.

## 10. Evidence tree and Agent Trace

Evidence tree groups Nexus, Workflo and Handrail child items. An item includes schema/version, digest, size/type, issuer/key ID, signature and trust chain status, source/attempt binding, timestamp, retention, expiry/revocation, classification, redaction and verifier version.

Agent Trace event fields: trace ID, mission/task/parent task, sequence, agent profile/version/digest, model provider/profile/version/region, prompt template/context digest, tool ID/version, capability grant/digest, arguments digest and safe preview, result digest and safe preview, status, denial, retry, tokens, cost, duration, evidence refs and timestamp. No chain-of-thought field exists. Raw payload storage is opt-in, redacted and retention-controlled.

## 11. Internal engine adapters

**Workflo adapter:** create/read run, attempt, mission, activity, cancel request, attestation, artifacts, runner health and verifier result. Validate org/project map and exact source digest. No direct Workflo SQL.

**Handrail adapter:** list allowed actions, create/read proposal, read events/approval, request dispatch only after server verifies Handrail approval and current state, read receipts, reconcile and request conditional compensation through Handrail-owned path. No duplicate policy engine.

Workflo attestation validation binds signature/key status/expiry, tenant, project, environment, mission/step, plan, source SHA/tree, runtime profile, QA/trust, artifact and evidence manifest.

## 12. Data entities and constraints

Nexus entity set: `organizations`, `workspaces`, `projects`, `environments`, `engine_bindings`, `missions`, `mission_steps`, `plan_versions`, `outbox`, `inbox`, `mission_events`, `engine_refs`, `evidence_refs`, `attentions`, `agent_runs`, `agent_trace_refs`, `usage_ledger`, `audit_exports`, `idempotency`, `memory_refs`.

Requirements: UUID IDs internally; `org_id NOT NULL`; composite tenant FKs; unique idempotency scope/key hash; unique source engine/event ID; unique mission sequence; immutable plan/evidence digests; CAS version field; outbox attempt/lock/next retry; retention indexes.

### 12.1 Illustrative SQL

```sql
CREATE TABLE nexus.missions (
  id uuid PRIMARY KEY,
  org_id uuid NOT NULL,
  workspace_id uuid NOT NULL,
  project_id uuid NOT NULL,
  environment_id uuid NOT NULL,
  external_ref text,
  title text NOT NULL,
  source_provider text NOT NULL,
  repository_id text NOT NULL,
  requested_ref text NOT NULL,
  accepted_commit_sha text,
  plan_version integer,
  plan_digest text,
  state text NOT NULL,
  aggregate_verdict text NOT NULL DEFAULT 'in_progress',
  version bigint NOT NULL DEFAULT 1,
  created_by text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz,
  FOREIGN KEY (org_id, workspace_id) REFERENCES nexus.workspaces(org_id, id),
  FOREIGN KEY (org_id, project_id) REFERENCES nexus.projects(org_id, id),
  FOREIGN KEY (org_id, environment_id) REFERENCES nexus.environments(org_id, id)
);
CREATE INDEX missions_org_created_idx ON nexus.missions(org_id, created_at DESC, id DESC);
CREATE INDEX missions_org_state_idx ON nexus.missions(org_id, state, updated_at DESC);
```

Illustrative only: add composite unique keys on referenced tables, FORCE RLS, separate migration and runtime roles; verify actual migrations before applying.

## 13. Event/outbox envelope

```json
{
  "event_id":"uuid","event_type":"workflo.attestation.issued","schema_version":"1",
  "source_engine":"workflo","source_event_id":"native-id","org_binding":"nexus-org-id",
  "mission_id":"uuid","step_id":"uuid","correlation_id":"uuid","causation_id":"uuid",
  "occurred_at":"...","recorded_at":"...","payload_digest":"sha256:...",
  "payload_ref":"private://...","signature_ref":"..."
}
```

Outbox dispatcher is at-least-once with lease and bounded retries. Inbox dedupes and verifies schema/digest/signature before projecting. Incompatible event version pauses new admission; unknown non-safety fields may be preserved, not silently dropped.

## 14. CLI contract

Commands: `nexus init`, `doctor`, `connect`, `project list`, `mission create`, `fix <ticket>`, `plan show`, `plan accept`, `status [mission-id]`, `trace`, `evidence`, `review`, `apply`, `stop`, `reconcile`, `export`, `config`. CLI is API client/bootstrap diagnostics, never a policy bypass or target-credential store. Human approval stays in Handrail authenticated UI/session.

## 15. Compatibility and test requirements

OpenAPI lint; breaking-change check; JSON Schema parity in Python/TypeScript; canonical digest golden vectors; unknown-field rejection; signature/expiry/revocation vectors; out-of-order/duplicate events; PG RLS/pool reuse; auth audiences across human/CLI/agent/runner/Edge; frontend KPI/canvas projections against fixture data; exact-SHA engine adapter contract check.
