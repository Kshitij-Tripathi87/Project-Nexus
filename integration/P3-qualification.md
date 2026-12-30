# Nexus P3 · Shadow observation grants

30 December 2026 · Local pilot · Production NO-GO

## What changed

Nexus owns this increment. P3 extends the preserved P2 tree based on Project Nexus PR #7, b7d03b14b5482f4b7b4fd31d8f36464d60d323dbbffa88485f1a2920ec329b33. The unpublished Windows P1 commit f34b7d3 remains unverified. No remote changes or deployments. No changes to either engine.

The registry is a fixed server allowlist. Engineers cannot register arbitrary tools. The three definitions expose a stored mission state, Workflo inspection status or Handrail preview status. P3 does not invoke either engine when consuming a grant. It cannot write a target, call a model, approve a proposal or run code. Existing mission dispatch and Handrail authorization remain separate.

## Operator walkthrough

1. Sign in with an enabled engineer grant. In Policies publish a read policy, then register an observer with a subset of its permissions. Choose a mission with stored observations for the engine path. Missing status produces unavailable, never success.
2. In Capability registry select a read to see its source and field. In Execution grants choose Issue grant. Confirm one agent, mission and capability. The server binds the current versions at issuance. Inspect the resulting plan digest before use.
3. Choose Revoke to close an unused grant, or Use grant and Read status. The latter consumes the grant even for an unavailable status. Issued means unspent and unexpired. A stale plan or suspended agent can still block it.
4. Follow the trace to the exact grant and back. The decision path links the issuing actor via grant details, agent and revision, policy identity, lifecycle times, status and evidence references. Historical P2 runs have no linked grant. A denied run's mission identifier may be unverified. A run digest is an unsigned checksum.
5. Agent runs retains the P2 shortcut. Clicking Run inspection explicitly requests and spends one grant for an active agent. Access to stored run history is governed by workspace permissions. These are observer grants, not independent human approvals.

## API contract

All paths are under /nexus/v1. Use the existing session with CSRF and mutation Origin checks or a permitted legacy engineer bearer. POST JSON. Issue and run require separate Idempotency-Key UUIDs. Retry the exact original request with its original key to recover a response. Check the returned decision and status, not only HTTP 200.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /capabilities | Three versioned read definitions, effect scope, TTL and budget |
| GET | /execution-grants | Last 100 scoped grants |
| GET | /execution-grants/{id} | Current state and immutable bindings |
| POST | /execution-grants | agent_id, mission_id and capability |
| POST | /execution-grants/{id}/revoke | Empty JSON object, issuing engineer only. Repeated revocation is idempotent |
| POST | /agent-runs | Same three fields plus grant_id. An otherwise permitted call lacking a grant is recorded as denied |
| GET | /agent-runs/{id}/trace | Run snapshot, consumed grant if present, and run digest |

Tenant RLS and binding checks scope reads and updates. A transaction serializes governance mutations per binding. The server rechecks role, registration, policy, actor, mission revision and plan digest and closes the grant conditionally against database time. Closure and run insertion commit together. A trigger prohibits subsequent closure changes. No credential is embedded in the grant identifier. A denial need not consume a grant. Failed validation and foreign-object requests can return HTTP errors without creating runs.

## Local verification

| Check | Evidence |
| --- | --- |
| Build and contracts | Vite, Ruff on modified Python modules, generated OpenAPI check and patch application check passed |
| Node and Python | 2 Node tests, 49 selected Python regression tests |
| PostgreSQL | 23 integration tests. Replay and logical restore compared 35 tables including forced RLS flags |
| Managed Chromium | Local test issuer, synthetic workspace. Issue, revoke, consume, return to grant, suspend, denied trace, mobile navigation, access revocation |
| Native engine API | Local patched engines. Compared both status values and plan digest against mission projection |
| Native Chromium | Five synthetic previews, deployment mismatch, lost response, paging, scope loss and signed mission export. Workflo completed and Handrail PROPOSED traced to separate grants for Browser mission |
| Negative paths | Missing, foreign, revoked, spent, expired, wrong actor, wrong capability, changed registration and changed plan. Two overlapping requests yielded one permitted read. The managed fixture uses a one-connection pool. Multi-host contention remains unqualified |

The expiry test seeds a 301-second-old grant in a disposable database. No wall-clock wait was used. Managed and native screenshots use different synthetic databases. The five previews span separate missions. No customer repair was attempted. The existing signed export covers the mission, not P3 grant and trace records.

## Run and rollback

Use an isolated copy of P2 and check the included patch with git apply --check before applying. The ZIP source already includes P3. Use the repository constraints, PG_BIN and CHROME_PATH. Local environment used PostgreSQL 19, Node 24, Python 3.12 and headless Chromium. Run after installing dependencies and preparing test fixtures as in P2.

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

Native tests used the existing local patched Workflo base 9782c2b and Handrail base 1f83128 with a staged snapshot. Historical pins alone do not reproduce those worktrees. Engine directories and installed dependencies are excluded. Non-fatal dependency deprecation warnings were observed.

Drain older API versions before migration. Run ordered migrations through 012 as the migration owner in a transaction. Install matching API and console together. P2 clients without grants cannot obtain new observation results under P3. On rollback disable observer routes and drain requests first. Preserve the additive table and audit history. Do not expose P2 inspection endpoints as a fallback around grants.

Pending work includes independent review, hardware Gate B, live enterprise identity, signed trace export, retention, paging beyond the latest 100, broader browser testing and multi-host load and recovery qualification. Production execution, customer writes and external inference remain closed.
