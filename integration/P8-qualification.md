# P8 · Mission evidence integrity

31 December 2026 · Project Nexus · Shadow pilot only · Production NO-GO

Base commit `897b7f18f7a79a8ce0f38654e55d78eb0935b184ef6d1454128314f535b8e383`. This change belongs to Nexus. No upstream engine, customer target, model, deployment or production authorization changed.

## What an operator can conclude

A matched artifact means a signed runtime observation agreed with a signed build for the checked revision at the time shown. A reviewed link means two people attributed the exact delivery to a mission and plan. Independent QA, authorization to change data and successful business outcomes each require separate evidence. None follows from these two facts.

| Work item | Result | Reproduce or inspect |
| --- | --- | --- |
| NX-01 | Reproduced both 40→40 and 40→64 mismatches. Before the change both raw matches passed and both missing-relationship assertions failed. | integration/test_identity.py, test_delivery |
| NX-02 | Chromium followed the same mission through signed graph, drift, recovery, closure, proposal, reviewer confirmation and signed v2 download. The plan stayed pending and neither engine observation existed for this mission. | integration/identity.mjs and integration/test_identity_browser.py |
| NX-03 | Research protocol and synthetic calibration available. Three design-partner conversations and one authorized manual baseline outstanding. | [Field scorecard](P8-manual-baseline.md) |
| NX-04 | Ordered reasons, role and safe next step in nexus/assessment.py. Includes a partial-set rule for future projections. Managed multi-record sets remain out of scope. | integration/test_assessment.py |
| NX-05 | Append-only proposal and review, binding checks, conflict and retry semantics. Explicit proposal confirms the affected source. The legacy plan reference alone never identifies a fix. | migration 017 and test_delivery |
| NX-06 | One statement per batch. Read detail, history or graph in repeatable-read transactions. Requests recompute at database time. | Compare facts_digest for the same inputs, including current proof ages. |
| NX-07 | v2 signed summary, graph and projections agree. v1 export remains a separate historical event archive. | test_delivery compares five views and rejects altered bytes and wrong context. |

## Operator walkthrough

1. Apply migrations through 017 using the existing migration owner before starting the new API. Retain forced RLS and the non-owner runtime role. Upgrade console and API together. Existing historical observations start unlinked.
2. In a configured shadow site, create a staging shadow preview mission. Read the planned source and confirm its meaning with the incident owner. Use the GitHub & CI flow for the candidate revision, workflow run and independent proofs. For App sites, wait for a healthy matching refresh. A failed manual read conservatively blocks the observed delivery until a new successful delivery check.
3. Open Incident graph. Confirm repository ID, source, candidate, CI attempt, plan digest, build and runtime, deployment identity and timestamp. The engineer may propose a relationship on a current match. If the source is wrong, stop and correct the plan. Do not use candidate review as a replacement for plan review.
4. A separate reviewer with current step-up opens the same mission, inspects proof identifiers and confirms or rejects the link. Reload after an uncertain response. Repeating the exact key and payload returns the original decision. A changed version, stale snapshot or reused key with different arguments returns a conflict. A new delivery or replan needs fresh attribution. A recorded incident change also invalidates the previous link.
5. Export assessment for a point-in-time handoff. Check the top blocker, responsible role and missing evidence. A resolved drift case can coexist with a pending plan, absent preview and no business receipt. Refresh before acting on an old screen.

### API and decision rules

Append the following paths to `/nexus/v1/missions/{mid}`. Use the existing scoped grant or managed session, CSRF and origin protections. The [OpenAPI file](../nexus/openapi.json) describes request fields.

| Method and path | Semantics |
| --- | --- |
| GET /assessment | Current facts, stable digest excluding evaluation time, earliest expiry, ordered blockers and next role |
| POST /assessment/candidate | UUID Idempotency-Key. Copy delivery_id, affected_sha, candidate_sha, repository_id and attempt from proposable_link. Send facts_digest and action propose, review or reject. No target operations. |
| GET /assessment/export | Signed nexus.assessment-export.v2, latest facts only. Complete is always false. |
| GET /incident-graph | Existing signed graph with nested assessment, at most 50 observer runs and explicit overflow flag |
| GET /export | Historical v1 mission archive, without P8 relationship claims |

Cancellation and reconciliation take precedence, then unresolved incident, expired plan, missing or stale delivery, source or candidate gap, pending plan, observation and preview review. Independent QA is always unproven. A refresh gap, CI failure, attempt change or 300-second runtime expiry prevents a current match. The most recent incident is projected. Full history, per-record sets, customer identifiers and business receipts are outside the summary. Signing authenticates this limited view. It cannot establish that the running artifact fixes the defect.

For offline validation, save the data object from the v2 export. Obtain the expected identity object independently from the mission under review and the trusted public key from the signing administrator. Check key ID and observation times. Never trust key material from the packet itself.

```sh
python -m nexus.audit assessment.json --public-key "$PINNED_PUBLIC_HEX" \
  --tenant "$TENANT" --mission "$MISSION" --version "$VERSION" \
  --assessment-identity expected-identity.json
```

A valid signature returns exit 0 with aggregate_verdict unverified. Wrong identity or invalid integrity returns 8. Without the identity option the existing v1 verifier applies.

## Local verification

Use the pinned development environment with PG_BIN and CHROME_PATH set. Native suites additionally require prepared Workflo and Handrail checkouts. Run browser suites sequentially. Never point fixtures at customer systems.

```sh
npm test
npm run build
python -m nexus.contracts --check
python -m pytest -q integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py
python integration/run_pg.py --nexus
python integration/run_pg.py --identity-browser
python integration/run_pg.py --review-browser
python integration/run_pg.py --browser
python integration/run_pg.py "$PWD/integration/test_engines.py"
python integration/run_pg.py --engine-browser
```

Local checks included 2 Node tests, 50 selected Python tests, 42 PostgreSQL/decision checks, migration replay and 41-table logical restore. Managed HTTPS uses simulated providers and disposable signing identities. Native observation and the disposable five-record development demo are separate checks. The latter uses the fixed Workflo worker, an isolated test database and the Handrail test harness. It never qualifies production isolation. The test launcher now uses the same Node loader as the native observation suite. Redacted changes validate against a persisted schema while native review still requires the target ID.

For rollback, stop new candidate decisions, preserve the journal and restore the previous console/API pair. Retain migration 017. Treat every legacy match as an artifact comparison only. No release until independently reviewed with trusted provider evidence, real identity, operational recovery and the applicable isolation and action gates.
