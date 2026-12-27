# 05 · API, Event & Data Contracts
**Version:** 1.0 · **Contract status:** proposal for code generation and review, not a published operational API

## Contract principles
Public REST/JSON uses `/v1`; all write endpoints demand authenticated tenant scope, `Idempotency-Key`, JSON Schema validation, optimistic version, correlation ID, and server-side RBAC. Nexus is the authority for mission state; Workflo and Handrail remain authoritative for their own states. Events are at-least-once. Unknown downstream effect becomes explicit `RECONCILING`.

## HTTP envelope
Request headers: `Authorization: Bearer <scoped-token>` or secure OIDC cookie plus CSRF; `X-Nexus-Organization` (untrusted hint, compared to identity); `Idempotency-Key`; `X-Correlation-ID`; `If-Match` for versioned updates. Never trust a client-selected role or tenant ID.
Response:
```json
{"data":{"mission_id":"mis_2841","state":"NEEDS_HUMAN"},"meta":{"request_id":"req_123","mission_version":17,"projection_as_of":"2026-12-27T07:05:00Z","source_freshness":"CURRENT"}}
```
Error:
```json
{"error":{"code":"STATE_CONFLICT","message":"The mission changed; refresh before deciding.","request_id":"req_123","retryable":false,"details":{"expected_version":17,"actual_version":18}}}
```

## Endpoint catalogue
| Method | Route | Caller | Effect / response |
|---|---|---|---|
| POST | `/v1/missions` | engineer | Create mission with pinned ticket and project |
| GET | `/v1/missions` | scoped member | Filter, paginate and expose explicit status |
| GET | `/v1/missions/{id}` | scoped member | Authoritative mission + projection freshness |
| GET | `/v1/missions/{id}/events` | scoped member | Cursor-based immutable event history |
| POST | `/v1/missions/{id}/investigate` | engineer | Submit authorized Workflo investigation |
| POST | `/v1/missions/{id}/verify-code` | engineer | Request Workflo QA + receipt verification |
| POST | `/v1/missions/{id}/bind-deployment` | deploy approver | Register signed deployment identity |
| GET | `/v1/missions/{id}/deployment-proof` | member | Return evidence verification status |
| POST | `/v1/missions/{id}/repair-sets` | engineer | Submit bounded typed repair plan |
| GET | `/v1/missions/{id}/repair-sets/{set}` | member | Current per-record outcome/proposals |
| GET | `/v1/approvals/inbox` | reviewer | Filtered, paginated action queue |
| GET | `/v1/approvals/actions/{id}` | reviewer | Preview, version, deployment, policy, history |
| POST | `/v1/approvals/actions/{id}/decision` | reviewer | Forward validated binding to Handrail |
| POST | `/v1/repair-sets/{id}/apply` | engineer (not reviewer) | Start sequential approved dispatch |
| POST | `/v1/repair-sets/{id}/refresh-previews` | engineer | Invalidate stale decisions, request new previews |
| POST | `/v1/repair-sets/{id}/reconcile` | operator | Reconcile target effects read-only |
| POST | `/v1/repair-actions/{id}/undo-request` | authorized human | Separate Handrail conditional undo proposal |
| GET | `/v1/missions/{id}/evidence` | auditor | Evidence manifest with verification states |
| GET | `/v1/missions/{id}/export` | auditor | Redacted, hash-addressed archive manifest |
| GET | `/v1/health/live` | operator | process liveness only |
| GET | `/v1/health/ready` | operator | dependencies with explicit degraded state |

All `POST` operations are proposals or requests unless an authoritative downstream completion is confirmed. An HTTP 200 is never itself proof of target mutation.

## Canonical mission schema
```json
{
  "$id": "https://schemas.nexus.example/v1/mission.json",
  "type": "object",
  "additionalProperties": false,
  "required": ["id","organization_id","project_id","ticket_ref","state","version","created_at"],
  "properties": {
    "id":{"type":"string","pattern":"^mis_[A-Za-z0-9_-]+$"},
    "organization_id":{"type":"string","minLength":1},
    "project_id":{"type":"string","minLength":1},
    "ticket_ref":{"type":"string","maxLength":256},
    "state":{"enum":["CREATED","INVESTIGATING","FIX_PROPOSED","VERIFYING_CODE","CODE_VERIFIED","DEPLOYMENT_PENDING","DEPLOYMENT_VERIFIED","REPAIR_PREVIEWING","PENDING_REVIEW","APPLY_READY","APPLYING","RECONCILING","NEEDS_HUMAN","RESOLVED","FAILED","CANCELLED"]},
    "version":{"type":"integer","minimum":1},
    "created_at":{"type":"string","format":"date-time"}
  }
}
```

## Signed Workflo execution attestation
Fields and validations:
| Field | Type | Validation |
|---|---|---|
| `schema_version` | string | exactly `nexus.workflo-attestation.v1` |
| `issuer`, `kid`, `audience` | string | trusted signer, active key, Nexus receiver audience |
| `tenant_id`, `project_id`, `environment_id` | string | exact audited mapping to Nexus |
| `workflo_run_id`, `attempt_id` | string | existing verified Workflo identity |
| `source_sha` | full git SHA | match expected repository revision |
| `plan_digest`, `qa_profile_digest` | SHA256 | match approved immutable contracts |
| `execution_status` | enum | never conflated with QA/trust |
| `qa_status` | enum | PASS only with independently checked report |
| `trust_status` | enum | VERIFIED only after verifier acceptance |
| `evidence_manifest_digest` | SHA256 | matches immutable evidence contents |
| `issued_at`, `expires_at`, `nonce` | signed data | time bounds and replay defense |
| `signature` | signed envelope | domain-separated canonical serialization |

## Deployment proof
```json
{
  "schema_version":"nexus.deployment-proof.v1",
  "mission_id":"mis_2841",
  "organization_id":"tenant_demo",
  "environment_id":"production-demo",
  "source_sha":"FULL_SOURCE_SHA",
  "image_digest":"sha256:FULL_CONTAINER_DIGEST",
  "deployment_id":"DEP-381",
  "build_provenance_digest":"sha256:...",
  "health_check":{"status":"PASS","observed_at":"2026-12-27T07:00:00Z","observer":"customer-deploy-observer"},
  "signer_identity":"customer-deploy-signer",
  "signature":"...",
  "verification_status":"NOT_YET_VERIFIED"
}
```
If `verification_status` is not `VERIFIED`, strict production repair cannot be approved. Never take client-supplied status as truth.

## Five-record repair proposal contract
```json
{
  "schema_version":"nexus.repair-set.v1",
  "mission_id":"mis_2841",
  "action_name":"customer.set_support_tier",
  "action_version":1,
  "environment_id":"synthetic-demo",
  "max_rows_per_action":1,
  "deployment_binding_digest":"sha256:...",
  "actions":[
    {"sequence":1,"record_id":"CUS-00481","expected_version":12,"from":"standard","to":"priority"},
    {"sequence":2,"record_id":"CUS-00516","expected_version":11,"from":"standard","to":"priority"},
    {"sequence":3,"record_id":"CUS-00532","expected_version":14,"from":"standard","to":"priority"},
    {"sequence":4,"record_id":"CUS-00548","expected_version":10,"from":"standard","to":"priority"},
    {"sequence":5,"record_id":"CUS-00567","expected_version":18,"from":"standard","to":"priority"}
  ]
}
```
Each item becomes a separately identified Handrail proposal and independently authorized action. This JSON is an **illustrative fixture**, not approved execution instructions.

## Approval decision
```json
{
  "action_id":"act_003",
  "decision":"APPROVE",
  "preview_digest":"sha256:...",
  "action_args_digest":"sha256:...",
  "deployment_binding_digest":"sha256:...",
  "expected_record_version":14,
  "policy_version":"customer-policy@1",
  "reviewer_principal":"human:reviewer-01",
  "reason":"Verified scoped repair in synthetic fixture"
}
```
The server derives reviewer principal from session, checks separation of duties and forwards exact reviewed binding to Handrail. Never trust the principal in client JSON as identity.

## Event envelope
```json
{
 "schema_version":"nexus.event-envelope.v1",
 "event_id":"evt_900",
 "aggregate_type":"mission",
 "aggregate_id":"mis_2841",
 "tenant_id":"tenant_demo",
 "sequence":24,
 "event_type":"repair_set.stale_detected",
 "causation_id":"act_003",
 "correlation_id":"req_123",
 "occurred_at":"2026-12-27T07:04:00Z",
 "payload":{"action_id":"act_003","expected_version":14,"observed_version":15},
 "payload_sha256":"sha256:...",
 "issuer":"nexus-saga",
 "signature":"..."
}
```
Envelope `event_id + issuer` is unique; payload hash immutably bound; schema evolution is additive within major version. Consumers reject unknown major version, quarantine invalid signature, and project by aggregate sequence. Event type names: `mission.created`, `mission.investigation_requested`, `workflo.run_observed`, `workflo.receipt_verified`, `deployment.binding_verified`, `repair_set.created`, `repair_action.previewed`, `repair_action.approved`, `repair_action.rejected`, `repair_action.applied`, `repair_action.stale`, `repair_set.needs_human`, `repair_action.undo_requested`, `repair_action.undone`, `mission.resolved`.

## Read projection shape
```json
{
  "mission_id":"mis_2841",
  "state":"NEEDS_HUMAN",
  "source_truth":{"workflo":"CURRENT","handrail":"CURRENT","deployment":"CURRENT"},
  "summary":{"total":5,"applied":2,"stale":1,"not_applied":2},
  "actions":[
    {"record":"A","approval":"APPROVED","execution":"APPLIED"},
    {"record":"B","approval":"APPROVED","execution":"APPLIED"},
    {"record":"C","approval":"APPROVED","execution":"STALE"},
    {"record":"D","approval":"APPROVED","execution":"NOT_APPLIED"},
    {"record":"E","approval":"APPROVED","execution":"NOT_APPLIED"}
  ],
  "is_simulated":true
}
```

## Contract tests
- NX-API-001: missing tenant or mismatched tenant => 403 and zero downstream effects.
- NX-API-002: same idempotency key + same digest => identical response and exactly one mission.
- NX-API-003: same idempotency key + different digest => 409.
- NX-API-004: stale ETag/version => 412, no decision.
- NX-API-005: forged Workflo signature => 422 and mission blocked.
- NX-API-006: valid signature wrong audience or tenant => 422.
- NX-API-007: mismatched image and source => deployment proof rejected.
- NX-API-008: reviewer is original proposer => Handrail rejects.
- NX-API-009: approval preview digest changed => cannot apply.
- NX-API-010: event duplicate/reordered => projection remains consistent.
- NX-API-011: readback missing => not RESOLVED.
- NX-API-012: shadow environment `apply` => denied independent of UI.
- NX-API-013: synthetic 2 applied / 1 stale / 2 untouched.
- NX-API-014: refreshed preview invalidates prior approval.
- NX-API-015: cursor pagination cannot disclose other tenant history.
- NX-API-016: old schema major or missing signature => quarantine.
