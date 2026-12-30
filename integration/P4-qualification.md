# Nexus P4 · Evidence and review
30 December 2026 · Local engineering pilot · Production NO-GO

## What changed

Project Nexus owns the console, read models, signature export, review journal and verifier. This incremental patch applies to the preserved P3 source derived from PR #7 b7d03b1. The unpublished Windows P1 f34b7d3 was not available. No upstream changes or production deployment. The ZIP source already includes the patch.

Under Trust & Assurance, Approval inbox has separate preview and observer queues. For each Handrail proposal inspect the action version, proposed value, customer where authorized, expiry, preview digest and available source/deployment report. Navigate one proposal at a time. The existing shadow-review route rechecks scope, independent reviewer, plan, revision, current engine result, expiry and proposal digest. The reviewer records agreement or disagreement only. No Handrail approval, apply, worker dispatch or write is issued. Unverified deployment remains unverified.

Evidence intelligence reads the historical agent revision, policy, grant and result. A linked record means the stored references agree. Missing output, a denied read and a historical run without a grant have different states. No model is called. A blocked attempt is not proof that its supplied mission ID exists. The observation record excludes customer row values and full engine payloads. The existing mission export separately covers mission evidence and preview reviews.

A second, independent reviewer with current step-up may record one opinion per run. The run actor, agent owner and policy owner cannot decide. A repeated identical submission by that reviewer returns the original record. Changed inputs or competing decisions fail. Decisions are bound to the digest of the assembled facts. A signature also covers the opinion, timestamp and tenant scope. The review is stored in a forced-RLS, insert-only table for the runtime role.

Governance audit merges scoped mission events, policy versions, agent revisions, grant issue/closure, observer runs and opinions. It links records to evidence and grants. This is not a full security log. Administrative identity events remain in the separate identity audit. Failed HTTP validation attempts are not all persisted. Search covers the latest 200 audit events or latest 100 records per queue. No claim of globally immutable storage or complete history.

## API under /nexus/v1

| Method | Route | Meaning |
| --- | --- | --- |
| GET | /approval-inbox | Latest shadow previews, linked to existing scoped mission detail |
| GET | /evidence | Observer run index with feedback state |
| GET | /evidence/{run} | Registration, policy, grant, run, finding and eligibility |
| POST | /evidence/{run}/review | Exact record_digest and decision agree or disagree |
| GET | /evidence/{run}/export | Signed nexus.observer-evidence.v1 document inside data |
| GET | /governance-audit | Most recent scoped governance records |
| POST | /missions/{id}/shadow-review | Existing preview feedback endpoint with preview digest, revision and idempotency key |

Use the existing session, Origin and CSRF requirements or configured legacy bearer in an unenrolled environment. No new credentials. Control-plane metadata writes are necessary to retain feedback. Shadow mode protects business targets.

## Test evidence

| Scenario | Observed |
| --- | --- |
| Vite build, OpenAPI check, Python lint, patch check | Passed |
| Node and selected Python regression tests | 2 and 49 passed |
| Disposable PostgreSQL | 24 passed, including changed digest, cross-tenant access, invalid action, replay, conflicting review, signature tampering and wrong tenant |
| Migration and restore | 36 tables replayed and compared with forced RLS |
| Managed HTTPS browser | Local test issuer. Independent observer agreement, filtered audit link, signed download, mobile light theme and session revocation passed |
| Fresh simulated preview browser | Contract doubles. Engineer submitted one mission. Reviewer recorded disagreement. Only the shadow-review POST was sent during feedback. Audit showed disagreement |
| Local engine API and Chromium | Patched Workflo and Handrail, synthetic staging. All five proposals were expired and feedback controls were absent. Trace showed Workflo completed and Handrail PROPOSED. Existing mission download verified |
| Offline observer verification | Download verified with the fixture key obtained from the test server. Edited decision rejected in integration testing |

Screenshots are from three separate test databases. inbox, evidence and workflo are native local engine fixtures. fresh and disagree are simulated engine responses. review, feedback, export, mobile and audit are managed test sessions. All data is synthetic even where a managed console presents the read-only shadow label. The five previews cover five missions, not a five-row transaction.

## Verify the bundled sample

From source with dependencies installed, use the command below. The test public key was taken from the test fixture independently of the download. The bundled key is for demonstration only. For operational review obtain the key and expected scope independently. A valid signature attests the signed snapshot, not the current state, absolute truth of an upstream engine or successful deployment.

~~~sh
python -m nexus.assurance ../sample/p4-record.json --public-key 27bdc74c237fb1b4ba6803e7f5a61445746acda04b378095be9eae0ca7521d52 --tenant b491e872-5bbc-43c6-948a-98a0878657cf --binding 2f857f64-8bd3-4089-b51c-f6e5cd1d4f6e --run 28af63b1-dbaf-4f82-92bf-d5c534d9b627
~~~

Expected record digest: 9f84f0146f0fcd8761a9271befdc69f64b5b63719e935b22c35d8f939ab5b091 (SHA-256).

## Reproduction and rollout

Use the P3 prerequisites. Set PG_BIN and CHROME_PATH. Run from source. Local environment was Linux, Node 24, Python 3.12, PostgreSQL 19 and headless Chromium. Native tests require the prepared local engine worktrees, excluded from this archive. Workflo base 9782c2b and Handrail base 1f83128 had local integration changes. A clean checkout of historical pins alone is insufficient. Dependency deprecation warnings were nonfatal.

~~~sh
npm ci
npm run build
npm test
python -m nexus.contracts --check
python -m pytest -q integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py
python integration/run_pg.py --nexus
python integration/run_pg.py --identity-browser
python integration/run_pg.py --review-browser
python integration/run_pg.py "$PWD/integration/test_engines.py"
python integration/run_pg.py --browser
~~~

Apply migrations in order through 013 as migration owner in a transaction, then deploy matching API and console only to a qualified pilot environment. Roll back by draining new requests and restoring matching P3 services together. Retain the additive review table and audit data. No production enablement. Outstanding work includes reviewer sign-off, production key custody and revocation, complete audit retention and pagination, multi-host and cross-browser qualification, live identity, fresh partner preview verification and hardware Gate B.
