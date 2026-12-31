# P18 · Paid-account routing incident

**NO-GO.** This run stopped before guest boot. No candidate was generated, deployed or submitted for review. No target writes or execution grants were issued. The verifier has no authority to open the gate.

| Check | Result | Retained evidence |
| --- | --- | --- |
| Local Linux worker prerequisites | BLOCKED | [Host probe](preflight.json) lacks KVM, cgroup v2 controls, nft and approved manifest/digest. No approved Firecracker or Jailer pair available. |
| Pinned Workflo boot suite | NOT RUN | [All three skipped](worker-tests.txt). Even successful fixture boots would require separate production qualification. |
| Normal exit, cancellation, timeout, worker restart and cleanup | NOT RUN | Requires approved worker host and independent review. |
| Isolated proposal and independent QA | BLOCKED | No worker output or independently signed QA result. No positive P18 bundle tested. |
| P17 synthetic archive | PASS for historical consistency only | [Offline result](historical.json) records five agreements, eight passing controls after a pre-existing fix and nine earlier Lambda checks. No live AWS health assertion. |
| Negative controls | PASS for archive inputs | [Rejections](archive-check.txt). A P16 trust file also failed P18 intake with exit 8. This does not test valid signed P18 bundles or their expiry. |

Baseline Nexus 6f476a6f3fcee90bcff0a0f305e231366d87c24b15b4a2899a91879b39db2eca. Workflo worker and schema 9782c2bd62de38c40d6e1b94506ea85b807cd2df. Mumbai Systems Manager returned no matching tagged worker in the lookup. EC2 inventory returned AuthFailure. Availability elsewhere is unknown.

## Reproduce the checks

Use the P17 integration environment with the pinned schema installed, the archived evidence under .engines and an independently validated observer key. The archive is private and excluded from Git. Run from the Nexus root with the virtual environment active.

```sh
python integration/p17/host_preflight.py
(cd .engines/workflo && PYTHONPATH="$PWD/worker/src:$PWD/packages/workflo-schema/src" PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -p no:cacheprovider -q -rs worker/tests/integration/test_kvm_boot.py)
python -m integration.verify_joined .engines --observer-key .engines/p16-trust.json
python -m integration.p18.check_archive .engines
```

The first command exited 2 here. Pytest exit zero with skips is insufficient. Archive verification checks the actual eight named cases and requires the original active Pro assertion to return standard instead of priority. It never imports the candidate.

## Handoff for a real run

1. Release engineering must supply an approved disposable worker, a separately authenticated manifest digest and pinned Firecracker, Jailer, guest kernel and rootfs. Verify KVM access under the worker identity. Retain host identity, resource limits, jail and network policy, guest boot evidence and post-exit process, mount, socket, network and cgroup inventories for all four lifecycle cases. Stop on residue or missing evidence. Obtain independent review before signing Gate B.
2. Only after approval, issue a short-lived grant scoped to the mapped tenant, mission, project, original revision and tier.py. Supply the failing case and original input alone. Keep historical fixed source, deployment credentials and QA keys outside the guest. Require a worker-generated change and signed output binding.
3. QA under separate custody must independently unpack the exact candidate ZIP in a qualified environment and run the pinned suite against original and candidate. Retain both XML reports and the exact ZIP. Reject changed suites, stale receipts, swapped artifacts and any missing cleanup proof. Repeat those negatives with real signed inputs before acceptance.
4. Run the intake below. Independently observe the deployed digest and require five fresh Handrail shadow reviews and unchanged target readback before reporting a new outcome. Never carry forward historical approvals.

## Proposed offline intake contract

```sh
python -m integration.p18.verify_change "$BUNDLE" --pins "$TRUSTED_PINS"
```

Use a read-only local directory of regular files. Obtain pins independently of the bundle. The pins JSON contains worker (nexus.isolation.Expectations), tenant, mission, qualification and grant_digest (sha256: plus lowercase hex), gate_expires and grant_expires (Unix seconds), release_key and qa_key (hex Ed25519 public keys). Validate tenant mapping, grant scope, revocation and administrative separation outside this tool. Different keys alone cannot establish independent custody.

Required inputs are gate.json, worker.json (Workflo v5 DSSE), candidate.py, candidate.zip, before.xml, after.xml, change.json and qa.json. For the three new JSON sidecars use the exact fields in [verify_change.py](verify_change.py) and a hex signature over the UTF-8 Nexus canonical object excluding signature. Use [package_candidate](../lambda_package.py) for deterministic packaging. The raw gate and worker bytes are hashed into both change and QA statements. Signers and producers for the new sidecars still require integration and qualification. Exit 8 rejects invalid input. A match establishes consistency only. Neither outcome confers execution permission or production qualification.
