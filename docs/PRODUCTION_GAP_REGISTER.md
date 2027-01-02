# Production gap register

## P8 · Mission evidence integrity · 2026-12-31

OPEN. Reviewed source attribution is available. QA, trusted deployment evidence, authorized partner replay, independent review, Gate B and live business authority remain unqualified. [Qualification and rollback](../integration/P8-qualification.md).

## P7 incident response · 2026-12-30

PARTIAL. [Qualification and rollback](../integration/P7-qualification.md). The incident workflow uses synthetic provider evidence. Real customer routing, independent review, worker availability, retention and production keys remain unqualified.

## P6 integration health · 2026-12-30

PARTIAL. [Scope, rollback and qualification](../integration/P6-qualification.md). Local signed webhook, worker and drift checks use simulated GitHub App and deployment responses. Real App consent, public webhook ingress, trusted runtime evidence and production review remain blocked.

## P5 delivery assurance · 2026-12-30

NO-GO. [Pilot evidence and remaining trust gates](../integration/P5-qualification.md). Public GitHub reads exercised. Artifact matching used disposable signers. No customer runtime or independent production signers qualified. Shadow authority only.

## Managed tenancy update

PARTIAL. [NX-ID-06](../integration/identity-qualification.md) adds locally tested organization provisioning, directory and session controls. Historical single-binding assessments below describe the legacy deployment. Live provider compatibility, revocation latency, operational recovery, independent security review and production access remain blocked.

BUG-101 has a persistent fixture mode and a separate disposable engine mode. Workflo executes the fixed regression through its development worker. Handrail Edge applies only to the pilot harness's temporary SQLite rows. Real executor isolation, independent QA, deployment proof, independent human identity, durable cross-engine restart and customer target qualification remain open. The test reviewer and development signature confer no production authority. Gate B and customer writes remain blocked.

Decision basis is the [frozen pilot](PILOT_PRESERVATION_REGISTER.md), [architecture decisions 01–10](06_IMPLEMENTATION_ROADMAP.md), [pilot plan](PILOT_12_DAY_EXECUTION_PLAN.md) and Workflo ADR-0022. Test names refer to integration/ unless prefixed WF for the pinned Workflo tree. A local check covers only the behavior it exercised. Status is for production qualification.

| ID · owner · status | Existing implementation and tests | Dependency, missing work and required proof |
|---|---|---|
| I1 · Workflo · BLOCKED | WF worker/src/workflo_worker_host/{admission,manager,slice,firecracker_client}.py. WF worker/tests/{test_admission,test_manager,test_slice}.py and integration/test_kvm_boot.py | Dedicated Linux/KVM service identity, release-pinned Firecracker, jailer, guest images and signed assignments. Reproduce boot and shutdown on qualified hardware. Missing prerequisites must deny work. No Docker or namespace fallback. **Gate B qualification procedure defined in [GATE_B_QUALIFICATION_PROCEDURE.md](GATE_B_QUALIFICATION_PROCEDURE.md).** |
| I2 · Workflo · BLOCKED | WF admission.check_eligibility, network.py, manager.py, vsock_channel.py. Host results in D | I1 plus independent measurement of enforced CPU, memory, process, disk, wall time, private scratch, default-deny egress and separation between attempts. Demonstrate cancellation, outage and forced cleanup. A fixture boot alone cannot qualify these controls. |
| I3 · Nexus and Workflo · PARTIAL | nexus/dispatch.py, control.py, WF contracts/agentic.py. test_dispatch.py, api_checks.py | Four bounded shadow calls only. Bind real tasks to sandbox identity, exact paths, tool budgets and non-delegable credentials. Fence encrypted checkpoints against stale grants and lease epochs. Demonstrate revocation and restart without duplicated effects. |
| I4 · Workflo evidence, Nexus verification · PARTIAL | WF contracts/receipt.py, WF sandbox_isolation/dev_receipt.py, nexus/qa.py and test_qa.py | I1–I3. Authenticate production host provenance, exact source, image, attempt, report and all cleanup checks. Require protected evidence store, independent review, retained proof and stale/replay rejection. A boolean host flag alone is insufficient. **Offline receipt consistency check added in nexus/isolation.py with negative tests in integration/test_isolation.py (test suites: 120 passed).** |
| R1 · Workflo · BLOCKED | nexus/engines.py admission inspection, test_p1.py, WF app/services/agent_mission_service.py | I1–I4. Bind ticket to authorized repository, reproduce defect, record investigation, diagnosis and accepted plan separately. Produce reviewable bounded diff and reproducible before/after tests against immutable commits. |
| R2 · Nexus and Workflo · NOT RUN | WF contracts/agentic.py and nexus/dispatch.py. No production agent benchmark | Before inference, enforce provider consent, classification, model and spend caps, tenant-scoped memory provenance, deletion and revocation. Test outages, task restart and evaluation gates without expanding authority. |
| R3 · Release owner · BLOCKED | nexus/control.py records plan decisions only. test_p1.py | R1 plus identity controls. Require independent review of the exact diff, protected merge approval, artifact build provenance and separate deployment authorization. Test invalidation on revision changes. |
| D1 · Release system · BLOCKED | engines.WorkfloResult checks commit only. test_p1.py rejects wrong commit | R3. Bind tested artifact digest to source, run, plan, environment and signed rollout identity. Reject wrong digest, target, signer, stale receipt and replay. |
| D2 · Independent runtime observer · BLOCKED | engines.probe reports control-plane liveness. api_checks.py | D1. Independently observe serving image and health after rollout. Detect partial rollout or rollback. CI, a deployment command or a health response alone cannot mark deployed. |
| H1 · Handrail · BLOCKED | engines.execute_shadow, shadow.mts, test_engines.py | D2, identity controls and Handrail live authorization. Enforce typed single-record action, argument digest, policy, immutable preview and row version, fresh independent human approval and expiry. Deny agent/self approval and changes after review. |
| H2 · Handrail Edge · BLOCKED | integration/handrail.patch, shadow.mts, control.checkpoint | H1. Test scoped one-use execution, unknown effects, duplicate requests and outage recovery. Require authoritative readback, halt on stale C after A/B, leave D/E untouched, reconcile before retry and independently authorize conditional undo. Preserve native emergency controls during Nexus outage. |
| E1 · Identity owner · PARTIAL | api.Grant, principal, runtime.worker and test_dispatch.py | Confirm customer IdP requirements. Prefer OIDC for web and CLI with server-side session management. Evaluate SAML through an enterprise broker if required. Validate issuer, audience, tenant membership, MFA freshness, recovery and session withdrawal at API and worker. No customer IdP configured. |
| E2 · Nexus administration · PARTIAL | api.Config, control.Scope and RLS. test_engines.py, api_checks.py | Before multi-tenant exposure, enforce organization and workspace roles per resource, provisioning, deprovisioning, admin audit, session invalidation, per-tenant quotas, retention and deletion. Test pooled connections and cross-tenant data lifecycle with separate identities. |
| O1 · Operations · PARTIAL | recovery.py, runtime.py, audit.py, .github/workflows/nexus.yml | Before any production release, provision key rotation, monitored backups, disaster restore with reconciliation, error budgets, alerts, incident response, rollback and load tests. Require independent security review, exact release SHA and retained artifacts. |

## Windows host qualification investigation

The 26 Windows failures were forensically investigated on this host on 2026-12-28.

**Result:** 25 platform incompatibility (admission gate blocks before any behavior under test is reached), 1 test harness defect (test_fully_qualified_host_is_eligible performs a real filesystem probe against a Linux-only fixture path). No genuine implementation defects found.

**Full classification:** See [windows-failure-classification.md](../integration/windows-failure-classification.md).

The Workflo admission controller correctly fail-closes on Windows: checks for Linux platform, KVM, Firecracker path/version, jailer path/version, guest image allowlist, resource capacity, host health all fail closed. The 26 tests that fail are tests designed to run on a provisioned Linux/KVM host (nftables, vsock/AF_UNIX, scratch disk creation, teardown verification). No assertions were suppressed or replaced.

## Order and first change boundary

Freeze the pilot before editing code. Address I1–I4 first. Identity and operational controls can proceed alongside isolation but must precede customer access. Keep R1–R3, D1–D2 and H1–H2 closed until dependencies have independent proof. Defer additional model providers, fleet scheduling, visual polish and billing expansion.

The first local increment targets I4. Reuse Workflo v5 and its teardown schema in an offline Nexus evidence check, add negative tests and tighten QA correlation. Limit code to Nexus verification and integration tests. No schema migration, engine edit, production credentials, agent dispatch, business action, role elevation or deployment. Acceptance requires rejection of missing identity, alternate runtime, signer or artifact substitution, incomplete teardown and stale evidence. A successful check may report receipt consistency only. Independent review and real-host evidence remain release gates. Roll back by reverting this increment alone before promotion.

## Release assessment summary (2026-12-28)

- **VERIFIED:** 120 integration/receipt/QA tests pass; 2 Node tests pass; Ruff passes. Offline receipt consistency check rejects 34 adversarial mutations (test_isolation.py).
- **FAILED:** 26 Windows host qualification tests, classified as 25 platform incompatibility + 1 test harness defect. Not implementation defects.
- **BLOCKED:** Real Firecracker/KVM execution. No Linux/KVM host available with pinned binaries, guest images, nftables. Gate B open.
- **NOT RUN:** Adversarial isolation tests (egress, filesystem, crash recovery), independent security review, two-host recovery drills, release sign-off.
- **RELEASE:** NO-GO until Gate B is qualified on real hardware and independent security review completes.

## 2026-12-30 shadow milestone (partial)

The current binding is operator configured with local bearer grants. Managed SaaS provisioning, OIDC/SAML, SCIM, MFA, measured revocation, partner qualification, automated GitHub/CI ingestion, independent deployment identity and runtime health, and policy-governed inference remain open. Partner input is required for the deployment provider and second typed action. One staging proposal per mission does not qualify a five-record partner workflow. The inspector compares Handrail proposal revisions, with no independent source-row refresh. No live business authorization, Gate B or G7 qualification. Require independent security review before customer access.

## 2026-12-30 scoped intake boundary

History and create recovery use the operator-provisioned single binding. The preflight read of mapped engine records remains required. Intake before enterprise provisioning, fleet-scale query latency, external identity revocation timing and partner qualification remain open. No customer mutation permission was added.

## P2 observer controls · 2026-12-30

Local shadow only. See [P2 qualification](../integration/P2-qualification.md) for the API scope, environment, restore procedure and remaining gaps. Production remains NO-GO.

## P3 · One-use shadow grants

Local pilot only. See [qualification](../integration/P3-qualification.md). No autonomous execution, business write or release authority. Production remains NO-GO.

## P4 · Shadow review and observer evidence

Local pilot only. [P4 qualification](../integration/P4-qualification.md) records scope, tests and open gates. Production remains NO-GO.

## P9 · 31 December 2026 · Shadow only

Baseline 2d02f358112b370f9d58f1e13c816f96fed813aa5208aee24c4e2b5481d86f48. Preserve migration 018, per-record history, actor separation, stale and completed signed sets, restore order and the mission/outbox claim lock. See [P9 qualification](../integration/P9-qualification.md) for reproduction and rollback. Managed multi-record evidence uses provider doubles. Joined native managed acceptance, trusted regression receipts, customer identity qualification, independent review and Gate B remain open. Production NO-GO. No customer writes, autonomous repair or external inference enabled.

## P10 · 31 December 2026 · Local staging

Preserve P9 at 27081fd, migration 018, source-bound inspection readback, role separation and signed record history. [P10 qualification](../integration/P10-qualification.md) records the native authenticated local run, live GitHub check, matched source package and five feedback decisions with zero target changes. Independent QA, managed identity with native engines, external deployment verification, key custody, independent review and Gate B remain open. Production NO-GO. Shadow only.


## P11 | 31 December 2026

[Staging evidence](../integration/P11-qualification.md) covers five Workflo regressions, concurrent reads and the native shadow journey with zero target changes. Defect-specific QA, independent key custody, live deployment proof and independent review remain blocked. Production and customer writes remain closed.

## P12 · 31 December 2026

Preserve P11 at 16dd527 and the [P12 evidence boundaries](../integration/P12-qualification.md). Handrail ca81267 staging, Workflo revision-retention regression and a separate local observation process. Keep the five-row target read-only. Customer defect coverage, external rollout, independent key custody, enterprise identity, independent review and Gate B remain open. Production NO-GO.

## P13 · 31 December 2026

Preserve P12 at 36bd413 and both pinned app commits in [P13 qualification](../integration/P13-qualification.md). Native Workflo probes and loopback staging cover active Pro routing. Handrail remains read-only. Independent external deployment, key custody, enterprise identity, independent review and Gate B remain outstanding. Production NO-GO.

## P14 · 31 December 2026

Preserve P13 and both app commits. [P14 qualification](../integration/P14-qualification.md) adds a private immutable AWS staging version with independently fetched package and invocation evidence. Same-account observation does not establish independently administered trust. Workflo service deployment, enterprise identity, external review, independently managed signing and Firecracker/KVM Gate B remain open. Shadow only. Production NO-GO.

## P15 · Staging observation guard

P14 base 5e360d5. Separate signed staging receipts gate AWS shadow reviews. Preserve prior journals. Production NO-GO pending independent identity custody, durable rollback protection, supervised observer qualification, external review and Gate B. See integration/P15-qualification.md.

## P16 · Private AWS observation

P15 base f5bce2e. KMS-signed synthetic shadow review, scheduled heartbeat and single-host replay protection. Preserve signed journals. Separate administration, multi-host recovery, independent QA, hardware isolation and sustained subscriber operation remain open. See integration/P16-qualification.md.

## P17 · Shadow review continuity

Baseline d7d73ff. See integration/p17/RELEASE.md and baseline.json. Gate B, isolated change, independent QA, supervised staging endurance and customer qualification remain open. No business authority.

## P18 · Open release blockers

Gate B blocked. Three worker tests skipped. Require approved hardware lifecycle evidence, independent sign-off, signed worker output and separately controlled QA against the exact artifact. [Evidence](../integration/p18/README.md).

## P19 · Gate B

[Account and host evidence](../integration/p19/README.md). EC2 readback blocked. Template validation only. No qualified worker or independent QA.

P19.1–6 exercised local PostgreSQL replay protection and a separate synthetic QA process. Hardware, administrative independence and failover remain open. See integration/p19/README.md.

P20 adds process-separated QA with local keys. Require independent administrative control, Gate B, real grant-to-guest linkage and cross-host evidence recovery before promotion.

P21 uses a local, caller-driven queue and process-level seccomp policy. Independent key custody, real microVM qualification, distributed recovery and live deployment-to-review evidence remain open.

P22 verifies static rules only. Gate B, independent QA administration, distributed scheduling and runtime verification remain open. Feedback has no execution authority.

P23 has no verified positive model response. Search uses a bounded vocabulary, repair uses static roles, and QA keys share administrative custody. Gate B is open.

## P24 · Synthetic two-file review

Workflo 148d4d81 and Nexus integration/p24 add optional local inference, semantic retrieval and static QA. Preserve the P23 profile. No customer writes or external inference. Independent administrative custody and Gate B remain unproven. Production NO-GO. See integration/p24/README.md.

## P25 · Offline model qualification

Workflo d1b51f2 and Nexus integration/p25 add an opt-in CLI with four seeded method completions and two signed reference evaluations. P24 web routing unchanged. No target execution or external inference. Gate B, independent custody and package-level tests outstanding. Production NO-GO. See integration/p25/README.md.

## P26 · Historical console lab

Workflo e9d1e3f and integration/p26 add opt-in, local shadow repairs for two historical cases. Signed static comparison only, with a narrowed Click reference. Preserve P25. Gate B, independent custody, package execution and recovery remain open. Production NO-GO.

## P27 · Blind historical qualification

Workflo 64121bb9 and integration/p27 add dependency ranking, a pinned 1.5B local model and single-host durable shadow jobs. Zero exact repairs across six primary blind cases. Separate named diagnostic also missed. Preserve P26. No customer or production execution. Gate B and production remain blocked.

## P28 · Hybrid function retrieval and twenty-case historical evaluation

Workflo e8db13c1 and integration/p28 add lexical and local statistical retrieval, dependency expansion, two-round offline proposals and an experimental indexed-statement protocol. Twenty fresh historical cases attempted, 11 correct top files, 19 correct shortlist files, 9 complete shortlist coverages, 5 returned model responses, zero valid or exact patches and 15 blocked attempts. No historical package tests or proposals executed. P24 authenticated regression preserved; P27 console and durable scheduler untouched. Separate indexed diagnostics returned two real 3B responses: one valid wrong-file patch, one syntax rejection, zero exact repairs. Larger-model cohort completion and repair accuracy remain unqualified. See integration/p28/README.md. Gate B, independent behavioral QA, customer access and production release remain NO-GO.


## P29 · Hierarchical retrieval, bounded patch protocol and separate QA

Workflo 50f0559 and integration/p29 add AST module/class/function/statement indexing, ranking, iterative local exploration, bounded replacement and signed independent static audit. All 20 fresh historical inputs returned genuine local results (40 calls, 18 actual 3B and 2 actual 7B after resource fallback); five valid static candidates; zero exact historical fixes. Paired same-cohort P28/P29 full line coverage fell from 7/20 to 0/20, so P29 remains opt-in and accuracy gate FAIL. Historical behavioral QA was not run: Gate B and independent custody blocked. Real synthetic 8-test before/after QA and authenticated P24 preservation passed. Shadow-only, no customer/production writes, no external inference. See integration/p29/README.md for evidence and qualification limits.

## P30 · Adaptive context and QA authority hardening

The [shadow review recovery increment](../integration/production-readiness.md#shadow-review-recovery-following-p30) covers lost browser responses, duplicate review recovery and expired preview rejection with disposable fixtures. A live scoped Workflo and Handrail journey with independent QA and independently observed deployment, blind repair evaluation, Gate B and customer shadow qualification remain open.

The [native shadow incident handoff](../integration/production-readiness.md#native-shadow-incident) tracks native engine evidence separately from independent QA, deployment identity and customer access.

The [fresh AWS-staged shadow review](../integration/production-readiness.md#fresh-aws-staged-shadow-review) matched a mission-bound observer receipt and retained five synthetic reviews with zero writes. Gate B, independent QA and separately administered provider verification remain open. The [AWS handoff](../integration/p19/AWS_SHADOW_HANDOFF.md) specifies the two host identities, role boundaries and evidence still needed.

Workflo 2b96dcd (draft PR #192) introduces bounded read-only context and stricter anchor validation. Nexus rejects QA role-key reuse and non-shadow or ambiguous signature metadata. On the previously studied P29 cohort, complete changed-line coverage rose from 0/20 to 12/20; this is not a fresh blind run or repair-success result. P29 accuracy gate remains FAIL. Selected Nexus regression: 116 passed; real disposable PostgreSQL: 48 passed, 1 skipped, schema replay and restore 42 tables. Full Workflo suite: 230 passed, 10 baseline-reproduced AF_UNIX host restriction failures, 3 skipped. No new inference or historical code execution. Gate B, independent custody, behavioral historical QA, customer access and production execution remain blocked. See integration/p30/README.md for reproducibility and limitations.

### P30 shadow review follow-up

The authenticated five-record browser journey passed twice under the original deadline. Handrail's full security suite passed all 79 tests on the current development pin with PostgreSQL and serial workers. Workflo CI passed 240 worker tests with three skips. Offline evidence verification now enforces each review action, outcome and proposer binding. A separate native rehearsal reproduced the synthetic defect through Workflo and obtained five read-only previews on the P12 Handrail integration pin. Gate B and independent behavioral QA remain open. See integration/p30/README.md.
