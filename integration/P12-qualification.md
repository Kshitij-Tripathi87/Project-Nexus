# P12 | Shadow assurance | 31 December 2026

Local staging only. Independent customer defect QA and external deployment qualification remain blocked. Production NO-GO.

## Revisions and ownership

Stacked on Nexus #15 at 16dd5277827b67b3f00206c8733ca8cff95541312a62fd8fd3eeb29c191cf608. Nexus owns adapters, verification and the console. Handrail owns policy, preview and Edge. Workflo owns inspection. No upstream changes or Nexus schema changes.

* Handrail ca81267af969ab20611574dafdcded217d86acc0d9ac0b94820610f408862834 is a staging branch after #28. Build from a clean worktree. The previous integration patch is not applied here. All fourteen SQLite control-plane migrations run in disposable storage. The target reopens read-only after seeding. Only the staging environment exists, with writes disabled and Edge in shadow mode. Only a fixed single-record action is allowed through the loopback bridge.
* Workflo 9782c2bd62de38c40d6e1b94506ea85b807cd2df is the P11 package and CI pin. The app and upstream test file come from Git objects, independent of the legacy patched development files. Workflo runs its admission inspector against local PostgreSQL. No model or untrusted code execution.
* The native run reviews five synthetic support-tier changes. One dispatch preview and five record previews cover five customers. Feedback does not grant authorization. The script fails on target changes, non-preview tasks, missing records, signature mismatches or elevated authority.

## What the evidence means

The signed suite covers five Workflo tests and the previously dropped inspection revision. Admit two runs with different commit identifiers, then read both inspections back newest first. Require exact run, mission, revision, completed state and digest through the Nexus parser. The second identifier is the parent commit. No second package is executed. The offline verifier checks the inspected run and source against the signed graph. This is a regression for inspection identity. No paid-account routing implementation was present in the pinned app. Do not configure a qualifying QA plan for this suite.

A separate ephemeral Python process holds the observer signing key. It checks the package before and after a loopback health read, rejects symlinks and signs the observation without receiving a builder key or expected artifact digest. The same host controls the process, file path, service and public key distribution. This does not prove loaded code identity, independent custody or a remote deployment. The local digest covers the packaged Python files only.

GitHub Actions run 52728410413 is live CI evidence. Discovery looks for a deployment at the pinned revision. Its unsigned lookup result cannot qualify a deployment. The provider path requires matching build and healthy runtime, valid status identity, build before or at rollout success and observation at or after success. No deployment was created. Positive external status has contract coverage only. Require a separately administered observer, pinned App and environment and actual deployment receipt before relying on this path.

## Reproduction

Use the disposable Linux setup from P10 with Node 24, pnpm 11.24.0, Git, Chromium, PostgreSQL and the Python dependencies. Keep the existing .engines/workflo checkout and legacy Handrail folder. Use a new .engines/handrail-p12 folder. Preserve earlier p12-* outputs separately. No cloud credentials required. Use normal Python assertions and allow read-only public GitHub API access.

```sh
git clone --branch fix/day2-aws-staging https://github.com/Kshitij-Tripathi87/Handrail.git .engines/handrail-p12
(
  cd .engines/handrail-p12
  git switch --detach ca81267af969ab20611574dafdcded217d86acc0d9ac0b94820610f408862834
  pnpm install --frozen-lockfile --ignore-scripts
  pnpm --filter @handrail/control-plane-api... --filter @handrail/edge-gateway-core... -r build
)
npm ci --ignore-scripts
npm run build
export PG_BIN="$(pg_config --bindir)"
export CHROME_PATH="$(command -v chromium)"
.venv/bin/python integration/run_pg.py --joined
.venv/bin/python -m integration.verify_joined .engines
```

Use a fresh output folder for offline checks. Verify public keys and identity separately before trusting any archive. Do not combine outputs from different runs. The browser uses a reviewer bearer session after authenticated API setup. Separate regression checks use fixtures. They include two Node tests, 63 selected Python checks (dispatch, P1, observation, audit, assessment), 44 PostgreSQL checks, migration replay and logical restore of 42 tables. Hosted CI does not run --joined.

Rollback by draining local preview work and restoring the P11 API, console and P11 engine layout together. Keep the P12 verifier for archived reports. No live repair, deployment or inference permission changes.
