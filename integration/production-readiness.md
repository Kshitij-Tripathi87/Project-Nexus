# Pilot-to-production assessment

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
