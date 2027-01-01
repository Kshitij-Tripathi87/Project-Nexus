# P19 · Gate B provisioning evidence

2027-01-01 IST · **BLOCKED**. Nexus parent 82b77afc6de05737552b9d1bb3785e8c2829f1ec5e9adc7f1bb502fa95ae475a. Workflo 9782c2bd62de38c40d6e1b94506ea85b807cd2df, worker and schema matched tracked source.

## Live AWS observations

Redacted operator summary, not a signed AWS attestation. The first connection required authentication. The connected AWS Core session returned the following results for ap-south-1. No billing, policy, network or compute changes were made.

| Request | Actual result |
|---|---|
| STS GetCallerIdentity | Assumed role |
| Free Tier GetAccountPlanState | FREE, ACTIVE |
| SSM DescribeInstanceInformation | Zero managed nodes returned, including unfiltered lookup |
| SSM GetParameter | Public Amazon Linux 2023 x86_64 AMI lookup succeeded for dry run only |
| EC2 DescribeInstanceTypeOfferings | m8i.large listed regionally. Absent from free-tier-eligible instance types. Capacity and account eligibility unconfirmed |
| EC2 DescribeInstances, DescribeRegions, DescribeAvailabilityZones, DescribeVpcs, DescribeSubnets, DescribeSecurityGroups | AuthFailure, including a filtered subnet retry |
| EC2 RunInstances DryRun=true | One m8i.large with nested virtualization enabled, no subnet, returned VPCIdNotSpecified reporting no default VPC. Launch permission unproven |
| EC2 CreateVpc DryRun=true | DryRunOperation. Permission check succeeded. No VPC created |
| CloudFormation ValidateTemplate | Success, six parameters for [runner.yaml](runner.yaml), SHA-256 7e104ab0f1ccf493de63b4bec15f1b239d0147cb765e2c6c2580931d8a5a4824 |

US East (N. Virginia) and US West (Oregon) inventory requests encountered explicit organization policy denies. Do not work around these restrictions. Mumbai AuthFailure remains unresolved. A plan upgrade is not an established remedy. Account administrator should verify regional account activation and EC2 access with AWS Support and retain request IDs on retry. Require successful readback of VPC, subnet, security groups and instances before spending.

## Disposable preflight host

CloudFormation syntax validation does not establish deployability. This is a proposed **probe**, with no mission, signing rights or guest workload. The current account lacks verified inputs. Before deploying:

1. Confirm billing authorization, a supported zone and owner approval for nested KVM. Require an isolated IPv4-only private subnet without an internet route, dedicated private SSM and ssmmessages endpoints with private DNS and a dedicated endpoint security group. The stack adds one inbound HTTPS rule to that group from the probe group. Review that change and confirm no other attached services. Use a dedicated minimal SSM profile. Do not pass customer, QA or model secrets.
2. Pin a reviewed x86_64 EBS image with /dev/xvda root, cloud-init, systemd, Python 3.11+, SSM Agent, nft, cgroup v2, KVM modules and a workflo user with KVM access. Install the root-controlled /opt/nexus/integration/p17/host_preflight.py (SHA-256 d1980413db716153df9614332c497ede837fecab7d97d2e70155e32db0c74ae5) and /opt/workflo/release.json with the four separately approved artifacts. Supply the manifest SHA-256 from independent release custody. Never derive approval from the deployed host.
3. Review a change set with all six inputs. Repeat RunInstances DryRun against the approved subnet and profile. Require DryRunOperation. Arrange independent teardown before launch. User data schedules guest shutdown after 45 minutes, which cannot bound cost if user data or the host fails. Delete the stack after collection and verify removal of instance, EBS, ENI and ingress rule.
4. Retrieve /var/log/nexus-preflight.json over SSM, check cloud-init exit, worker identity and the EC2 nested virtualization setting. A missing report or any failed check blocks progress. Do not run untrusted code on the probe. Require separately reviewed production worker configuration, isolation from management credentials and independent host observation for all four lifecycle tests in the [qualification procedure](../p18/README.md).

## Local evidence

[Host preflight](preflight.json) exited 2. [Native Workflo boot tests](boot.txt) skipped all three cases. No mocks were substituted. Reproduce using the [P18 commands](../p18/README.md). Historical archive negatives were rechecked and P18 intake rejected the legacy pins with exit 8. No guest boot, isolated change, independent QA, deployment, new Handrail reviews or target mutations occurred. Gate B and release remain closed.

## Development continuation · shadow only

The [Workflo change](https://github.com/Kshitij-Tripathi87/workflo/pull/181) at 596ff7bcca1bfec6c592c4e4569a6dedf1b4faa3 adds scoped admission and a nonzero Jailer identity. The scheduler pin and expected grant must be installed independently of the job. The replay ledger is local to one host. The [worker job](https://github.com/Kshitij-Tripathi87/workflo/actions/runs/53083024976/job/164376959021) recorded 195 passed, 3 skipped in the host suite after correcting listener teardown. That suite includes test doubles. These results do not qualify the hardware. Local no-double checks used actual signatures, a 16-way SQLite race and capability discovery. AF_UNIX was denied in the local sandbox. The unmodified socket ownership test passed in Linux CI.

### Reproduce the runner layer

Use a full Workflo clone containing the exact PR commit and run from this Nexus checkout. Build as an unprivileged user.

```sh
python -m integration.p19.image_layer /path/to/workflo /tmp/runner.tar
sha256sum /tmp/runner.tar
mkdir -m 700 /tmp/runner-inspect
tar -xf /tmp/runner.tar -C /tmp/runner-inspect
(cd /tmp/runner-inspect && sha256sum -c opt/workflo/SHA256SUMS)
```

Two builds matched SHA-256 1828d1ac8d7b033e28c55eba0f41a33f907ce7386e069ac587d0a53bfd1013e2. The 50-file tar has root ownership metadata, the P17 preflight, worker and schema Python sources, revision, tmpfiles configuration and checksums. Imports were verified from the extracted tree with the development environment's dependencies. No host credentials, models, release authority or application fix is included.

This is an overlay, not a bootable AMI. Image engineering must independently review the source, add it to the approved disposable Linux base and install locked dependencies, reserve dedicated identities, run systemd-tmpfiles, supply the four approved release artifacts and separately validate their manifest. Use /opt/workflo/python in the private runner's Python environment. The admission database belongs on durable local storage. Do not bake replay state or trust keys into the image. Do not launch the probe until AWS and image approvals are complete.

### Reproduce the actual application checks

Use a non-root Linux account, the Nexus Python dependencies and full Git history including the original synthetic revisions. No AWS access or model inference is required.

```sh
python -m pytest -q integration/p19/test_qa_rehearsal.py
python -m integration.p19.qa_rehearsal integration/p19/evidence --archive --verify-key c8df0d27ace83a08a21295e8893a1a3f0cdab2d89271d317a9bc19f1c53d18b0
d=$(mktemp -d)
key=$(python -m integration.p19.qa_rehearsal "$d/results")
python -m integration.p19.qa_rehearsal "$d/results" --verify-key "$key"
```

The [original report](evidence/before.xml) contains one expected active Pro failure and seven passes. The [corrected report](evidence/after.xml) contains eight passes. The [signed statement](evidence/receipt.json) binds both deterministic ZIPs, the test suite and both reports. Hostname and trailing spaces were normalized before signing. The verifier reconstructs exact historical archives from Git in archive mode. A fresh invocation generates a new ephemeral key after both non-root test processes exit. The verifier rejects another key, modified input ZIPs, altered reports, suite or statement, and substitution of original code as the candidate. The test runs pinned routing code extracted from ZIPs. It does not run a cloud handler or accept arbitrary source. Local process separation is not independent administrative custody.

### Separate hardware evidence path

```sh
python -m integration.p19.independent_qa "$BUNDLE" --pins "$OPERATOR_PINS"
```

Install the Workflo schema first. Supply every P18 input plus before.v5.json and after.v5.json. Add before_runner and after_runner expectations to the independently provisioned pins. Both QA executions must share a separately controlled QA worker and key, distinct from the coding host and its key, release signer and QA decision key. Require separate attempts, receipts and sandboxes. The snapshot digest is sha256: followed by the ZIP hash. Each QA worker must attest the canonical evidence manifest defined in independent_qa.py, including mission, tenant, grant, worker receipt digest, report, artifact, stage and suite. Both runs must be clean. The first must report fail and the second pass. The signed QA decision follows both receipts within the grant window. Match is offline consistency only.

The development archive was rejected with exit 8. No real signed microVM pair was available to test positive acceptance. Producer integration, independent key custody, revocation and cross-host replay protection, hardware lifecycle and isolation review, and a newly generated change remain open. No authority for deployment, customer data access or repair is granted.

## P19.1 through P19.6 · local development qualification

Pinned Workflo [1bc0437](https://github.com/Kshitij-Tripathi87/workflo/commit/1bc0437e4316c8af100bc1ea4222e65a8c9b88a1). [Local test output](evidence/development.log.txt). The new layer supersedes the 50-file build above. Its 52 files produced identical tar SHA-256 b7bbc775f3e1fcf6a0a4f2cc90414df7099c6435eef15f260df7dcd0c1843f06 twice. The trusted scheduler needs the asyncpg extra. Do not put scheduler credentials in the guest.

Run under an unprivileged Linux identity with Python 3.12, the Nexus integration dependencies, PostgreSQL binaries, Playwright and Chromium. Use full clones including the two historical synthetic commits. From the Nexus root:

```sh
export WORKFLO_ROOT=/absolute/path/to/workflo
export PG_BIN=/absolute/path/to/postgresql/bin
export CHROME_PATH=/absolute/path/to/chromium
export P19_SCREEN_DIR=$(mktemp -d)
npm ci --ignore-scripts
npm run build
bash integration/p19/qualify.sh
```

The launcher creates and stops a private loopback cluster and deletes its own temporary database. Omit P19_SCREEN_DIR for API-only checks. The two experiments share a disposable cluster but have separate authorities. They do not dispatch a guest.

1. Workflo's online scheduler signs a separate grant domain and checks key revocation during issuance and consumption. Twelve PostgreSQL clients with separate local ledgers compete for one grant. The test reopens the connection, checks lost-response reconciliation and rejected replay, revokes a second grant's key, then confirms the database state survives a restart. This does not test multi-host failover or stale backup restoration.
2. The Workflo source transformer receives only the pinned original bytes and requested priority plans. Its single-edit search parses the routing predicate and writes proposed bytes to stdout under a non-root interpreter with CPU and address-space limits. It does not import target code. It reproduced the historical fix exactly. This is a specialized transform without a model, VM or general-purpose agent.
3. A separate development process tests the exact generated ZIP and original via the pinned suite. Only known synthetic source is executable. It signs both reports after tests exit. The launcher retains the two ephemeral public keys outside the proof. The same operator controls both processes. This is insufficient for independent administrative QA.
4. A local coordinator creates a real mission on a synthetic local-only binding with no native engines attached. The authenticated detail endpoint exposes the signed rehearsal only in synthetic mode. Tamper, scope mismatch, revoked binding, cancelled mission, expired plan, reused key and non-synthetic registration fail closed. The native joined integration also has an opt-in NEXUS_P19_WORKFLO checkout path. Its external staging journey was not run here.
5. The console shows the proposal, regression delta, receipt digests and missing independent QA. Normal assurance, export, approval and dispatch remain unchanged. The sidecar does not survive disposal of the rehearsal. Remove the opt-in setting to disable the native rehearsal.

No AWS calls are required by qualify.sh. Production remains blocked pending independent host qualification, signed hardware receipts, independent custody, real separated runners and recovery qualification. No customer access or agent execution rights were added.
