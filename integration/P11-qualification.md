# P11 assurance and mission snapshots | 31 December 2026

**Local staging PASS. Independent defect QA and deployment qualification BLOCKED. Production NO-GO.**

Nexus owns evidence intake, assessment, console and snapshot reads. This change stacks on PR #14 at 55e66b4b8b0b609892eeefd64c1383478ea68f8fded087001fa4d2473642aeb8. Workflo 9782c2bd62de38c40d6e1b94506ea85b807cd2df and Handrail 6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa use the [P10 staging setup](P10-qualification.md), including Handrail's integration patch. No engine changes or schema migration. Roll back the API and console together to P10 and remove optional pins. Preserve signed exports and refresh evidence after configuration changes.

## Acceptance and limits

* Mission b70b8e65-b085-4a99-8cdf-a6d95433a658 ran on Windows with disposable PostgreSQL, native loopback services, separate engineer and reviewer credentials, Edge Chromium and [live Actions evidence](https://github.com/Kshitij-Tripathi87/workflo/actions/runs/52728410413). The served Python package matched the build manifest 575f3fc51988703c2ce934e3bf37109b78bcf9f89591d1bc483c86dd23912790. Six native staging previews, five agreements, five unchanged synthetic rows, zero non-preview tasks. Feedback cannot authorize execution.
* Five pinned Workflo mission tests passed against that package, each in a fresh process to isolate login limits. They cover admission, replay, scope, activity and tenant permissions. They do not establish a fix for priority routing. The same harness controls separate temporary keys. Independent custody, a defect-specific regression and external review remain required.
* Site operators can pin github.qa_key and qa_suite together and qualify a specific qa_plan_digest. Only pin that plan after independently reviewing suite coverage. The signed nexus.regression.v1 report binds mission scope, revision, workflow attempt, plan, artifact, suite, report digest and result. Staging omitted the qualifying plan pin. Missing or stale evidence cannot grant execution.
* GitHub returned no Workflo deployments. With deployment_environment and deployment_app_id pinned, a supplied deployment_id triggers read-only deployment and latest status checks against the signed runtime identity. The positive provider path has contract coverage only. A successful external rollout and independent runtime measurement remain unverified. No deployment was created.
* Repeatable-read detail and graph reads now use the existing snapshot without requesting a conflicting mission row lock. Mutation locks remain. The PostgreSQL regression commits a concurrent change after snapshot creation. The legacy browser regression passed. This addresses a reproducible conflict path. Other causes of the historical timeout remain possible.

## Commands and results

Use the P10 prerequisites. Preserve previous p10-* files and p11-workflo.json before rerunning. The archived public keys require trusted distribution for independent use.

    npm test                                  # 2 passed
    npm run build                             # passed
    python -m nexus.contracts --check         # passed
    python -m pytest -q integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py integration/test_assessment.py
    # 63 passed including wrong issuer, attempt, binding, status, chronology and environment
    python integration/run_pg.py --nexus      # 44 passed, simulated control-plane tests
    python integration/run_pg.py --browser    # legacy fixture regression passed
    python integration/run_pg.py --joined     # native journey passed, migration replay and 42-table restore passed
    python -m integration.verify_joined .engines
    # signed graph and journal agreed, execution_allowed false, QA unproven

Changing one byte of report content by appending a space to a copy failed offline verification. Ruff passed on changed Python files. SHA-256 values for the local run follow.

    2b9e4b2899354417b8f9212605ac9522c987449c1f7696c45c716fa507ab137a  p11-workflo.json
    8bc6deb7d47a064a3c053dc988bec74753ba8cb514a79574ec2351977dbf6484  p10-graph.json
    09a3d293aca440fcd1dce0ba9a2f381868fc626e5cb09f8fd32020ffc603c45d  p10-journal.json
