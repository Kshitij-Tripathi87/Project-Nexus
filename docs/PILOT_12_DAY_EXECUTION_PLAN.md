# Project Nexus · 12-Day Vertical-Slice Pilot Plan
**Version:** 1.0 · **Mode:** disposable synthetic live-write demonstration + independent real-partner read-only shadow discovery. **No customer live-write authorization.**
**Execution principle:** each day delivers exact-SHA evidence, not a status paragraph. Implement one complete bounded workflow exceptionally well.

## Programme overview
| Day | Goal | Exit criterion |
|---|---|---|
| 1 | Repo/source baselines, architecture decision record, ownership | pinned engine SHAs, green local baseline or blocker log |
| 2 | Cross-engine schemas, tenant mapping, signed attestation | golden fixtures reject forgery, wrong tenant and replay |
| 3 | Nexus DB, identity, outbox/inbox, saga | restart/idempotency and unauthorized tenant tests |
| 4 | Workflo ticket investigation and bounded patch | exact repo SHA with real run/attempt and tests |
| 5 | Independent Workflo QA and receipt verification | PASS/FAIL/INCONCLUSIVE and trust dimensions correct |
| 6 | Deployment evidence and proof binding | wrong source/image/environment rejected |
| 7 | Handrail typed one-row proposal and action preview | five individually versioned preview IDs |
| 8 | Reviewer inbox, approvals, rejection and expiry | server-bound reviewer decisions, no writes on approval |
| 9 | Sequential Edge apply, stale C, reconciliation and undo guard | exactly A/B applied, C stale, D/E untouched |
| 10 | Adversarial cross-engine and recovery tests | forgery/replay/revoked signer/tenant/lease fail safely |
| 11 | Three consecutive clean captured E2E demos | exports, replay-safe state, browser + CLI parity |
| 12 | Customer discovery demo + scorecard + launch gate | buyer feedback, explicit NO-GO/GO by mode |

## Shared daily Definition of Done
- One accountable code owner and one source repository specified.
- Small feature branch and reviewed PR; production/main untouched unless explicitly approved.
- Lint, type, unit, integration and relevant security tests run on exact commit.
- Request/response contract and status changes reflected in docs/tests.
- Include failure injection, retries, cancellation/expiry and negative authorization.
- Workflo/Handrail engines retain authority; no copied business logic into Nexus.
- Attach reproducible command, fixtures, CI run URL, artifact hashes and reviewer.
- Do not say “validated” if the test was not actually run; mark BLOCKED with reason.
- Every real operational state shows source authority and simulation/shadow/production class.

## Day 1 — Baseline & governance
**Owner:** Nexus maintainer with upstream owners. Deliverables: `docs/baselines.yaml`, `docs/architecture/ADR-NX-01..10.md`, repository ownership map, onboarding steps, acceptance fixture. Pin Workflo SHA `9782c2b...`, Handrail SHA `6f291be...`. Verify upstream branch/tag, list package/build commands and extract actual schema and API capabilities. Inspect whether Workflo strict KVM and Handrail live-write G7 remain blocked; capture current release notes rather than inheriting old green CI. Create repo directories and package manifest only after approval of ownership. Tests: baseline toolchain boot, read-only API health, negative expectation that missing package fails; show true TODOs. **Exit:** architecture decisions ratified and source manifests committed.

## Day 2 — Canonical contracts & signature verification
**Owner:** Nexus contracts/adapters. Deliverables: `packages/contracts`, Python/TS golden schema fixtures, attestation payload verifier interface, identity mapping contract, Handrail action binding schema, OpenAPI 3.1. Test valid signature, forged key, revoked kid, wrong audience, wrong org/project/environment, expired payload, reserialized payload modification, replayed nonce and changed plan/preview digest. Set explicit version negotiation and bad-major quarantine. **Exit:** 100% golden fixtures agree between adapters; no forged assertion accepted.

## Day 3 — Nexus durable mission control plane
**Owner:** Nexus API/saga. Deliverables: PostgreSQL migrations and RLS, mission REST endpoints, event hash chain, outbox/inbox worker, TTL and lease fencing. Distinct mission state from Workflo run and Handrail proposal. Test duplicate event, changed digest with same idempotency key, out-of-order delivery, DB rollback at event publish, crash after dispatch, crash before acknowledgment, concurrent projector, invalid tenant mapping, revoked session. **Exit:** deterministic replay reconstructs same mission state after restart; no duplicate downstream effect.

## Day 4 — Code investigation and patch proposal
**Owner:** Workflo adapter and Workflo-owned changes in upstream PR only. Bind one ticket and synthetic faulty support-tier code at full commit. Execute bounded read/patch/test graph in approved development runtime; do not claim KVM until strict host Gate B is proven. Store source diff, tests, tool grants, attempts, provenance and budget. The AI can propose patch but does not merge or deploy autonomously. Tests: prompt-injection ticket and README, unauthorized path edit, tool budget exhaustion, cancellation, source SHA drift. **Exit:** code patch inspectable in browser and CLI; genuine tests, not fabricated narrative.

## Day 5 — Independent QA and signed execution evidence
**Owner:** Workflo trust owner + Nexus verifier. Run pinned regression suite, capture test report, execution/QA/trust independently. Collect host-measured evidence where available; label development boundary. Verify signature/digests offline; invalid or incomplete cannot be CODE_VERIFIED. Test missing report, corrupted artifact, wrong QA profile, signature forgery, cancelled run, unverified cleanup, no test executed, signer unavailable. **Exit:** a verified receipt path and an explicitly untrusted path have reproducible captures.

## Day 6 — Deployment identity and proof
**Owner:** Nexus deployment adapter + release operator. Build fixture app into immutable container image with digest and signed provenance or mark limited demo-only human attestation. Capture source SHA, build ID, image digest, target environment, rollout ID, deployed digest from runtime and independent health. Never infer deployed source from a green CI check. Tests: wrong rollout, wrong environment, image digest mismatch, stale health, revoked signer, source SHA mismatch, a human assertion submitted as signed cryptographic proof. **Exit:** repair cannot be proposed for unauthorized/mismatched deployment.

## Day 7 — Handrail typed preview & repair-set coordination
**Owner:** Handrail upstream proposal/Edge owner and Nexus adapter. Use `customer.set_support_tier@1` on disposable PostgreSQL fixture; max_rows=1 and five proposals. Validate exact fields, parameterized operations, expected record version, preview digest, action contract digest, policy, tenant and deployment binding. No Nexus target DB credentials. Tests: selector matches 0/2 rows, unauthorized column, SQL injection string, one action different target version, no-op, shadow environment cannot apply. **Exit:** five read-only previews and five independent Handrail IDs visible in UI/CLI.

## Day 8 — Reviewer inbox & decision truth
**Owner:** Nexus web/API + Handrail authority. Implement searchable pending/approved/rejected/stale/expired queue and action inspector. Show before/after, version, signer/test/deployment, policy, proposed reason and approval history. Reviewer identity from OIDC, MFA step-up if applicable; no reviewer=proposer. All decisions bound to current preview and expiry. Tests: reviewer without role, expired preview, self-approval, forged session role, changed preview, reject with reason, browser reload and multiple sessions. **Exit:** a reviewer individually decides all five; zero target writes until apply requested by separate actor.

## Day 9 — Apply, partial failure and reconciliation
**Owner:** Handrail Edge/worker + Nexus saga. Sequential apply A then B; mutate C externally (fixture only) v14→v15 before its apply; Handrail detects stale. Nexus halts dispatch; A/B applied and verified by readback; C stale; D/E not applied; aggregate NEEDS_HUMAN. Record each original approval separately from execution result. Reconcile first; fresh preview and new approval required before any continuation. Conditional undo of A/B is separate approved action and conditional readback, not a set-wide automatic rollback. Tests: crash after B ACK before event persisted, Edge disconnect, ambiguous target effect, duplicate dispatch, concurrent update, nonmatching undo preimage, kill switch during queue. **Exit:** 2/1/2 case captured; no false success and no unwanted D/E changes.

## Day 10 — Adversarial cross-engine qualification
**Owner:** independent test reviewer (can be a distinct test identity; solo founder must document non-independent role where appropriate). Run red team on signer, event replay, tenant substitution, self approval, revoked identity, action digest mutation, deployment spoofing, preview expiry, race, stale fence, duplicate/inverted event, prompt injection and denial-of-service budgets. Execute Workflo outage while Handrail stop/readback remain functional. Run graceful restore of Nexus DB and cross-engine read reconciliation. **Exit:** every critical/high test PASS, or explicit NO-GO with logs and tracked issue.

## Day 11 — Demonstration freeze and evidence
**Owner:** release manager. Run three **consecutive** clean end-to-end runs from fresh disposable fixtures. Record CLI, browser workflow, timestamped test results, signer and environment, hashes, Web performance/keyboard/mobile checks, target DB queries before/after and exported evidence. Include one invalid-evidence case and one stale repair case in demonstration capture. Fix genuine failures and restart clean-run count after fixes. **Exit:** three candidate-SHA matched demo bundles and independent review notes; no edits to fixture output after freeze.

## Day 12 — Discovery, scorecard & next-stage decision
**Owner:** founder + target customer engineering leads. Seven-minute story: ticket → actual bug → test/receipt → verified deployment → five previews → reviewer inbox → stale halt 2/1/2 → recovery and export. Collect question responses from 5–8 prospects or report actual sample size, buyer budget, incident frequency, integration constraints, acceptable security controls, audit requirements and suggested pricing. Never invent feedback. Produce read-only pilot agreement checklist and evidence of zero writes boundary. **Exit:** signed launch posture per `GO_SYNTHETIC`, `GO_SHADOW`, `NO_GO_PRODUCTION`, `NO_GO_CUSTOMER_WRITES` until gates genuinely passed.

## Seven-minute demo script
| Time | Screen | Story | Evidence |
|---|---|---|---|
| 0:00–0:40 | Missions | Incident with wrong support tiers | exact ticket + synthetic flag |
| 0:40–1:35 | Workflo run | Patch and regression test | source SHA, QA and trust distinctions |
| 1:35–2:10 | Deployment | Correct build actually deployed | image digest, environment, health |
| 2:10–3:20 | Approvals | Reviewer sees five previews individually | proposed values, policy and evidence |
| 3:20–4:30 | Repair set | A/B apply, C stale stops D/E | 2 applied, 1 stale, 2 not applied |
| 4:30–5:35 | Reconcile | Fresh previews and new approvals | old approval invalidation |
| 5:35–6:25 | Evidence tree | One portable audit narrative | verified and incomplete links |
| 6:25–7:00 | Discussion | Why two engines are required | independent safety rule |

## Critical acceptance fixtures
`FIX-01` happy complete; `FIX-02` stale C; `FIX-03` deny D; `FIX-04` forged attestation; `FIX-05` mismatched image; `FIX-06` self approval; `FIX-07` expired preview; `FIX-08` Edge offline; `FIX-09` KVM missing strict; `FIX-10` Workflo outage while Handrail safety runs; `FIX-11` tampered evidence; `FIX-12` duplicate event/restart.

## Daily evidence report schema
```yaml
day: 9
branch: feat/nexus-five-record
nexus_commit: FULL_SHA
workflo_commit: FULL_SHA
handrail_commit: FULL_SHA
environment: disposable-synthetic
implemented_requirements: [NX-F-017, NX-F-018]
commands_run: []
tests_passed: []
tests_failed: []
known_gaps: []
evidence_manifest_digest: null
production_qualified: false
reviewer: null
decision: NOT_YET_ACCEPTED
```
Replace placeholders with actual observed results. A spec document is not execution evidence.
