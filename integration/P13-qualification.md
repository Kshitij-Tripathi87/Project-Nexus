# P13 · Active Pro support incident

Synthetic Linux staging only. Production NO-GO. Parent is Nexus P12 at 36bd4136778ef040e2578a02cad8b2135a5cc4129c126dd2e051ba4da320b4a1. No database migration or engine changes. Keep the two application commits reachable when integrating this branch.

## Rehearsal contract

A paid Pro subscription in active state should get priority support. The original predicate checks enterprise only. Workflo's native independent pytest probe runs on two fresh copies with identical tests. The defective revision must return pytest exit 1 with exactly test_active_pro failing and seven passes. The corrected revision must return exit 0 with eight passes and no skips. The test scope also covers active enterprise, free, trials, cancellations and invalid plans. No agent generates the expected outcomes or supplies test results.

| Revision | Project Nexus commit |
| --- | --- |
| Defect | 536d75d61c02e24ad117d5c2a4fbf06f2325599dc226a2d4ff5d2a94f6f77a4c |
| Fix | 59f004f4fcde9de10f0945e3a05e0e963117a07dff1bfe01089151dcedd0a6f7 |

Only the two pinned first-party application files and pinned tests are accepted. Workflo probe-engine 1.1.1 is pinned by module digest. This is development execution of reviewed synthetic code. Do not use this runner on user-controlled repositories. Gate B remains closed.

1. Run the old service on a disposable loopback port. Read five active Pro decisions over HTTP. Seed the five synthetic Handrail customers from those values and reopen the target read-only. Each proposed action has a one-row limit.
2. Copy the tested corrected file into a fresh staging directory. Check its SHA-256 against the pinned fix and the digest computed by the started service. Require HTTP health, priority for active Pro, standard for free and cancelled accounts. Repeat readback after the review. Terminate the temporary services on exit.
3. Retain the authenticated P12 control-plane flow. Workflo inspection and GitHub CI refer to the Workflo service revision, separate from the two application commits. The signed regression extension carries both app revisions, test and artifact hashes and both JUnit hashes. The console distinguishes eight app tests from six engine checks. The staging report cannot qualify independent release QA.
4. Verify one native dispatch preview plus five individual review slots, separated engineer and reviewer identities, feedback only, unchanged target rows, zero non-preview work and a signed graph and journal. No synthetic agreement authorizes customer execution.

## Reproduce

Use [P12 prerequisites](P12-qualification.md) and fetch the full P13 history, including the two commits above. Ensure the pinned Workflo probe-engine is installed in the same virtual environment. Keep the P12 Handrail worktree intact. Archive previous p13-* outputs first.

```sh
npm run build
.venv/bin/python -m nexus.contracts --check
.venv/bin/python integration/run_pg.py --joined
.venv/bin/python -m integration.verify_joined .engines
```

Hosted CI runs corrected app tests plus normal Nexus checks. The joined native flow runs separately. The archive verifier checks report digests against signed evidence. Authenticate the included keys independently before relying on the signer identities. The screenshots and discovery response are unsigned.

## Limits and rollback

Local staging uses disposable credentials and signing keys on the same host. It establishes neither external rollout nor independently managed trust. No cloud resources, business writes, autonomous repair or external inference are enabled. The reviewed customers remain standard until a separately authorized future repair. To roll back, stop the rehearsal, preserve its evidence and verifier, then restore P12 console and API together. Never dispatch the preview set during rollback.
