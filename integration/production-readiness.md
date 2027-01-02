# Pilot-to-production assessment

## P8 · Mission evidence integrity · 2026-12-31

Production NO-GO. Shadow attribution and an incomplete signed assessment are demonstrated locally. Customer writes, external inference and autonomous repair remain off. [Qualification and rollback](../integration/P8-qualification.md).

## P7 incident response · 2026-12-30

PARTIAL. [Qualification and rollback](../integration/P7-qualification.md). The incident workflow uses synthetic provider evidence. Real customer routing, independent review, worker availability, retention and production keys remain unqualified.

## P6 integration health · 2026-12-30

PARTIAL. [Scope, rollback and qualification](../integration/P6-qualification.md). Local signed webhook, worker and drift checks use simulated GitHub App and deployment responses. Real App consent, public webhook ingress, trusted runtime evidence and production review remain blocked.

## P5 delivery assurance · 2026-12-30

NO-GO. [Pilot evidence and remaining trust gates](../integration/P5-qualification.md). Public GitHub reads exercised. Artifact matching used disposable signers. No customer runtime or independent production signers qualified. Shadow authority only.

## Identity foundation / 2026-12-30

[Qualification, commands, hashes and remaining gates](identity-qualification.md). Local provider and tenant isolation tests passed. Live SSO, MFA, SCIM, independent review, deployment and customer access remain blocked.

## Scoped history PR qualification / 2026-12-30

Based on main 83e1d24565d5fa47466e45797dcf94d246c93cc781497bfdb1e3263d9f389b42. This branch excludes the independent local synthetic recovery work, including its reserved migration 007. Migrations 008 and 009 depend only on the existing mission and event tables. Apply the available scripts in filename order.

In the isolated PR checkout on Windows, npm test passed 2 tests, npm run build and Ruff passed, and the contract suite below passed 49 tests. The standalone PostgreSQL command passed 16 tests and restored 20 tables. The native engine test passed with the prepared patches. The following historical workspace records include an additional demo journal test and table. Their hashes describe those captures. No production deployment, independent review or customer-write approval is claimed.

## NX-HISTORY-01 / 2026-12-30 / local PASS

Nexus console and mission API on feat/bug-101-engine-demo at f9b7421f0976a8bec56d12ca3fa571eae2c1bd0f88f2e87b2c11609888e62a52 plus working changes. Remote branch, default head, baseline CI and patched engine revisions rechecked, unchanged from NX-SHADOW-01 below. Only the base commit has remote CI. [Source and capture hashes](history-hashes.json) include local ignored logs and screenshots. Windows, Python 3.12, PostgreSQL 18 and Edge with disposable identities.

Scope is the existing authenticated operator binding. Use GET /missions?order=created_desc, the original create contract and actor-scoped GET /missions/intake. One retry uses the original key and body. The UI cancels superseded page reads. Creation dates come from the append-only first event on read to avoid assigning migration dates or rewriting customer history. Migration 009 adds indexes. Roll back the console first, retain the additive indexes and keep the UUID traversal for old clients.

- PASS `npm run build`, `npm test` (2), `ruff check nexus/api.py nexus/history.py integration/api_checks.py`, OpenAPI comparison and `git diff --check`.
- PASS `python -m pytest -q integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py` (49).
- PASS `python integration/run_pg.py --nexus` (17). API contract doubles with PostgreSQL. Checked exclusive ties, undated rows, concurrent insert between pages, activity update, order and filter mismatch, malformed and foreign cursors, legacy UUID pages, cross-tenant search totals, detail, export, actor lookup, missing grant and revoked binding. EXPLAIN ANALYZE of the scoped page returned 11 lookahead rows for a limit of 10 with 2,048 temporary extra records. This is a functional check without a latency qualification.
- PASS `python integration/run_pg.py "../../../../integration/test_engines.py" -s`. Patched staging engines, substituted Workflo sandbox, temporary Handrail target. Target unchanged and zero non-preview tasks. Migration replay and logical restore of 21 tables passed.
- PASS `python integration/run_pg.py --browser` with CHROME_PATH pointing to Edge. Eleven missions, two pages, filter, reversed sort, stale-page retry, two deliberately dropped committed create responses, same-key replay, sign-in recovery, scoped access-loss simulation, mobile navigation and signed export verification. Verified manifest digest sha256:dbad88d0813ca0f46d9b8bcddc39828b2e44d6d733fcd4a12186c917f35b4387. The engineering verdict remains unverified.
- NOT RUN independent review, type checking, remote CI for edits, deployment or partner qualification. BLOCKED customer writes, production execution and release. No partner data or source submitted. Next validate the mapping and revocation window with a managed identity provider.

## NX-SHADOW-01 / 2026-12-30 / PARTIAL

Nexus owns intake, projections and local feedback. Source was the existing dirty Windows checkout on feat/bug-101-engine-demo at f9b7421f0976a8bec56d12ca3fa571eae2c1bd0f88f2e87b2c11609888e62a52. Remote feature head matched and its CI succeeded. Remote default HEAD was 83e1d24565d5fa47466e45797dcf94d246c93cc781497bfdb1e3263d9f389b42. No remote CI for these edits. Workflo 9782c2bd62de38c40d6e1b94506ea85b807cd2df matched remote HEAD. Handrail 6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa differs from remote HEAD 1f83128ed264242a842ccadbf6e5f90b9e6b0fab666e91bd1550871e89c168da. Both prepared patches passed reverse applicability checks. No upstream changes made.

Acceptance requires stable creation order, a summary and bound scope before source linking, blocked human attestations, and independently recorded feedback with zero apply jobs. Use migration 008 for the history index. Roll back the application and console together while retaining immutable observations, reports and reviews. Older readers omit the new fields. Restart pagination after switching versions.

- PASS locally with Python 3.12, PostgreSQL 18 and Edge. `npm run build`, `npm test` (2), Ruff checks on changed Python files, generated OpenAPI comparison and `git diff --check`.
- PASS `python -m pytest -q integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py` (49). Engine input cannot assert a local review. Only observed missions can receive it.
- PASS `python integration/run_pg.py --nexus` (17). Real PostgreSQL with simulated engine APIs. Same project UUID and summary under a different tenant excluded from the search source, detail, cursor and export. Tested stale revision, invalid digest, reader denial, mismatched pinned SHA, idempotency, matching review, duplicate rejection, signed export and no worker job. Migration replay and 21-table logical restore passed.
- PASS `python integration/run_pg.py "../../../../integration/test_engines.py" -s` using disposable patched engines. Expired native preview rejected. Synthetic target unchanged and no non-preview task. The positive review was tested with contract doubles only.
- PASS `python integration/run_pg.py --browser` with CHROME_PATH pointing to Edge. Summary creation, mismatch after search and reopen, inspector, GET-only navigation across five separate proposals on the same synthetic record, mobile width, failure handling and offline verification. Signed manifest digest sha256:b5f6ccf7ef9da765de5e8ce5502fe91959e2579003c0203c6c1fdcaff20dbe80. The aggregate remains unverified. [File hashes](shadow-intake-hashes.json) cover selected working files and local ignored captures. Captures are disposable.
- NOT RUN independent review, production deployment, type checking and partner validation. BLOCKED customer access, untrusted execution, production release and writes. No enterprise identity, verified CI/CD connector, second domain or five distinct partner records. The user-supplied provider and domain decisions remain open. Next qualify separate reviewer identities, fresh target revision checks and a partner-selected read-only provider.

**Disposable execution increment following e0e3418** — Local PASS for `npm run test:engines` on Windows with the same patched engine pins listed below. Workflo development worker ran the same pytest cases twice per mission (baseline one fail, one pass, candidate two passes). The private Handrail test harness used separate agent and reviewer credentials and real Edge apply against isolated SQLite. Normal and lost-ack runs each verified five unique receipts. Stale C had no receipt and D/E remained standard at v1. Explicit rejection blocked apply. Nexus demo customer and receipt tables stayed empty. PostgreSQL restore passed for 20 tables. Export SHA-256 for lost_ack.json is `1d1080911b50b77f3b3ad8c60d1f87048cc7922542fca843b8ca1c2ea6b5e5bd`.

Only the separate persistent fixture mode passed process restart recovery. Engine mode tests acknowledgement suppression after Edge execution within one session. The development host executes only trusted fixed files, without a qualified sandbox. No untrusted checkout, independent deployment evidence, production reviewer identity, partner writes or Gate B qualification. Stop the disposable launcher to discard its databases. No production settings or migrations changed in this increment.

**BUG-101 engine integration on e6a93cd** — PASS locally with `npm run test:engines`, pinned Workflo 9782c2bd62de38c40d6e1b94506ea85b807cd2df and Handrail 6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa with existing integration patches. Chromium exercised three distinct inspections and shadow proposals, signed downloads, stale C and lost acknowledgement reconciliation. Handrail asserted an unchanged target and preview-only queue. PostgreSQL restored 20 tables. Local lost_ack.json SHA-256 `71fd3396fdf11055785e7565cea70ee4093cd8a98c68060145518b46f0a37392`. Workflo sandbox execution was substituted. No repair was dispatched to Handrail. The linked mode is disposable and does not qualify hardware, deployment or customer operations. Stop the launcher to discard its scope.

**Local BUG-101 increment on d2fe39c** — PASS for three fixture paths, including process and PostgreSQL restart during unknown effect. The 1440, 1280 and 1024 px Chromium runs produced signed local exports and screenshots. Archive SHA-256 `b636fc530dba46dcd95341a175145d307b42d6bb7119ca356ceb44e0ae50cc31`. The standalone PostgreSQL run passed two tests and 20-table restore, including signed I4 vectors, conflicting QA and replay rejection. Migration 005 needed a loop declaration. Migration 006 adds RLS-protected synthetic rows and receipts. Rollback for this local increment is to stop the separate launcher and retain its directory for inspection. No shared environment was migrated. No hardware, live engine, deployment or external release qualification is implied.

**NO-GO for production, customer writes and autonomous repair.** Preserve the synthetic pilot. This assessment covers a local working copy based on 6330701. The [preservation register](../docs/PILOT_PRESERVATION_REGISTER.md) pins source identities and the [gap register](../docs/PRODUCTION_GAP_REGISTER.md) defines owners and exit criteria. No rollout, customer operation or independent sign-off occurred. The latest changes are local. Prior CI applies only to the intake commit.

## Evidence and decision

| ID | Check | Result | Evidence and boundary |
|---|---|---|---|
| A | Historical 7a079be | PASS for reproduced subset | Exported nexus, integration, tests, domain.js and package.json with git archive. Using the current pinned local engine dependencies, 79 Python checks, two Node checks and Ruff passed. This did not rebuild the historical toolchain. |
| A2 | Original historical browser artifact and 15-table restore | NOT RUN | The historical record listed file SHA-256 f58615f981f6706bd1c85a107fb56501d7c565ed775672b1a45205e2579a4e04. The file present at intake hashed to bd80507b842ea92114cdfb43e63e4a2896c4b56695a1d0873d64e8b8ae119226. The later snapshot and screenshots were copied to .engines/freeze-6330701 before rerunning. Neither this newer file nor a fresh run reproduces the historical bytes. |
| B | Current scoped API, recovery, concurrency | PASS | The pinned engine integration emitted ten signed events. Inspection 89a08d2a-8d78-45f6-af68-821b6c2cbc4b and proposal 332f9978-afe9-4953-ac34-13e6579d190b. Tested tenant mapping, stale/duplicate decisions, revoked reviewer, conflicting reservations and interrupted dispatch. Migration replay and 16-table comparison passed under disposable PostgreSQL. |
| C | Current Chromium pilot | PASS | Built both Vite entries and ran the browser before the verifier changes. Synthetic mission c7aeec2b-fdcd-4373-b792-85cfdc387af3, version 9. CLI verified manifest digest 43b35b84487f7f4bcc0645b3ca5b84606b8680727bee353370119e2fe12106a4. Aggregate unverified. Workflo used its substituted executor. Handrail preview left the synthetic target unchanged. |
| D | Windows Workflo host comparison | FAIL | 20 passed, 26 failed, three skipped. Failures include Linux absolute path pins rejected on Windows and missing AF_UNIX. No assertions were suppressed or replaced. |
| E | Ubuntu WSL2 host compatibility | PASS for simulated checks | Same four test files as D yielded 46 passed and three skipped. Expanded subset including protocol, network policy and fake jailer yielded 91 passed and three skipped. Counts overlap. The VM and network enforcement in these unit tests are simulated. |
| F | Real Firecracker isolation and cleanup | BLOCKED | All three KVM checks skipped. Windows is unsupported. Ubuntu exposed /dev/kvm without read/write access for the current identity. The boot test also requires privileged lab setup. The probe found no Firecracker, jailer or configured guest images. No privileges, host rules or fallback settings changed. |
| G | Local QA and receipt checks | PASS for contract behavior | Before the fix an unidentified but digest-consistent report returned pass. It now returns inconclusive. Current combined suite passed 132 Python tests including 36 new receipt cases. Two Node tests and Ruff passed. A synthetic signed microVM CLI sample exited 0 with production_qualified false. A signed Docker sample exited 8. |
| H | Integrated production evidence | PARTIAL | Local verification only. No trusted host ingestion, independent key lifecycle, proof that a signer used an HSM, replay ledger for these offline files or production scheduler. No deployment or mission verdict can be advanced by this command. |
| I | Independent review, external IdP, deployment proof, live action and recovery drills | NOT RUN | Requires qualified infrastructure and designated independent owners. No staging or production claim. |

The Python runs reported existing pytest loop-scope, Workflo model collection and Starlette client warnings. The Ubuntu target-only dependency install reported an incompatible system pyOpenSSL requirement. The expanded run used python3 -S with only the isolated target and pinned source paths. No global package upgrade was made.

## Reproduction

From the prepared project root, use [the pinned engine setup](README.md). Do not expose a real target or use production secrets. For A use the same command without test_dispatch.py and test_isolation.py, run from the isolated historical archive, pointing the interpreter and engine test paths back to the prepared root.

~~~powershell
.venv/Scripts/python.exe -m pytest -q --import-mode=importlib --tb=short integration/test_audit.py integration/test_p1.py integration/test_observe.py integration/test_qa.py .engines/workflo/packages/workflo-schema/tests/test_dispatch_completion.py .engines/workflo/apps/worker-engine/tests/test_executor.py .engines/workflo/worker/tests/test_lease_session.py .engines/workflo/worker/tests/test_pytest_handler.py integration/test_dispatch.py integration/test_isolation.py
npm test
ruff check nexus integration
.venv/Scripts/python.exe integration/run_pg.py "../../../../integration/test_engines.py" -s
npm run test:console
~~~

For C set CHROME_PATH to the installed Chromium executable. The recorded browser used headless shell build 1260. For D run the following with the project Python environment. For E use the pinned Workflo worker/src and packages/workflo-schema/src on PYTHONPATH together with the dedicated Linux dependencies installed under .engines/linux-checks using integration/constraints.txt. The expanded run appends test_network.py, test_firecracker_client.py and test_protocol.py from the same worker/tests directory.

~~~text
python -m pytest --import-mode=importlib -q -rs --tb=short .engines/workflo/worker/tests/test_admission.py .engines/workflo/worker/tests/test_manager.py .engines/workflo/worker/tests/test_slice.py .engines/workflo/worker/tests/integration/test_kvm_boot.py
~~~

See the [SHA-256 inventory](preservation-hashes.json). Ignored local logs can include paths or fixture identifiers. Keep them private. Hashes identify local files and cannot establish independent provenance. Preserve them before repeating commands that write to the same paths.

## Offline isolation receipt intake

~~~powershell
.venv/Scripts/python.exe -m nexus.isolation receipt.json --expectations trusted-expectations.json
~~~

The first file is Workflo SignedReceiptV5. Supply [expectations](../nexus/isolation.schema.json) from trusted scheduling, release, key and evidence records independent of the receipt. Never copy the key or expected identities from a submitted payload. The verifier expects one signature, the pinned Ed25519 public key, canonical Workflo DSSE bytes, exact full source revision, runtime and guest digests, manifest and ledger pins, completed execution, all eight host cleanup checks and ordered UTC timestamps within an operator-defined window. Only the named host verifier is accepted. The Workflo signer must declare kms or hsm. This declaration is checked but cannot prove physical key custody.

Exit 0 means the receipt is internally consistent with the supplied pins. The signed QA claim is reported separately and can be fail. Exit 8 means unreadable, malformed or inconsistent evidence. The command does not fetch evidence contents, consume a nonce, authorize work or prove that a real microVM booted. Missing run identity, missing trusted sandbox ID or a mismatched report now prevent a QA pass. Existing callers constructing Attempt should supply sandbox_id from the trusted assignment. No pilot route uses this helper to decide authority.

## Next qualification boundary

On a separately approved release host, require exact reviewed source, signed attempt assignment, service identity, artifact allowlist and measured executable and guest digests. Record independent resource, network, cancellation and cleanup evidence across the Workflo ADR-0022 matrix. The upstream boot fixture alone permits a test assignment and cannot satisfy the production signing requirement. Verify the evidence through an independently managed trust root, retain results and obtain independent review before changing execution posture. Until then, keep shadow dispatch as the maximum authority.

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

## P18 · NO-GO

[Hardware check and archive replay](p18/README.md). No guest boot or new end-to-end mission. Shadow restrictions unchanged.

## P19 · NO-GO

[Private host preparation](p19/README.md). No stack deployed. Gate B unqualified and isolated change generation blocked.

P19 development added signed admission and a reproducible source overlay. Hardware qualification and independent QA remain blocked. [Results](../integration/p19/README.md#development-continuation--shadow-only).

P19.1–6 added opt-in synthetic proposal evidence. The authenticated rehearsal preserves unproven QA and does not qualify Gate B. [Development results](p19/README.md#p191-through-p196--local-development-qualification).

P20 remains NO-GO. [Engineering rehearsal](p20/README.md) uses pinned local packages and cannot satisfy deployment or production QA.

P21 remains NO-GO. [Synthetic rehearsal](p21/README.md) grants no deployment, production QA or business action authority.

P22 remains NO-GO. [Static lab](p22/README.md) runs on disposable data only, outside the customer control plane.

P23 remains NO-GO. [Coding workspace](p23/README.md) requires detached synthetic mode, no engines and no execution policy.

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

Workflo 2b96dcd (draft PR #192) introduces bounded read-only context and stricter anchor validation. Nexus rejects QA role-key reuse and non-shadow or ambiguous signature metadata. On the previously studied P29 cohort, complete changed-line coverage rose from 0/20 to 12/20; this is not a fresh blind run or repair-success result. P29 accuracy gate remains FAIL. Selected Nexus regression: 116 passed; real disposable PostgreSQL: 48 passed, 1 skipped, schema replay and restore 42 tables. Full Workflo suite: 230 passed, 10 baseline-reproduced AF_UNIX host restriction failures, 3 skipped. No new inference or historical code execution. Gate B, independent custody, behavioral historical QA, customer access and production execution remain blocked. See integration/p30/README.md for reproducibility and limitations.

### P30 shadow review follow-up

The authenticated five-record browser journey passed twice under the original deadline. Handrail's full security suite passed all 79 tests on the current development pin with PostgreSQL and serial workers. Workflo CI passed 240 worker tests with three skips. Offline evidence verification now enforces each review action, outcome and proposer binding. A separate native rehearsal reproduced the synthetic defect through Workflo and obtained five read-only previews on the P12 Handrail integration pin. Gate B and independent behavioral QA remain open. See integration/p30/README.md.

## Shadow review recovery following P30

**NX-SHADOW-RECOVERY · Nexus console and qualification · 2027-01-02.** Base `3bac4ec92f35760a22531158389d44b48a5a8418994473f3015c55a471cdbcae` in a separate checkout. The dependency is the existing idempotent `POST /nexus/v1/missions/{id}/records`. The console retries a transport failure once with the same mission, facts digest, request body and idempotency key while the session and route are current. The API still derives authorization and replay scope from the authenticated session. Each attempt keeps its existing timeout. HTTP rejection is final for that submission. The change is confined to the console, checkout attributes and qualification code. Rollback is a revert of this increment with no database migration or journal rewrite.

The browser test drops the first successful response after the API commits the review, checks that the retry uses the same body and key, then verifies both signed journals contain exactly one review of record A. PostgreSQL tests cover an expired native preview leaving the record set empty, a stale record C, reviewer separation, cross-tenant access and replay. The authenticated browser uses a test identity provider, simulated engine responses and disposable PostgreSQL. The included Windows HTTPS teardown fix restores the selector-loop behavior from `f81e6664566b5f3d23c4900952e776ab53b86bc11120fb0b9d03b8f483fcd65e`. Git attributes preserve signed fixture bytes and the hash-pinned synthetic staging entry point across Windows and Linux checkouts.

| Gate | Result | Command and scope |
|---|---|---|
| Nexus Python and synthetic application | PASS | Selected pytest suite from `integration/p30/verify.sh` on non-root WSL Ubuntu, 116 passed. `python -m nexus.contracts --check` passed. `pytest -q tests` in `synthetic/support_tier`, 8 passed. |
| Nexus PostgreSQL | PASS | `python integration/run_pg.py --nexus` on disposable PostgreSQL 18.4, 49 passed. Upgrade, migration replay and logical restore of 42 tables passed. |
| Nexus web | PASS | `npm test` passed 2 tests. `npm run build` built both entries. Three consecutive fresh `python integration/run_pg.py --identity-browser` runs on Windows exercised managed sign-in, incident routing, lost response, five reviews, stale C, targeted refresh, signed evidence, revocation and logout. The pinned pytest-asyncio still emits a deprecation warning for the Windows event-loop policy fixture. |
| Workflo worker | PASS for non-hardware suite | `python -m pytest -q -rs worker/tests` at `2b96dcd6a849dd86e36520f411be565f20db5708`, 240 passed, 3 skipped. Non-root WSL Ubuntu, LF checkout, Python 3.14.4. The prior socket failures did not reproduce. Two skips require usable KVM. The privileged slice test also skipped. |
| Handrail baseline security | PASS | Frozen install, `pnpm -r build`, `pnpm -r typecheck` and `pnpm --dir tests exec vitest run security --no-file-parallelism` at `16784bee3a810cf1fcac9f4c05e0ba7a49ecfcaecbcdc1dc6f55e878aacc8c1e`. 21 files passed, 78 tests passed, 1 skipped. The skipped 10-tenant FORCE RLS check passed in a separate five-test run of `security/multi-tenant-10x5.test.ts` against a loopback PostgreSQL 18.4 cluster initialized with Handrail's migration runner. No engine source changes. |
| Gate B and independent QA and deployment | BLOCKED | The available WSL identity lacks read/write KVM access and the approved Firecracker/Jailer artifacts. The native joined rehearsal also requires fresh independently sourced deployment evidence. No external deployment or inference was performed. |
| Customer pilot, writes and production | NO-GO | Independent review, separate key custody, a fresh model evaluation and native cross-engine release qualification remain open. |

CI checked for the published parent Nexus PR #36 and companion Workflo PR #192. Results above belong to local qualification. The Nexus increment has no published CI or independent review.

Signed browser journals and fixture public keys are retained locally in `.engines/shadow-recovery-run-{1,2,3}`. The complete journal SHA-256 values in run order are `5571b78d3458a16c24afaf53f9ee97a6b8f39fc02a7acb4bd655ea4458320df0`, `2e8864c328b334f08243100f6693941239ee028eb5310aa7840dfc23c6499125` and `83cb0a86ee3c4e96d8d29e10c9e372754cd3ece23126d07a65ec8dda3d69d95b`.

## Native shadow incident

**NX-NATIVE-SHADOW · Nexus integration.** Base `71a3129df3bc8cf90fe61173a867715406151ce31a95f0258b620c8e3a22a261`. The native harness keeps the preserved [Workflo and Handrail integration pins](P12-qualification.md), Workflo `9782c2bd62de38c40d6e1b94506ea85b807cd2df` and Handrail `ca81267af969ab20611574dafdcded217d86acc0d9ac0b94820610f408862834`. These pins are distinct from the P30 regression baselines. `PG_BIN=/usr/lib/postgresql/18/bin python integration/run_pg.py --joined-local` uses disposable loopback services and a fresh evidence directory. It runs the checked-in paid-account routing red and green commits, checks the staged loopback artifact and admits one Nexus mission through native Workflo inspection and Handrail Edge previews. It exports inspection, preview and post-session target readback evidence with a local Nexus signature. Separate QA and deployment claims stay unproven. The command stops before qualifying a candidate or collecting reviewer feedback. Existing `--joined` retains its fresh external observation and KMS receipt requirements. Rollback is a revert of the integration increment without shared state or migration changes.

The historical P16 archive verifies with its supplied observer pin after making the ZIP creator metadata match the published Unix build on both Windows and Linux. `integration.verify_joined` recovered five historical reviews and nine provider checks. The same observation fails the freshness check at the current time, and appending one byte to the observed ZIP fails artifact verification. The historical assessment marks independent QA unproven. The published staging ZIP SHA-256 is `8052cc2b9bbe6342ecbb30e7efd1f1ee3739cf9384b545b53df9125a32924989`.

**Local PASS on 2027-01-02.** On non-root WSL Ubuntu with PostgreSQL 18.7, Python 3.14.4 and Node 26.13.1, `python integration/run_pg.py --joined-local` completed mission `fed35ebc-ab2c-4f5d-9b99-49bed57dc769`. The Workflo probe failed only `test_active_pro` on the original (7/8) and passed all eight checks on the pinned fix. Five packaged-service regression tests passed and the native readback check distinguished the two inspected revisions. The Nexus assessment bound Workflo inspection `04db06d9-f00f-4618-a830-97ad9904f6ee` to Handrail proposal `bf3bc0ab-5ce5-4b98-8e00-2bdd63635264` in state `observed`. Native Handrail Edge produced six previews, with five fixture rows unchanged and zero non-preview tasks. Migration replay and restore passed for 42 Nexus tables. The run made no cloud calls and issued no reviewer feedback or execution authorization.

Offline local verification matched the assessment signature, inspection and report hashes, both application reports and native target readback. A modified readback failed signature verification. Evidence is retained under `.engines/joined-local-znlu5udc`. `local-observations.json` SHA-256 is `6a0b2b9f0151520961cfab45680c2a73b1e928a75534c72f64282a08fefa0e6b`. `SHA256SUMS` SHA-256 is `0df6d091ea70abc3d10edf0217233078dccb3c339fe3786c70967d9af878daa8`. The manifest and local signer establish consistency for this disposable run. `qa` and `provider_verification` both remain `unproven`.

The changed regression suite ran `integration/p19/test_qa_rehearsal.py`, `integration/p30/test_qa_authority.py`, `integration/p29/test_independent.py`, `integration/test_assessment.py` and `integration/test_isolation.py` on Ubuntu with 63 passes. The Nexus contract check and Ruff on the changed Python files passed. The staging ZIP regression also passed on Windows. The published Nexus and Workflo P30 PR heads remain `3bac4ec92f35760a22531158389d44b48a5a8418994473f3015c55a471cdbcae` and `2b96dcd6a849dd86e36520f411be565f20db5708`. Handrail main was `7ebec730946cccf77941a1a3b69a3cabeaedf10426312eb49166789dbbb9deb0` at intake. Results here cover the local Nexus increment and historical integration pins.

### Access and evidence for an independently verified run

1. **Scoped incident and staging tenant.** Supply the ticket and red reproduction, repository and full baseline and candidate revisions, approved test suite or digest, Nexus workspace and environment, mapped Workflo project, mapped Handrail shadow tenant/environment, and authorized read-only access to the affected records through Handrail Edge. Provide separate engineer and reviewer identities. The documented case uses disposable rows and a fixed historical candidate. A new incident requires its own mapping and candidate.
2. **Workflo worker and separate QA.** Provide access to the approved x86-64 Linux worker or an operator who can run the [Gate B procedure](gate-b-handoff.md). The worker identity needs read/write `/dev/kvm`, cgroup v2 and approved jail and networking setup. Provide the Firecracker, jailer, guest kernel and rootfs pins and a release-manifest digest authenticated separately. Local WSL preflight found KVM permission denied and no approved manifest. An independently administered QA operator must run baseline and exact candidate with the approved suite in separate qualified attempts. Deliver immutable candidate bytes, raw red/green reports, signed Workflo v5 receipts and cleanup records, a signed QA decision, and trusted verification pins through a separate channel. Use the [QA bundle verifier](p19/independent_qa.py) for the pinned paid-account case. Keep the proposal, QA and release signing keys with their owners.
3. **Deployment operator and independent observer.** Supply the approved non-production release environment and scoped read access to the repository, Actions run, deployments and statuses. For the GitHub-backed delivery path supply the repository ID, workflow ID, deployment GitHub App ID and environment, deployment and successful status IDs, exact source and built artifact digest, signed build proof, and an independently signed measurement of the running digest and post-rollout health. Supply distinct builder and runtime observer public keys independently. The release operator owns deployment authorization. For the existing P14/P16 Lambda rehearsal, the observer can instead deliver a fresh `p14-external.json` and `p14-observed.zip` from [the observer utility](observe_lambda.py) plus a mission-scoped signed receipt from the qualified observer and a separately authenticated `trust.json`. If delegated, that requires a short-lived read-only staging role with the configuration and role-policy read calls used by the utility and `lambda:InvokeFunction` on the qualified, synthetic target and observer versions for health readback. The external observation window is 900 seconds and the signed mission receipt window is 180 seconds. The Lambda rehearsal alone does not populate the independent QA gate or verify a GitHub deployment status.

For the combined gate, provision the staging Nexus deployment with the separately authenticated QA key, approved suite digest and accepted plan digest. The QA operator submits a `nexus.regression.v1` signature binding the current mission version, delivery context and tested artifact. The deployment observer binds the same artifact to the qualified rollout and current health. Reviewers need fresh Handrail previews in the same tenant after the evidence is linked. The local mission uses disposable state. A supervised staging run needs a durable Nexus mission with credentials and keys provisioned by their owners.

### Fresh AWS-staged shadow review

**PASS for the native rehearsal and mission-bound AWS runtime observation, 2027-01-02.** Base `45c5078f3c0c42d2539f1856e17942eb7ab8e5f411dd25988ba6592a424a38ca`. The existing target `nexus-p14-staging-8052cc2b:1` in `ap-south-1` was active and its downloaded ZIP matched the pinned SHA-256. `python -m integration.observe_lambda` passed all nine live checks. The published `nexus-p16-observer:1` was active and its KMS public key matched the retained trust pin. Native `python integration/run_pg.py --joined` created mission `a42db976-41de-4d90-b020-c583ce7387ee`. The fresh KMS-signed observation sequence 1282 matched the new mission at review. Five separate synthetic shadow reviews agreed. Six native previews were produced, five target rows were unchanged and zero non-preview tasks were queued. Removing the observer pin staled all five reviews and blocked refresh. PostgreSQL migration replay and restore passed for 42 tables.

The first relay check rejected a signed observation about two seconds ahead of the local clock. Waiting for the signed start time while retaining the original expiry allowed the mission to proceed. The relay now handles a lead of up to five seconds by waiting and validating again before publication. A second invocation in a separate mailbox verified the updated relay against sequence 1284. The live run used the existing synthetic Lambda versions in Mumbai and disposable local engines. No new EC2 host, IAM role, key or Lambda version was provisioned.

The assessment, archived evidence and staging ZIP tests passed on Windows (24 cases), including the relay's small-lead, excessive-lead and expired-receipt checks. The Nexus contract check and Ruff on the changed Python files passed.

`python -m integration.verify_joined .engines/aws-stage-13f499861810 --observer-key .engines/aws-stage-13f499861810/mission-observer/trust.json` verified the signed export. The evidence manifest SHA-256 is `045eb83696109367cacb71ead0825d0575c755d3696b6abe505593e0a9b846ea`. The archived receipt proves an observation at the review time. The completed run still reported `qa=unproven`, `provider_verification=unproven` and `execution_allowed=false`. GitHub returned no deployment candidate for the Workflo service revision. The separately administered deployment authority and independent QA remain open. AWS confirmed nested virtualization support and Mumbai offerings for the proposed host type. No Gate B tagged SSM node was found. The separate EC2 instance inventory request returned `AuthFailure`, so account-wide host existence was not verified. [Host and IAM provisioning handoff](p19/AWS_SHADOW_HANDOFF.md)

### Authorized staging provisioning follow-up

Draft PRs #38 and #39 stack on the published journal qualification. They preserve its importable native-shadow runner and signed journal checks. Both initial PR heads passed GitHub control-plane and web checks. The stacked local targeted suite passed 33 cases, and the contract check and Ruff passed. `python -m integration.native_shadow_check` reran Workflo's 7/8 baseline and 8/8 candidate checks and observed five native Handrail record previews with zero writes.

IAM provisioning passed for two staging managed-node roles and their instance profiles, plus the evidence reader and observer relay roles. Direct policy and profile readback matched the intended scopes. An assumed reader session reran all nine live checks against the exact Lambda ZIP. An assumed relay session returned KMS observer receipt 1289 for the existing rehearsal challenge, and offline verification passed. No new deployment or business action was issued. EC2 host provisioning remains blocked by the account's `AuthFailure` responses on image, VPC and subnet inventory and the absence of an approved AMI and network inputs. Signer custody, hardware qualification, independent QA and provider verification remain open. [Exact access and provisioning status](p19/AWS_SHADOW_HANDOFF.md)
