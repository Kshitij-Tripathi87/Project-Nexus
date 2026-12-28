# Project Nexus engine integration · 27 December 2026

## P1 integration

The [P1 guide](../nexus/README.md) describes the authenticated API, queue worker and shadow profile added after the original baseline. The current cross-engine test also submits one Workflo inspection and one Handrail shadow proposal. The test relay permits synthetic staging preview requests only. The original P0 results below are historical.

## Observer baseline

[Nexus observer](../nexus/observe.py) is a private, read-only Python module and CLI. It queries Workflo's authenticated mission detail and Handrail's authenticated proposal detail using separate identities. It validates IDs, scopes, supported types and states, then emits one versioned, allowlisted observation. A failed read produces no partial result. Neither engine's database is accessed by the observer. Responses omit parameters, target data, approval artifacts and agent reports.

The [captured result](observation.sample.json) is from disposable fixtures. The Workflo mission completed an admission consistency check. Handrail Edge computed a one-row shadow preview. The integration asserted that no apply task was queued, the synthetic customer tier and version stayed unchanged and the parent Workflo run was unchanged. The digest comes from a development evidence artifact. This does not establish deployment, QA, authorization or repair success. The verdict stays unverified.

The test pairs records explicitly. The two engines have no common authenticated mission identifier yet. The observer checks the supplied mapping, and cannot establish that the records belong together independently. Keep it operator-only. The [internal coordinator](../nexus/README.md) persists operator-provisioned bindings and queues observation and shadow jobs. Trusted service provisioning and independent verification remain prerequisites for consequential actions. No frontend ownership or deployment decision is implied. The SQLite prototype is isolated.

## Reproduce on Windows

Tested with PowerShell 7, Python 3.12, uv, Node 26, pnpm 11.24, Git 2.56 and PostgreSQL 18.4. Use Git with SHA-256 repository support and access to both GitHub repositories. Run from the Nexus root. The setup script checks revisions, applies the local patch files on clean pinned checkouts or checks an existing diff against those files, installs constrained Python dependencies and builds the frozen Handrail workspace under ignored directories. The existing local checkouts can be reused. Set PG_BIN to the directory containing initdb, postgres and pg_ctl. No running database or shared credentials are needed.

```powershell
./integration/setup.ps1
# PG_BIN is optional on this machine. The ignored .engines/pg-bin.txt stores the local path.
if (Get-Command postgres.exe -ErrorAction SilentlyContinue) {
    $env:PG_BIN = Split-Path (Get-Command postgres.exe).Source
}
.venv/Scripts/python.exe integration/run_pg.py "../../../../integration/test_engines.py" -s
.venv/Scripts/python.exe integration/run_pg.py --handrail
.venv/Scripts/python.exe integration/run_pg.py tests/test_runner_control.py tests/test_agent_missions.py
.venv/Scripts/python.exe -m pytest -q --import-mode=importlib --tb=short integration/test_p1.py integration/test_observe.py integration/test_qa.py .engines/workflo/packages/workflo-schema/tests/test_dispatch_completion.py .engines/workflo/apps/worker-engine/tests/test_executor.py .engines/workflo/worker/tests/test_lease_session.py .engines/workflo/worker/tests/test_pytest_handler.py
pnpm.cmd --dir .engines/handrail/tests exec vitest run pilot-shadow/pilot-shadow.test.ts integration agent-evals/evals.test.ts
pnpm.cmd --dir .engines/handrail -r typecheck
pnpm.cmd --dir .engines/handrail -r lint
ruff check nexus integration
```

The PostgreSQL runner creates a temporary password-protected loopback cluster per invocation, then stops and removes it. Workflo's schema is bootstrapped twice with an owner role. The API uses a restricted runtime role. Pytest paths in that runner resolve from Workflo apps/control-plane. The test uses real ASGI routes and the upstream workspace fixtures, including the substituted sandbox executor. The Handrail fixture uses its own disposable SQLite stores, Edge implementation and Fastify routes. The relay exposes the health route, authenticated reads for test proposals and a fixture-restricted shadow POST. No production data, KVM guest, model, deployment or customer write is involved. The separate Handrail PostgreSQL tests use disposable databases.

## Read existing engine records

Use a trusted process with separate WORKFLO_ORIGIN and HANDRAIL_ORIGIN values (HTTPS origins or HTTP on 127.0.0.1 for development), WORKFLO_TOKEN with workspace identity and project read access, and HANDRAIL_TOKEN with read scope. Provide credentials via the process environment, never the binding file. Supply a trusted JSON file with seven UUID strings named org, project, run, mission, tenant, environment and proposal, in that order of ownership (first four Workflo, last three Handrail).

```powershell
Get-Content -Raw binding.json | .venv/Scripts/python.exe -m nexus.observe
```

Only admission_consistency_v1 and shadow customer.set_support_tier v1 are supported. The standalone observer does not create records. The test IDs in the sample expire with the fixtures.

## NX-000 and P0 baseline

GitHub main and open PR snapshot from the authenticated CLI. Workflo main was 9782c2bd62de38c40d6e1b94506ea85b807cd2df. The latest four returned runs were successful and no PRs were open. Handrail main was 6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa. Main CI run 51987759137 succeeded. Open heads were #18 e08e1e98953c8ad51a5298458bd3cd0b5c1f4e6018c7c38caa70f388529a306e and #19 8ffb4117ec2ae89f4d0e54073513c2c2743541099a8ad19b20ede5589e4b358e. Neither PR was included. The isolated Handrail checkout reports a CRLF-only difference in starter/001_init.sql. Local modifications are confined to the isolated copies. [Workflo patch](workflo.patch) and [Handrail patch](handrail.patch) preserve the diffs against the pinned upstream revisions. No branches or pull requests were changed.

## P0 local regression results

| Check | Result |
| --- | --- |
| Handrail frozen install, build, typecheck and lint | Passed |
| Handrail integration, shadow and evaluation tests | 24 passed |
| Handrail PostgreSQL concurrency and read-only target | 12 passed with PostgreSQL 18.4 |
| Workflo dashboard-independent runner and mission APIs plus the cross-engine test | 30 passed, including all 8 mission cases. The extended cross-engine case was rerun separately and is counted once |
| Nexus observer, QA, Workflo completion contracts, executor, lease session and handler | 61 passed |
| Ruff on Nexus and integration Python | Passed |

The 127 tests are selected suites. Vitest, pytest and the disposable PostgreSQL checks completed successfully. Pytest reported a FastAPI test client deprecation and a collection warning for the imported TestCaseResult model. The upstream CI results above refer to unpatched revisions.

### Evidence and scope

* **Windows evidence storage.** Both retry cases initially failed on a Unix mode check. Workflo now creates the unpublished temporary file with a protected Windows DACL containing only the process user. Both retry paths inspect that ACL after atomic publication. Unix keeps mkstemp and the original permission check. Windows requires pywin32. The Unix path was not rerun locally.
* **NX-101.** The proposal service checks current lease ID, token, epoch, expiry, environment, proposal and task. Receipt presence cannot authorize a transition. SQLite and PostgreSQL require a matching leased row in the proposal transaction, with the authenticated Edge owner checked on the HTTP path. Regression coverage includes a receipt on stale completion, omitted token, wrong generation, expired lease, replay, reassignment and a different Edge identity. This requires the Handrail schema containing lease tokens and execution attempts. The lifecycle matrix runs on SQLite. PostgreSQL has its separate native concurrency suite.
* **NX-102.** The shadow suite exercises policy, Edge preview, blocked live requests, approve, apply and undo, and verifies no change in target tier or version and no non-preview dispatch. PostgreSQL tests separately exercise the read-only target.
* **NX-103.** [QA intake](../nexus/qa.py) checks the Workflo report and Completion against an independent host record. [Tests](test_qa.py) cover missing, malformed, truncated, empty and zero-test inputs, stale time, wrong attempt, exit disagreement, a guest record without host confirmation, incomplete upload and unconfirmed teardown. This is a local eligibility check. No production host record producer is connected. The observer never authorizes a pass from a guest report.
* **NX-104.** [Runner and teardown review](runner-review.md) maps Workflo G0 through G14. No duplicate host was introduced.

**Open qualification.** Independent review, Linux Firecracker/KVM checks, host record authenticity and transport, full upstream and PostgreSQL 16 parity suites, the F-01 through F-14 reconciliation and release sign-off are outstanding. No production deployment or live execution has been authorized by these results.
