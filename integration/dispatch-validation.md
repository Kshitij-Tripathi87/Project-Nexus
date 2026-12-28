# Signed shadow dispatch and mission console

This PR connects the same-origin mission console to the scoped PostgreSQL API. It adds offline-verifiable redacted snapshots, audited issuance and signed worker permissions. See [console evidence](integration/console-validation.md) for the first commit and [upgrade instructions](nexus/README.md#shadow-dispatch-upgrade) for the required configuration change.

## Scope

This implements part of NX-301 and NX-302 for the Nexus shadow worker only. Workflo already owns its agent registry and attempt grants in workflo_schema.contracts.agentic. The Nexus grant cannot authorize Workflo sandbox tools or Handrail business actions. No engine source checkout or customer data is included.

## Local validation

- Python regression suite with test_audit.py and test_dispatch.py added to the integration README command passed 96 tests. Ruff, the two Node tests and both web builds passed.
- The pinned engine test recorded ten signed Nexus events. Concurrent reservations yielded one winner. A stale lease and out-of-order call were rejected. Rotating the reviewer session after the fourth reservation prevented observation commit and required review. The fixture asserted no Handrail target changes or non-preview outbox tasks.
- Chromium exercised authorization, revisions, stale acceptance, four call reservations, signed download, service outage, cancellation, mobile width and logout. The CLI verified synthetic mission d8588460-2c41-42b0-bdc2-8a4b2bc50366 version 9 with manifest digest sha256:5789bbf48a5addf389bffaad3c6082b2c76d8edb21197f42391f661dedf00fed. The engineering verdict remained unverified.
- The standalone PostgreSQL test passed locally with simulated engine responses. Run `python integration/run_pg.py --nexus` with PG_BIN configured. The CI workflow uses this variant without engine credentials. Both native-fixture and standalone runs replayed migrations and restored all 16 tables.

## Release limits

The pilot uses disposable targets and a substituted Workflo sandbox executor. Outstanding gates include general agent execution, model and memory governance, production identity and key management, independent QA and deployment attestations, the five-record approval and reconciliation run, production isolation and recovery drills. This PR does not enable customer writes or production deployment.
