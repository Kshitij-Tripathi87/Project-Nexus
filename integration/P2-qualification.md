# Nexus P2 · Local shadow qualification

30 December 2026 | Project Nexus | Local engineering preview | Production NO-GO

Base PR #7 at b7d03b14b5482f4b7b4fd31d8f36464d60d323dbbffa88485f1a2920ec329b33.
The reported Windows-only P1 f34b7d3 was unavailable. This extends the shared PR console and uses its workspace shell, sign-in, navigation, roles, themes and request client. Resolve differences in the two console entry points against the P1 branch before merging. Preserve P1 route handling and rerun both journeys on that merged tree. No branch was published or deployed.

## What the operator can prove

1. Sign in as an engineer in a configured non-demo workspace. A reviewer may review a plan but cannot publish a P2 policy. An owner account with only reader mission access cannot author P2 records.
2. Create a mission or select one with an existing observation. For a new mission, an independent reviewer must accept the plan and the existing worker must collect engine observations before engine status will be available.
3. Open Policies & guardrails. Publish an immutable name/version with only the required reads. Simulate customer.write or external.infer to see the system boundary. Simulation has no authorization effect.
4. Open Agent registry. Register an observer against the exact policy ID. Its grants can only narrow that policy. Ownership is the authenticated actor. Revoke permanently or suspend and resume using a revision check.
5. Open Agent runs. Choose the observer, mission and one read. Inspect the policy decision, recorded plan digest, mission version and returned status. The console can also request an inspection for a suspended observer to demonstrate denial.
6. Compare a run with the contemporaneous mission record. Observed means a status was read. Unavailable means there is no stored status. Denied means no mission data was read. A denied request may contain an unverified caller-supplied mission ID. A successful HTTP response records a decision and does not imply permission or business success.

## Contracts and authority

Under /nexus/v1, GET each collection and GET /{id} for detail with up to 100 most recent revisions. Collections and selectors are capped at the latest 100. Search filters loaded records. POST requests use JSON and the existing managed session/CSRF and Origin rules or an authorized legacy bearer in unenrolled environments. Use a fresh UUID Idempotency-Key for each mutation and reuse it only for the same request on retry.

| POST path | Input | Result |
| --- | --- | --- |
| /policies | name, numeric major.minor.patch version, capabilities | Immutable observer policy |
| /policies/{id}/simulate | capability | allowed, shadow_boundary or outside_policy |
| /agents | policy_id, name, version, capabilities | Active observer, revision 1 |
| /agents/{id}/state | expected_revision, state | New owner-controlled revision |
| /agent-runs | agent_id, mission_id, capability | Immutable inspection or denial |

The only sources are mission.read, workflo.read and handrail.preview.read. Runs project the selected state from Nexus PostgreSQL, without invoking either engine. The UI never receives database credentials. Scoped database transactions check the binding and managed membership. Appends serialize per binding, enforce unique names per version and preserve idempotent responses. The runtime receives SELECT and INSERT only on the new forced-RLS table. Unknown fields and unsupported registrations fail validation. This is a local observer policy, separate from Handrail action authorization and existing Workflo dispatch rules.

## Reproduction

Use the repository's dependency constraints and prepared engine worktrees. Set PG_BIN to the PostgreSQL tools directory and CHROME_PATH to Chromium. Use a disposable test environment. The runner creates a temporary loopback-only database with SCRAM, disables Unix sockets and shuts it down after testing. The TypeScript fixture uses the tsx loader directly because this environment blocks the CLI's local IPC pipe.

~~~sh
npm ci
npm run build
npm test
python -m nexus.contracts --check
python -m pytest -q integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py
python integration/run_pg.py --nexus
python integration/run_pg.py --identity-browser
python integration/run_pg.py "$PWD/integration/test_engines.py"
python integration/run_pg.py --browser
~~~

Local Linux, Python 3.12, Node 24, PostgreSQL 19 and headless Chromium. Managed identity used a local test issuer. The two-realm tests use simulated engine responses. The native integration uses the local patched Workflo application and Handrail integration harness with disposable synthetic records. Workflo checkout base 9782c2b, Handrail checkout base 1f83128 with staged snapshot and integration changes. Handrail differs from the historical planning pin. The included repository patches are historical inputs. The engine checkouts and installed dependencies are excluded from the package. Revalidate their source before reproducing the native runs.

## Deployment boundary and rollback

Apply migrations in order through 011 as the dedicated migration owner in a transaction before starting the matching API and console. Verify a disposable logical restore with bindings loaded before governance. To roll back, stop the new API and console, restore the previous binaries together, and retain the additive governance table for audit. Avoid dropping records. No execution worker is added.

Open work includes scoped pagination, explicit policy administration and review separation for broader permissions, signed inclusion of P2 records in evidence exports, retention controls and independent review. The existing signed mission export covers mission evidence only. There is no new executor, model call, customer write, production deployment or KVM qualification. Real IdP testing, broader browser coverage, load and failover testing remain open.

## Observed results

| Check | Result |
| --- | --- |
| Vite build, regenerated OpenAPI and contract comparison | PASS |
| Node | 2 passed |
| Dispatch, P1, observation and audit | 49 passed |
| Disposable PostgreSQL, including managed access and P2 tests | 22 passed |
| HTTPS managed Chromium | 1 passed. Policy simulation denied customer.write. Created an observer, read a pending mission, saw missing evidence, suspended the observer and verified denial. Mobile light mode, drawer and access revocation checked. |
| Local native engine API | 1 passed. P2 trace values compared to both source projections and the approved plan digest. |
| Chromium with local patched engines | 1 passed. Five shadow previews, deployment mismatch, lost response, pagination, scope loss and signed mission download. Engineer then read Workflo completed and Handrail PROPOSED for Browser mission. |
| Migration replay and logical restore | PASS. All 34 tables compared, including forced RLS flags. |
| Independent security sign-off and production release | BLOCKED |

The initial restore failed on a foreign key. The corrected order restores bindings first. Browser testing also caught a mobile sidebar overlap and obsolete navigation selectors. The final tests ran against the corrected build. The runner reported dependency deprecation warnings for pytest-asyncio loop scope and Starlette TestClient. No assertion was skipped to close those warnings.

The screenshots cover separate test databases. The managed journey uses Subscription inspector. The native journey uses Incident inspector. The five-preview regression navigates five synthetic proposals across missions. It does not demonstrate a five-customer atomic repair.
