# P10 · Authenticated shadow incident · 31 December 2026

Local staging acceptance passed. Production NO-GO. Base is P9 at 27081fda7c0d963ab5f19125d6dbad840419cfafefeabf3d9c8477737931cacc.

## What the run demonstrates

Mission `8b72f4f9-9067-4955-bec7-24c9ee040509` used disposable PostgreSQL and separate bearer identities. Anonymous reads failed with 401. A reader could not create the mission and the engineer could not submit reviewer feedback (403). Provisioning and plan acceptance use authenticated APIs. The browser enters as reviewer and follows the same mission through the console.

* Workflo ran its FastAPI control plane over loopback from the Git tree of `9782c2bd62de38c40d6e1b94506ea85b807cd2df` with lifespan disabled. Nexus inspected a real admitted run using admission consistency. It checked the inspection ID, run ID, source and native evidence file digest. The readback now preserves the revision and dispatch rejects a missing or mismatched revision. Historical rows may lack that field.
* GitHub returned successful [Actions run 52728410413](https://github.com/Kshitij-Tripathi87/workflo/actions/runs/52728410413). The delivery adapter read GitHub again. A manifest of the packaged control-plane app matched a second measurement of its served files after health readback, `sha256:575f3fc51988703c2ce934e3bf37109b78bcf9f89591d1bc483c86dd23912790`. Builder and observer signed separately inside one harness. The reviewed candidate is the same revision. This proves a local package match only. It does not establish an OCI build from CI, a customer deployment, independent key custody or a bug fix.
* Handrail runs from the integration baseline at `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa` with the existing integration patch. Its native Fastify service and Edge communicate over HTTP with a staging-only policy and write-disabled scope. After seeding, the SQLite target is reopened read-only with query_only. One dispatch preview and five separately provisioned native record previews cover five synthetic targets. The latter are linked by the engineer to the mission. Six proposals do not represent six customers.
* Chromium opened all five records and submitted five Agree responses. The signed graph and journal agree. The target remained byte-for-value unchanged across all five rows and no non-preview work was queued. Feedback grants no authority. Independent QA is unproven. Substituting the observer key or repository ID failed verification.

## Reproduction

Use a disposable Linux host with Git, Python dependencies, Node 24, Chromium, PostgreSQL binaries, a non-root database user and the engine layouts and dependencies in integration/setup.ps1. Keep the pinned Git objects under .engines. Set PG_BIN to the PostgreSQL bin directory and CHROME_PATH to the browser executable. Use a trusted CA bundle and only configure NEXUS_GITHUB_PROXY when needed. Allow HTTPS to the public GitHub API. Use no customer secrets or data. Keep Python assertions enabled. Archive previous .engines/p10-* results before rerunning.

```sh
npm ci
npm test
npm run build
.venv/bin/python -m nexus.contracts --check
.venv/bin/python integration/run_pg.py --joined
.venv/bin/python -m integration.verify_joined .engines
```

A missing run, unavailable provider or mismatched observation fails acceptance. The browser checks desktop tabs, record navigation, evidence copying and narrow layout. The offline command checks historical consistency against the supplied context. Compare the signing and provider pins with a separately trusted source before relying on any export. The PNG files are illustrations of this run and are outside the signatures.

## Regression and recovery

Separate checks included 2 Node tests, 50 selected Python checks (dispatch, P1, observe and audit), 43 PostgreSQL checks via --nexus, migration replay and logical restore of 42 tables. Managed identity and simulated drift tests use fixtures and do not qualify real SSO. The joined command runs separately from routine CI. A separate legacy --browser run timed out waiting for engine observations after a concurrent database update. It passed on a fresh rerun. Root cause remains open. A fixed test clock previously expired previews, so this run uses a dedicated wall-clock service. A narrow provider timeout was increased within a bounded deadline. Browser checks caught a changing accessible tab name and oversized navigation tabs before the final run.

Rollback by restoring the P9 console and API together after draining shadow work. No schema change. Retain signed records and do not replay proposals. Require managed identity, independent regression evidence, a separately operated deployment observer, external review and Gate B before reconsidering release. Customer writes, autonomous execution and external inference remain disabled.
