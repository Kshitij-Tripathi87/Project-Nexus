# Durable observation workflow

For managed sessions, enrollment, directory service credentials and rollback see [managed identity](../integration/identity-qualification.md). Both runtime modes require migration 010. Run `python -m nexus.contracts --check` to verify the API and configuration schemas.

Nexus supports two bounded workflows. `observe.v1` reads previously mapped engine records. `shadow.v1` requests a new Workflo admission inspection on the mapped run, checks the commit and development evidence, then submits a staging-only Handrail shadow proposal. These workflows cannot authorize target writes. Plan acceptance belongs to Nexus. Approval, application and undo belong to Handrail.

See the [OpenAPI document](openapi.json), [deployment schema](deployment.schema.json), [signed event implementation](events.py) and [P1 validation record](../integration/P1-validation.md). The separate prototype UI remains disconnected.

## Try the workflow locally

Run from the project root. [Engine setup](../integration/README.md) prepares the pinned sources, dependencies and PostgreSQL binaries.

```powershell
.venv/Scripts/python.exe integration/run_pg.py "../../../../integration/test_engines.py" -s
```

The integration creates separate Workflo and Nexus databases. It checks upgrade from the [initial migration](migrations/001_observation.sql), reapplies migrations through [004](migrations/004_dispatch.sql), and restores 16 tables into a fresh schema under nexus_owner. The runtime uses nexus_runtime. It uses the real Workflo API in process and a Handrail test relay, with no real customer target. The temporary databases are removed after the test.

The test checks idempotent creation, an altered request under the same key, wrong plan digest, simultaneous acceptance, tenant and project scope, immutable plan and event history, competing workers, an expired claim across database pool recreation, a single stored result, terminal-state protection, cancellation including an in-flight response, retries and revocation.

## Operating against existing records

Use only a private development database. Provision distinct login roles nexus_owner and nexus_runtime without superuser or bypass-RLS privileges. Give the owner an empty dedicated database and execute the SQL files in migrations in filename order in one transaction as that owner. The runtime needs database connect access and the grants in the migration. Keep these credentials separate from engine identities.

Supply an authenticated operator context from a trusted process. The CLI expects NEXUS_DSN for the restricted runtime, UUID values in NEXUS_TENANT, NEXUS_WORKSPACE, NEXUS_PROJECT, NEXUS_ENVIRONMENT and NEXUS_ACTOR, plus the two engine origins and identities listed in the [integration guide](../integration/README.md). The process is trusted to choose this context. PostgreSQL transaction-local tenant scoping is a guard against accidental cross-tenant queries. It cannot authenticate a caller who controls the process or database login.

The following CLI instructions are for observation only. For a governed preview use the API below.

1. Run `.venv/Scripts/python.exe -m nexus.cli register binding.json` with a trusted mapping. Both engine reads must succeed. Keep the returned binding UUID.
2. Run `.venv/Scripts/python.exe -m nexus.cli create BINDING_UUID "Inspect existing shadow preview" --key review-001`. Substitute the UUID. Review the returned plan, mission ID, expiry, version and digest.
3. Run `.venv/Scripts/python.exe -m nexus.cli accept MISSION_UUID --version 1 --digest PLAN_DIGEST` only after reviewing that exact plan. This queues an observation. It grants no Handrail authority.
4. Run `.venv/Scripts/python.exe -m nexus.cli work` to process at most one eligible job in the configured scope. Repeat for subsequent jobs. Use `.venv/Scripts/python.exe -m nexus.cli detail MISSION_UUID` for the latest version, events and result.
5. Use `cancel MISSION_UUID --version CURRENT_VERSION` for an open mission or `revoke BINDING_UUID` to disable a mapping. Revocation blocks future admission and results. It does not recall a read already sent.

## Running the P1 API and worker

Use the same restricted runtime database and engine origins described above. After registering the trusted binding, point NEXUS_CONFIG at a private JSON file matching [deployment.schema.json](deployment.schema.json). Each deployment serves one binding and one Nexus scope. Supply these settings from an authorized operator or identity service.

- The scope object contains tenant, workspace, project and environment UUIDs. Set binding_id to the registered ID and worker_id to the service actor UUID.
- The grants map uses the lowercase SHA-256 hex digest of a high-entropy opaque CLI token as its key. Each entry contains actor UUID, audience nexus.v1, role, expires and optional step_up_until. Times are timezone-aware. Only a reviewer with a current step-up grant can accept a plan. The operator must provision this timestamp after a real identity check. This deployment does not perform MFA or OIDC itself. Send the original token only in the Authorization Bearer header.
- Set enabled to true for admission. Set signing_id to the Nexus signing key ID. The API process needs NEXUS_SIGNING_HEX containing the 32-byte Ed25519 private seed in hex from a protected secret source. Keep it out of the config and the worker. Supply trusted incoming public keys via peers, each containing engine, key_id and public_hex. Keep old verification keys available while outstanding pages exist. Configuration changes block API traffic until restart. The worker reloads configuration on each poll and checks the reviewer and policy at dispatch checkpoints.
- Omit policy for observation only. For shadow work, set policy.source_commit to the exact Workflo commit, policy.environment to staging, policy.customer_id to a synthetic fixture ID, and policy.support_tier to priority. Use a dedicated shadow-scoped Handrail identity with read and propose rights and a Workflo identity with read and mission submission rights. Never use production targets. Workflo and Handrail validate their respective native credentials.

Start separate processes in the project root using the prepared virtual environment.

~~~powershell
.venv/Scripts/python.exe -m nexus.runtime api --port 8090
.venv/Scripts/python.exe -m nexus.runtime worker
~~~

The API binds to 127.0.0.1. Use the once subcommand for a single poll. Supplying the native engine tokens, runtime DSN and configuration is required outside the disposable test. No permanent accounts, keys or services were installed.

## Shadow dispatch upgrade

Stop older workers and the API before upgrading. Apply migrations in order, including 004. Deploy the API and workers together. A shadow deployment requires `dispatch_public_hex` in the operator configuration. Set this to the 64 lowercase hex characters encoding the Ed25519 public key corresponding to the API signing seed. The worker uses only the public key. Keep the signing seed out of worker environments. Replan outstanding unsigned shadow plans before acceptance. Already queued unsigned work stops for review. Avoid running older workers against the upgraded queue.

Acceptance stores the signed Nexus grant and the outbox job in the same transaction. Grants expire after at most five minutes, subject to the reviewer's shorter step-up and login deadlines. A change to the signing key, session, policy, scope or worker can invalidate queued work. The worker reserves exactly four ordered calls at most, covering inspection, proposal and the two native reads. It checks authority again at completion. Reservations count against the budget even if a process stops before the send. Reconcile ambiguous dispatches against native engine records before starting any new mission.

The workflow view and audit download report grant digests, expiry and reserved calls. The private grant stays in the tenant-scoped database. This gate applies to the fixed shadow workflow. Workflo and Handrail continue to enforce native credentials.

## Mission API

All public paths use /nexus/v1. GET /me returns the provisioned identity and scope. GET /health/engines probes both native liveness routes. Liveness alone does not establish authorization or production readiness.

POST /missions accepts workspace_id, project_id, environment_id, intent (a bounded string) and an optional workflow_profile (defaults to observe.v1). The operator mapping and native read checks remain required. It rejects extra fields. Use a fresh Idempotency-Key of 8–96 printable non-space ASCII characters for each new mutation. Reusing it with the same body and version returns the saved response. A conflicting reuse returns 409 and records an attention item. A 202 response means persisted, not executed.

GET /missions defaults to the original ascending UUID traversal. Use order=created_desc or order=created_asc for chronological history with an exclusive signed h1 cursor. Pass next_cursor unchanged with URL encoding. The server checks the active grant and binding on every request. A token is scoped to tenant, workspace, project, environment, binding, order, q and stage. Restart from page one after changing filters or rotating the signing key. Invalid chronological cursors return 422. History denies revoked bindings.

Apply migrations through 009. The immutable sequence-one event supplies created_at and owner_id, including on installations where migration 002 populated the legacy column with the migration time. Missing creation events yield null dates and sort last. last_activity_at comes from the latest event. Identical timestamps use mission UUID in the same direction. meta.total counts matching missions in the current binding. q is a literal case-insensitive substring of summary, mission ID or stage. The console saves order and stage in the URL fragment. Operators should exclude request query strings from logs since searches can contain incident data.

GET /missions/intake with the original Idempotency-Key and a valid bearer grant returns the committed mission ID or null. The lookup is scoped to the creating actor, tenant and binding. It never submits a command. Repeating POST /missions with the original payload and key is safe after an ambiguous response. A different payload under that key returns 409.

POST /missions/{id}/investigation takes a GitHub repository and full SHA plus optional CI run, result, build digest, deployment ID, runtime digest and health. Use If-Match and Idempotency-Key. Each report replaces the displayed attestation while awaiting plan review. The new plan binds its digest. Previous reports remain in events and signed exports. A pinned shadow plan rejects another SHA. A matching human report still leaves assurance blocked. Only enter identifiers suitable for export.

POST /missions/{id}/shadow-review takes decision (agree or disagree) and preview_digest with the same concurrency headers. Only an independent stepped-up reviewer may annotate an observed staging shadow plan. Nexus checks a fresh native read against the saved proposal, policy, target, revision and expiry. The review remains local, creates no dispatch and grants no authority. A new preview requires a new mission. The inspector uses the policy-bound customer identifier for stepped-up reviewers only. Signed exports include the redacted tier diff, proposal reference and review.

GET /missions/{id} returns the current plan, digest, version, state, engine observations and attention reasons. GET /missions/{id}/workflow provides a read-only lane projection. GET /missions/{id}/events provides signed pages in ascending sequence order. Both lists accept limit from 1 to 100 and exclusive cursor. A null next_cursor means the current page is the last one.

POST /missions/{id}/replan and /cancel take a reason. POST /missions/{id}/plan/accept requires plan_version, plan_digest and acceptance_reason. For all three use If-Match with the quoted decimal mission version, for example "2". Replanning creates a new immutable revision of the same bounded workflow. Plan lifetime is one hour. No Nexus endpoint approves, applies or reverses a target change.

## Signing and recovery

The [mission console](../README.md#authenticated-mission-console) runs on the same origin as the API. After applying migration 003, any scoped reader can download a snapshot via GET /nexus/v1/missions/{id}/export. A successful issuance records the actor, export ID, mission version, digest and timestamps in the tenant's append-only exports table. This tracks issuance only. A network interruption can occur after commit. No mission transition is emitted. The signed nexus.audit.v1 envelope uses the Nexus projection key and canonical encoding. The offline verifier requires an externally pinned public key, tenant, mission ID and version. Its 24-hour validity window limits acceptance of old snapshots. Downloaded files remain readable after expiry. Key revocation and current version lookup are operator responsibilities.

POST /internal/v1/events requires a signed version 1.0 envelope from the pinned engine key. The supported facts are workflo.step.completed, handrail.preview.ready and handrail.reconciliation.required. Sign the normalized Pydantic JSON model without signature using Ed25519 over UTF-8, sorted keys, compact separators and ASCII escaping. Timestamps use UTC with Z in the incoming examples. The payload digest uses SHA-256 with the sha256: prefix over the same JSON encoding. See [the executable example](../integration/api_checks.py). The receiver validates the audience, key, tenant, mission, native record, digest and per-engine sequence. New facts have a one-day freshness window and 60 seconds of clock skew. Replay of the same ID and body is harmless. Unrecognized contracts fail closed. Gaps require redelivery starting at the missing sequence.

Accepted facts and mission events commit together. Signed facts cannot mark a mission verified. Outbound events use the nexus.projection audience and are signed on first read, persisted, then redelivered unchanged. Consumers must pin signing keys, verify signatures and persist the last consumed sequence. This is pull-based delivery.

The transactional outbox uses a worker identity, lease ID, attempt counter and 45-second expiry. Safe read failures have bounded exponential backoff with jitter and a three-attempt limit. A crash before command dispatch permits recovery. Once a shadow send is checkpointed, an ambiguous result moves to needs_review instead of replaying the operation. An observed result records native states as read. PROPOSED does not imply a finished preview. Inspect preview_digest and signed events separately. The aggregate verdict remains unverified.

## Limits

The bounded profiles and scoped CLI grants cover the first mission workflow. General repository execution, production identity federation, production event publishers, independent deployment and QA attestation, managed signing keys, live approvals, writes and automatic repair remain outside this implementation. Operator-supplied correlation is checked against both native APIs but does not independently prove the business relationship between the two records.
