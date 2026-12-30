# P7 · Alerts and incident response

30 December 2026 · Shadow pilot · Production NO-GO

## Operator guide

1. Upgrade the P6 managed deployment using the existing migrator through 016. Keep the non-owner nexus_runtime database role. Start the API, console and dedicated integrations worker described in [P6](P6-qualification.md). No new worker credential is required.
2. In Alerts & incidents, open Incident rules as an owner or org admin with a fresh MFA session. The default critical acknowledgment target is 15 minutes and warning target is 60 minutes. Critical must be 1–60 minutes and cannot exceed warning (1–240). Provider unavailability can be promoted to critical. Updates use optimistic revision checks. Open incidents keep their original policy.
3. P6 observations with findings open an incident on the first affected check. Additional failed checks on the same mission add alerts and evidence to the open incident. Checks without a linked mission use a separate environment integration incident. The console shows up to 200 incidents, open first. The sidebar count covers all unacknowledged incidents and polls every 15 seconds. It is independent of the current filter.
4. Select a record and assign an active engineer in the same environment. The assignee acknowledges the incident. Reassignment clears acknowledgment. Any scoped engineer may escalate an open incident. The integration worker also escalates unacknowledged incidents after the deadline, including when no new GitHub check is due. Escalations appear in the in-app queue and audit trail. There is no email, PagerDuty, Slack or target dispatch.
5. Inspect the source and deployed revisions and the underlying incident graph. Export the signed JSON snapshot. The latest 100 events are included, with a truncation marker. Opened, detected and recovered events carry immutable evidence. Each includes the source check, scope, binding, collection time, finding and available P5 delivery proofs. The current Workflo and Handrail observation summary and digest are included when present. The snapshot does not assert that Workflo tested a specific artifact.
6. Request another check in Integration health after independently correcting the cause. A clear observation never closes an incident automatically. Closure requires the assigned engineer, acknowledgment, an unchanged incident version, matching configuration and a clear check from the last five minutes. Mission incidents also require the same current delivery and a fresh signed runtime. An unresolved discrepancy or a newer incompatible plan blocks closure. A future recurrence after resolution opens a new incident.

## Engineering boundaries

Nexus owns response state. The worker inserts the check and corresponding incident event in one database transaction. A per-binding transaction lock serializes changes. A unique check reference prevents repeated ingestion of the same observation. Repeated independent checks remain visible. API commands include the rendered version and reject stale submissions with 409. Reload before deciding whether to retry. Postgres forces tenant RLS and grants the application SELECT and INSERT on the journal. The worker does not receive the API signing key.

Under /nexus/v1 use GET /incident-summary, GET /incidents, POST /incident-rules, POST /incidents/{id} and GET /incidents/{id}/evidence. Use normal managed authentication and CSRF protection. Commands accept version, action (assign, acknowledge, escalate or resolve) and assignee UUID for assignment. See [OpenAPI](../nexus/openapi.json). Governance audit projects both policy and response events.

To verify an export, obtain the trusted public key by a separate channel, check key_id, scope and issued_at, then remove the hex signature and verify Ed25519 over the canonical UTF-8 encoding of the remaining object. Compare digest(record) with record_digest and each embedded digest(evidence) with evidence_digest using nexus.canonical. The API signs at export time. An export cannot establish current operational state or defeat compromise of the signing service.

## Reproduction

Use the existing pinned integration harness with PG_BIN and CHROME_PATH configured. Run from the project root. Browser suites share output names and should run in sequence.

```sh
npm test
npm run build
python -m nexus.contracts --check
python -m pytest -q integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py
python integration/run_pg.py --nexus
python integration/run_pg.py --identity-browser
python integration/run_pg.py --browser
python integration/run_pg.py --review-browser
python integration/run_pg.py "$PWD/integration/test_engines.py"
```

Automated checks use disposable PostgreSQL and loopback HTTPS. The P7 provider is simulated, with real signatures and the production code paths for webhook verification, refresh, journaling, access checks and evidence export. The deadline test advances the evaluation timestamp without changing the host clock. Real customer incidents, real GitHub App delivery, production signers, external notifications, load and high availability are outside this qualification. The local engine suite uses existing patched staging fixtures independently of the drift scenario.

## Limits and rollback

Escalation depends on a running, configured integration worker with an active binding. Missed deadlines are processed on its next eligible scan, up to 100 per binding per pass. Monitor worker liveness separately. There is no historical P6 backfill or suppression rule. A stopped reporting source can leave a case open until fresh evidence arrives. Restrict evidence access, define retention and qualify key custody and operational recovery before production. For rollback, stop the new worker and revert the API and console together to P6. Preserve the append-only table for audit and restore the P7 worker before relying on escalation.
