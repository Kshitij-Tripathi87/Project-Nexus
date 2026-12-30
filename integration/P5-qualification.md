# P5 · Delivery evidence and incident graphs

30 December 2026 · Shadow pilot · Production NO-GO

This branch stacks P2–P5 on PR #7 at b7d03b1. The P2, P3 and P4 reports describe earlier local snapshots. The separate Windows P1 commit f34b7d3 was unavailable. Keep existing identity and review gates in force.

## Operator walkthrough

1. Apply the additive 014 migration with the existing Nexus migrator. Configure the optional github object on the active deployment or managed site. For a public GitHub Actions read the example below uses the Nexus repository. Check numeric IDs before use.
2. Open Environment registry to confirm the selected project, environment, source pins and key availability. This is a read-only projection of one active binding. There is no environment provisioning or organization-wide discovery.
3. As an engineer open GitHub & CI, select a mission, then Check revision. Enter a full commit SHA and GitHub Actions run ID. Supply a same-repository PR number to check its current head as well. The check is on demand. GitHub receives GET requests only. Nexus stores a tenant-scoped observation and exposes it in Governance audit.
4. Open Deployment assurance. A passed workflow without a signed build stays blocked. Upload separate build and runtime JSON evidence with a fresh check to compare digests. Check history is point-in-time. Refresh the incident graph to re-evaluate expiry and plan changes.
5. Open Incident graph directly or from P4 Evidence intelligence. Follow an observer run back to its evidence. Export the signed JSON for offline review. The graph links observations by mission. This alone does not prove Workflo inspected the linked commit. Missing observations remain missing. There is no authorization or release path from this screen.

```json
{"github":{"repository":"Kshitij-Tripathi87/Project-Nexus","repository_id":1512881290,"workflow_id":471124616}}
```

For private access set token_env inside github to the name of a dedicated environment variable such as NEXUS_GITHUB_STAGE_TOKEN. Restrict the credential to read access for repository contents, Actions and pull requests. Never copy the value to a browser, config file or evidence. Only use an explicitly trusted NEXUS_GITHUB_PROXY if necessary. For assurance configure builder and observer with distinct Ed25519 public keys in lowercase hex. Store private keys outside Nexus. Removing github disables new checks. Preserve the table and audit history during rollback.

## Interface and trust limits

Under /nexus/v1 use GET /environments, GET /deployments (latest 100), GET /missions/{id}/incident-graph and POST /missions/{id}/delivery. Use the existing authenticated session and request protections. POST requires an engineer, UUID Idempotency-Key, source_sha, run_id and mission_version. pull_number, build and runtime are optional. Reuse a key only for identical retries. On 409 reload the mission. On 502 leave provenance unconfirmed. On 422 correct the input or signatures. No silent replacement of missing proof.

Start with a proof-free check. Both independent issuers must verify the returned context against their own source, run attempt, scope, mission and plan before signing. Each signs the canonical UTF-8 encoding from nexus.canonical.encode of the merged context and these fields (excluding signature). Return only the fields and hex signature as the proof JSON.

- subject is build or runtime. digest is sha256: followed by 64 lowercase hex characters. timestamp is integer Unix seconds.
- Build includes deployment and healthy as null. Runtime supplies a deployment identifier and boolean healthy.
- A match requires passed CI, valid signatures, equal digests, a deployment ID and positive health. Runtime must follow or coincide with build and be at most 300 seconds old. Future observations are rejected.
- Verify the graph against a separately trusted Nexus key. Remove signature, verify the Ed25519 signature over canonical remaining JSON and compare nexus.canonical.digest(record) with record_digest. Inspect issued_at and mission version. Exports omit mission free text and include up to 50 consumed runs. A historical signature cannot establish current state.

## Local verification

Use the pinned dependencies and engine preparation in integration/README.md. Set PG_BIN and CHROME_PATH for disposable PostgreSQL and Chromium. Run browser suites sequentially because they share screenshot names.

```sh
npm test
npm run build
python -m nexus.contracts --check
python -m pytest -q integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py
python integration/run_pg.py --nexus
python integration/run_pg.py "$PWD/integration/test_engines.py"
python integration/run_pg.py --browser
python integration/run_pg.py --review-browser
python integration/run_pg.py --identity-browser
NEXUS_TEST_PUBLIC_GITHUB=1 python integration/run_pg.py --identity-browser
```

The public browser test reads PR #7, revision b7d03b1 and run 52707839468. A changed PR head or deleted run requires a newly reviewed fixture. This is a provider input, separate from checks on this branch. Managed sign-in uses loopback HTTPS and a test issuer. Signed match and mismatch use disposable keys and synthetic observations. Local Workflo and Handrail use the pinned pilot harness and staging fixtures. No customer deployment was exercised.

Production remains blocked pending trusted build and runtime issuers, key custody and rotation, independent workflow and artifact provenance review, real identity and revocation testing, isolation qualification and security review. This increment does not add webhook ingestion, job-level checks, automatic deployment polling, live repair, external inference or autonomous execution.
