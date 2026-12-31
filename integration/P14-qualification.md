# P14 · External synthetic staging · 31 December 2026

Parent Nexus commit a55b6ab4d4ec89d52cee9379ef21516c2566f1f7048d12afa095b644df85d4e0. Production NO-GO. Separate staging function only. No engine or database schema migration.

## Provider and artifact

AWS Lambda, ap-south-1 (Mumbai), private IAM invocation, function nexus-p14-staging-8052cc2b, published version 1. Python 3.12, 128 MiB, three-second timeout. No function URL or event source. Dedicated execution role with no attached or inline permissions. No customer data, persistence, integrations, environment secrets, VPC attachment or model calls. Only the fixed P13 Python file and a minimal handler are packaged. Version 1 remains available for authorized staging retesting. The temporary private S3 transfer bucket was removed after upload.

* Application revision 59f004f4fcde9de10f0945e3a05e0e963117a07dff1bfe01089151dcedd0a6f7.
* Application digest 791c2cecaa97853bbb19d5b7ba9d577598abbfccf0b571b946e1b06d343d810f.
* Deterministic ZIP SHA-256 8052cc2b9bbe6342ecbb30e7efd1f1ee3739cf9384b545b53df9125a32924989.
* AWS CreateFunction published version 1 with the corresponding CodeSha256. A separate GetFunction call read the qualified version, downloaded the package using the provider's temporary download URL and compared every byte with the locally generated ZIP. The download URL was not retained.
* Nine RequestResponse invocations targeted the immutable version, with health, active Pro and enterprise, free, trial, cancelled and invalid subscription checks. The runtime-reported source digest and version matched. All calls returned HTTP 200, no function errors and expected results. IAM policy lists and event source list were empty. GetPolicy for the qualified version and GetFunctionUrlConfig returned ResourceNotFoundException as expected.

Separate acquisition and package verification use authenticated AWS API responses. The same connected account controls deployment and observer access. These are not AWS-signed attestations, independent operator key custody or hardware isolation qualification. The archive records the readback and signed Nexus QA association. Keep external rollout information separated from Workflo service CI and production QA.

## Joined acceptance

Reproduce the defect and fix through the pinned Workflo probe on two fresh copies (7/8 and 8/8). Read affected standard tiers from old app. Run the fixed service locally for continuity and link the actual remote AWS receipt (verified against a fresh provider package and invocation responses). Reject stale evidence, source/package mismatches, a missing published version or incomplete checks before the joined run. The AWS observation is historical and associated with the signed regression, not an execution grant. Nexus uses the unchanged Workflo service CI binding, local service observer and native Handrail staging. Browser review five individual previews; require zero target mutations and no non-preview work. Separate roles enforce review authority and source identity. Preserve independent QA as unproven.

## Reproduction

Use P13 prerequisites. The repository includes a deterministic package builder and read-only observer utility, which can be run by an authorized independent operator using boto3. Credentials stay outside Nexus. Do not introduce function URLs or broader role policies.

```sh
python -m integration.lambda_package /tmp/nexus-p14.zip
# Publish the package as an immutable version of the private staging Lambda.
# Reacquire evidence with an authorized read-only/InvokeFunction principal:
python -m integration.observe_lambda nexus-p14-staging-8052cc2b 1 /tmp/p14-observed
export NEXUS_EXTERNAL_STAGE_EVIDENCE=/tmp/p14-observed
npm run build
python integration/run_pg.py --joined
python -m integration.verify_joined .engines
```

Use a fresh observation (maximum 900 seconds) and dedicated output directory. The host-side observer utility is supplied for reproducibility. The actual P14 acquisition used separate authenticated AWS connector calls. CI runs existing contract, fixture and synthetic unit tests only. No cloud credentials in hosted CI.

Offline verification requires independently authenticated Nexus/QA keys and compares report and downloaded ZIP to exact Git source and signed hashes. Screenshots, raw provider observations and checksums by themselves are not trust anchors. No production deployment, autonomous repair, external inference or customer writes.

Rollback by stopping the synthetic rehearsal and restoring P13 together with its API and console. Preserve signed exports. Remove the dedicated Lambda and role if staging is no longer needed, after checking no consumers. Do not delete shared cloud resources.

## Observed P14 qualification

65 targeted Python tests and 46 PostgreSQL integration checks passed; schema upgrade/replay and logical restore of 42 tables passed. Node tests (2) and production build passed. Native authenticated browser journey: six real Handrail previews (five individual review slots), five agree / zero disagree / zero stale / zero pending, five unchanged target rows, zero non-preview tasks. Offline verification passed and independently tampered report and ZIP each failed verification. Post-review AWS qualified-version readback remained Active with identical CodeSha256; health and active Pro routing both passed. The post-review observations are supplemental and not part of the earlier signed QA association. The initial post-review invocation with a wrong request shape correctly returned invalid_request; the corrected request succeeded.
