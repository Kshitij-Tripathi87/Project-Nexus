# P30 — security and retrieval regression qualification
**Date:** 2027-01-02 (IST). **Production: NO-GO.** Research-only shadow mode; no customer access, target writes, external inference or autonomous execution.

## Baselines and ownership
- Nexus parent: `fff396da37a44c411086976e21773ab75bd380858adae876319ce588476e67ba` (P29).
- Workflo P30: `2b96dcd6a849dd86e36520f411be565f20db5708`, tree `adae8842fbd8762c0f0a045466acfdf49756c22f`; PR #192. Workflo owns repository context assembly and editable-anchor validation.
- Handrail checkout: `16784bee3a810cf1fcac9f4c05e0ba7a49ecfcaecbcdc1dc6f55e878aacc8c1e`. No Handrail source changes in P30.
- Nexus owns QA receipt validation and mission/evidence orchestration. Neither engine receives additional authority.

## What changed
P29's compressed statement retrieval regressed changed-line coverage. P30 combines AST anchors, lexical/semantic ranking and dependency context with deterministic non-overlapping windows and bounded source reads (1000 lines, 96000 bytes, 48 windows, 160 lines/window). This is read-only context; it cannot authorize editing. Index and anchor validation reject malformed metadata, paths, hashes and cross-file substitutions. Existing model and patch defaults are unchanged.

The QA gate requires canonical public key encoding, separate keys for release, proposal, static QA and runtime QA roles, shadow-only static audit and timezone-aware verification. Cryptographic signatures alone cannot prove distinct human custody or a real runtime. New negative tests use real Ed25519 signatures over synthetic receipt inputs, not claims of hardware execution.

## Known-case diagnostic (not blind)
Replayed the twenty frozen P29 inputs from original Git objects, verified each snapshot digest, committed source-window metadata and then scored against already-known references. References were not supplied to the context assembler. No model inference or historical repository tests ran. The cohort was previously studied; these data must not be treated as independent generalization or repair accuracy evidence.

| Metric | P28 paired | P29 | P30 |
|---|---:|---:|---:|
| Correct top file | 10/20 | 11/20 | 11/20 |
| Correct retrieved file | 17/20 | 17/20 | 17/20 |
| Complete changed-line coverage | 7/20 | 0/20 | 12/20 |
| Mean source line budget consumed | 528.65 | 52.65 | 718.75 |

P28/P29 source-line metrics count span sizes (overlap possible); P30 counts unique lines. P30 pays a higher context cost and misses eight complete changed-line sets. This is not a measured model improvement. P29's zero exact fixes remain the last repair-accuracy result.

Evidence: [context.jsonl](evidence/context.jsonl), SHA-256 `76c72bf1af205c3049efcbb0d62cc2fece74f3152e999ee91cd26f7e4518998d`; [grades.jsonl](evidence/grades.jsonl), SHA-256 `2dc270052c6ffe99918b3128adade67d5a89a897946d2cf7e922a19046bacdc1`.

## Local qualification
- 116 Nexus selected Python regression and adversarial checks; 8 synthetic support-tier tests; contract check.
- Full Workflo worker suite: 230 passed, 10 failed, 3 skipped. All ten failures reproduced on unchanged P29: AF_UNIX socket creation blocked by the execution environment. Three skips remain skips. No tests weakened. Focused Workflo preservation suite: 37 passed.
- Real disposable PostgreSQL 16.16: 48 passed, 1 skipped, including schema replay and logical restore of all 42 tables. Engine responses in this integration suite are simulated, not live external engines.
- Handrail frozen dependency installation, recursive build and typecheck succeeded. The optional full security suite encountered existing-checkout timeouts; not a clean security qualification.
- Browser qualification initially blocked: installed Chromium wrapper points to a missing binary.
- No real KVM hardware run; no independent operational key custody; no live inference or real customer data. Existing shadow restrictions preserved.

## Reproduce in a dedicated developer environment
Use a non-root shell, clone the repositories into a private development directory, checkout the exact revisions above (Nexus: P30 PR revision), and do not give this environment customer credentials. Use full Git history for historical replay; do not execute historical repository code on the host.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r nexus/integration/constraints.txt
(cd nexus && npm ci --ignore-scripts)
export WORKFLO_ROOT="$PWD/workflo"
(cd nexus && bash integration/p30/verify.sh)
```

For the optional isolated PostgreSQL and identity browser checks, install a disposable local PostgreSQL 16 server and Chromium, set PG_BIN to the local bin directory, CHROME_PATH to the actual binary and NEXUS_TEST_LOCAL_DB=1. Review the local harness first; do not point it at customer services. The identity test uses a local identity fixture, not enterprise SAML/SCIM. The virtual environment is a dependency boundary, not a security sandbox; never use it to run untrusted code. Dependency snapshot used Node 24.24.0, pnpm 11.25.0 and Python 3.12.

## Release gates and next implementation
1. Repeat the complete worker suite on an approved Linux host permitting required sockets; preserve all current failure names and skips until individually closed.
2. Validate real Firecracker/Jailer execution on approved KVM hardware, including cancellation, timeout, cleanup, credentials and resource isolation. Gate B stays blocked.
3. Run P30 context selection against a fresh sequestered cohort with a configured locally approved model, comparing fixed context budgets and reporting all 20 outcomes including blocked runs. No external inference until customer policy permits it.
4. Only after Gate B, run candidate and baseline behavioral QA in separate isolated workers; enforce independent signing custody. Reject substituted/stale artifacts.
5. Rehearse an authenticated mission with live scoped Workflo, Handrail shadow previews and qualified deployment evidence. Keep all five target records unchanged. Repeat with expiration and lost response.
6. Review tenant isolation and enterprise identity, threat model, dependency and operational security independently before a customer-data pilot. No production readiness claim.

### Shadow journal and operator qualification follow-up

This change follows Nexus `3bac4ec`. The offline verifier now checks that every journal action agrees with its outcome. Initial attach and subsequent refresh identify the proposing actor. Review feedback and stale review attempts preserve the preview and proposer and require a different actor. Five correctly signed but inconsistent example journals initially passed verification. All five now raise a history error. Both valid feedback outcomes and both stale-review outcomes retain coverage.

From an activated virtual environment, run `npm run test:identity` with PG_BIN and CHROME_PATH set to local development binaries. All eight existing npm commands that launch Python now resolve the active environment, with a repository .venv fallback. Qualification ran on Linux. Windows execution is pending.

- Two complete authenticated fixture browser runs passed in 75.42 and 73.99 seconds under the existing 110-second limit. Each covered five feedback decisions, stale C, individual refresh, exported journal verification, session revocation, and logout. The second used the updated npm entry point and verifier.
- Full Handrail security suite at 16784be with real PostgreSQL 16.16, one worker and unchanged test and hook deadlines: **79 passed**. All 21 files passed. This covers ten tenants sharing four pooled connections. Parallel capacity remains unqualified.
- The Workflo P30 CI log records **240 passed, 3 skipped** for worker/tests. Local AF_UNIX binding remains restricted. CI run 53188136020, job 164707049152.
- Real Nexus PostgreSQL regression: **49 passed** after installing the pinned Workflo schema in the active virtual environment. The child test process imports the installed package to exercise signed receipt scope, replay rejection and QA storage. Schema replay and logical restore passed for 42 tables. For a local database run, install it with `python -m pip install --no-deps "$WORKFLO_ROOT/packages/workflo-schema"`.
- Native component rehearsal: Workflo's pinned probe ran the original active-Pro case (one failure, seven controls passed) and candidate (eight passed). The fixed artifact served on loopback. The pinned Handrail staging adapter issued six native previews including the dispatch check. Five distinct customer previews matched the affected set, all target rows were unchanged, and the outbox contained zero non-preview tasks.
- Browser flow uses the existing identity and engine fixtures. The native rehearsal uses actual Workflo probe and Handrail services with synthetic data. Generating a candidate inside qualified KVM, observing the external deployment, and completing independent behavioral QA still require release infrastructure.

To repeat the native rehearsal, set up the clean Handrail P12 worktree and build its packages using integration/P12-qualification.md. Use full Nexus history, activate the development venv, install PyYAML with integration/constraints.txt, and run from the Nexus repository:

```bash
export PYTHONPATH="$WORKFLO_ROOT/packages/probe-engine/src:$PWD"
python -m integration.native_shadow_check
```

The script validates the pinned synthetic inputs, starts disposable local services and removes its temporary artifacts after completion. The staging Handrail pin ca81267 and the full security-suite pin 16784be are separate qualification targets.
