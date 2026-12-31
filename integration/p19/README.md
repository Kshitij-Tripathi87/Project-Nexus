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
