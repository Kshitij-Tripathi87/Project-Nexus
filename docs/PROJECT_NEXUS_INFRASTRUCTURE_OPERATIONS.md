# Project Nexus — Infrastructure, Deployment & Operations Specification

**Version:** 1.0-draft · 27 December 2026 · **Status:** Proposed lean India-first hybrid deployment. Not an applied cloud configuration.

## 0. Strategy and cost posture

Nexus is a hybrid system: managed product/control plane with customer-hosted Workflo execution runners and Handrail Edge close to target systems. This reduces fixed compute requirements and keeps repository and target access within customer boundaries.

The original <$50/month cloud goal may be achievable only for a constrained low-traffic control-plane experiment. It is not a verified complete production budget for Postgres, backups, evidence storage, KMS, monitoring, strict KVM runners, models, support and recovery. Customer-owned runner shifts compute cost; it does not eliminate security and operational obligations. Never weaken KVM, key custody, backups, RLS or evidence verification to hit a budget.

## 1. Environments and side-effect boundaries

| Environment | Purpose | Data | Allowed side effects |
|---|---|---|---|
| Local development | Feature work | Synthetic only | Local fake target only |
| CI | Build/test/security/evals | Synthetic fixtures | Disposable dependencies |
| Demo | Founder/pilot walkthrough | Synthetic tenant/database | Synthetic writes, labelled demo |
| Shadow pilot | Observe integrations and action previews | Approved, minimised customer metadata | No customer target writes |
| Staging | Production-like qualification | Synthetic or approved test data | Explicit staging-only actions |
| Limited live pilot | Contracted narrow production use | Customer data with documented scope | Allowlisted typed operations, human approval |
| Public beta/GA | Commercial service | Contract-governed customer data | Approved feature manifest only |

Do not copy production secrets, signing keys or unminimised customer data into local/CI/demo environments.

## 2. Logical network topology

```mermaid
flowchart TB
 USER[Browser / CLI] --> WAF[DNS + TLS + WAF / rate limiting]
 WAF --> WEB[Web App]
 WAF --> API[Nexus API / BFF]
 subgraph CLOUD[Managed control-plane network]
  API --> DB[(Private Postgres: Nexus schema)]
  API --> OBJ[(Encrypted evidence/object store)]
  API --> SEC[Secrets + KMS]
  WORKER[Nexus saga/projection workers] --> DB
  WORKER --> WFCP[Workflo API]
  WORKER --> HRCP[Handrail API]
  OBS[Telemetry] --> MON[Metrics / logs / traces / alerts]
 end
 subgraph CUSTOMER[Customer boundary]
  RUNNER[Workflo runner — outbound only]
  subgraph VM[Fresh Firecracker/KVM guest]
   AGENT[Agent + code + tests]
  end
  RUNNER --> VM
  EDGE[Handrail Edge — outbound only] --> TARGET[Typed target API/function]
  TARGET --> LEDGER[(Target operation ledger)]
 end
 RUNNER --> WFCP
 EDGE --> HRCP
 API --> OBS
 WORKER --> OBS
```

### 2.1 Mandatory network rules

- Public ingress reaches web/API only. No public DB, queue, runner management, host KVM or signer endpoints.
- Database, object storage, secrets and telemetry backends remain private.
- Workflo runner and Handrail Edge initiate outbound authenticated control connections; no inbound public management port.
- Guest egress default-deny. Dependency preparation is a distinct approved stage with allowlisted destinations, time/byte caps and provenance.
- Block metadata, link-local, private, control-plane and management address spaces from guest/browser/MCP tools by default.
- Re-resolve DNS and validate destination IP on connection/redirect to resist DNS rebinding and SSRF.
- Browser and HTTP/MCP connectors use named origin allowlists and redirect/download controls.
- Admin uses short-lived identity and MFA; no shared static SSH credential.

## 3. Runtime topology

### 3.1 Managed control plane

Minimum services: web serving tier, stateless API, durable saga/projection worker, private PostgreSQL, encrypted object storage, secrets manager, production KMS/signing service where required, telemetry/alert pipeline and CI/CD registry. Avoid Kubernetes for the first solo pilot unless existing deployment constraints require it. Start with a small managed container deployment or VM and managed Postgres only after measuring cost, durability and operations. Do not call a single host HA.

### 3.2 Workflo customer runner

- Customer-owned Linux x86_64 host with KVM capability, enrolled by key proof.
- Firecracker/jailer artifacts and kernel/rootfs/guest pinned by digest.
- Fresh VM and scratch disk per untrusted task.
- Customer owns host patching/capacity; support boundary documented.
- CPU/memory/PID/disk/I/O/time/effect limits enforced by host supervisor.
- Network default-deny, including metadata/private/control plane.
- Outbound-only channel, heartbeat, lease/fencing and key rotation.
- Host teardown credential is distinct and inaccessible to guest/agent.
- Host qualification is periodically renewed; runner self-claim does not prove KVM compliance.

### 3.3 Handrail Edge

- Runs in customer network near target DB/API.
- Outbound-only authenticated channel; no public inbound control interface.
- Narrow action adapters and target credentials scoped to registered function/resource set.
- No arbitrary shell/SQL/agent endpoint.
- Target-side operation ledger and readback support idempotency/reconciliation.
- Edge health and policy watermark gate new action assignment.

### 3.4 Isolation profiles

| Profile | Purpose | Production claim |
|---|---|---|
| `metadata-readonly` | Trusted metadata adapters | No arbitrary code execution |
| `dev-local` | Developer synthetic tasks | bwrap/container only; dev profile |
| `ci-test` | Disposable CI workload | CI evidence only, not production isolation |
| `customer-strict-kvm` | Untrusted source/build/test | Production eligible only after Workflo Gate B qualification |
| `browser-isolated` | Browser agent | Separate browser profile qualification |
| `target-observer` | Read-only probes | Named allowlist, no write credential |

If strict KVM is required but unavailable/unqualified, reject/defer. Never silently downgrade to Docker/bwrap. Alternative runtime provider would be a separate assurance class and evidence contract.

Firecracker relies on Linux KVM. Qualify actual hardware/instance type, kernel, jailer, network and cleanup. Do not infer that cheap/burstable virtual compute supports nested/KVM workloads or claim physical failover from two workers on one host. For pilot, customer-owned qualified hosts are a sensible starting point when an approved hosted KVM pool is not available.

## 4. Region and data residency

India-first region is a preference, not a pre-verified availability claim. Confirm chosen AWS region/service support, managed DB, object storage, KMS, networking, logs and any AI inference endpoint. Check model-provider region/retention and data transfer. Do not promise that every provider is available in the same India region.

| Class | Example | Routing rule |
|---|---|---|
| Public | Open-source docs | Allowed route subject to licensing |
| Internal | Project metadata | Approved provider/region under tenant policy |
| Confidential | Private code, logs, runbooks | Local by default; cloud only with explicit opt-in and minimisation |
| Restricted | Secrets, credentials, production-sensitive payload | Never send to general model provider |

## 5. Infrastructure as code and release pipeline

### 5.1 IaC rules

- Versioned IaC, protected branch and separate environment/account state.
- Review plan before apply; production/network/key changes require explicit approval.
- Immutable image digest; no mutable `latest` for production.
- No secrets in state, outputs or plans.
- DB deletion protection, encryption, final snapshot and backup/PITR explicitly configured.
- Private subnets and security-group allowlists are explicit.
- IaC provisioning alone does not qualify KVM isolation.

### 5.2 Delivery pipeline

```mermaid
flowchart LR
 PR[PR] --> BUILD[Build / lint / types / unit]
 BUILD --> SEC[Secret / SAST / dependency / SBOM]
 SEC --> INT[Contract / PG RLS / integration / eval]
 INT --> ART[Immutable signed artifact]
 ART --> STAGE[Staging deploy]
 STAGE --> SMOKE[Smoke / migration / backup restore checks]
 SMOKE --> EVID[Candidate evidence bundle]
 EVID --> HUMAN[Release review]
 HUMAN --> CANARY[Controlled canary]
 CANARY --> MON[Metrics / incident monitor]
 MON --> REL[Approved rollout]
```

Green CI is one input, never a release authorisation.

## 6. Database, artifacts and keys

### 6.1 PostgreSQL

- Private endpoint, TLS, encrypted volume, backup/PITR, alarms.
- Separate migration owner, Nexus runtime, reporting/read-only and break-glass roles.
- Runtime not superuser/owner/BYPASSRLS; FORCE RLS on tenant rows.
- Tenant context transaction-local and cleared before pooled connection reuse.
- Additive ordered migrations; fresh/upgrade/restore tests, lock/timeout strategy and rollback plan.
- No cross-engine writes or distributed transaction assumption.

### 6.2 Evidence/object storage

Private encrypted bucket/container; scoped signed URLs; bounded download; allowed media types; SHA-256 validation; opaque object names; retention/deletion rules; no PII in object key. Record digest, media type, bytes, producer, classification and evidence ID in DB. Quarantine orphan objects rather than auto-attach.

### 6.3 Key hierarchy

Distinct key purposes: human session signing, tenant data wrapping, Workflo runner assignment, Workflo execution receipt, Handrail action/approval receipt, audit export, provider/webhook secret wrapping. Each has issuer/audience/algorithm/key ID/activation/expiry/rotation/revocation/trust anchor. No shared signer across engines. Production private keys in approved KMS/HSM/protected signer; dev file signer never production.

## 7. Secrets and identity operations

- OIDC issuer/audience/callback per environment.
- Short-lived workload identity or service token; separate audiences/scopes.
- Secret references injected only into authorised trusted process; no production `.env` image.
- Connector OAuth token encrypted and tenant-scoped.
- No provider API key or target DB password in agent task/context.
- Rotation overlap and revocation are tested.
- Break-glass requires MFA, expiry and incident ticket.
- Audit secret reads, token issue, grants, key rotation/revocation.

## 8. Schedulers and automation cadence

| Job | Trigger | Proposed pilot cadence | Failure behaviour |
|---|---|---|---|
| CI/security/SBOM | PR/push/release | Every PR + scheduled dependency review | Block on policy critical/high |
| Workflo runner heartbeat | Connected runner | 10–20 sec | Mark stale, stop new claims |
| Workflo lease renewal | Active task | 10–15 sec / protocol value | Fence old epoch after expiry |
| Workflo lease reaper | Scheduler | 15–30 sec | Inspect process/VM, quarantine/reconcile |
| Handrail Edge heartbeat | Edge connection | 10–30 sec | Stop new assignments if stale |
| Handrail approval expiry | Scheduler | 1 min | Expire, never auto-approve |
| Outbox dispatcher | Continuous | Poll/notify | Bounded retry + dead-letter |
| Target reconciliation | Ambiguous ACK + periodic | Immediate then 1–5 min | Unknown remains visible and alerted |
| Evidence orphan scan | Scheduler | Daily | Quarantine orphan |
| Usage reconciliation | Scheduler | Daily | Hold invoice meter on mismatch |
| Backup monitor | Provider/scheduler | Continuous/daily | Alert and block launch on gap |
| Restore rehearsal | Pilot/release | Monthly/before major release | Block release if fail |
| Key review | Governance | Quarterly and personnel/vendor change | Revoke stale access |
| Access review | Governance | Quarterly | Remove excess/stale permissions |
| Vulnerability review | Governance | Weekly/advisory | Incident for exploited critical |
| Model spend guard | Every inference | Per request | Stop optional model at hard cap |
| Memory expiry/delete | Event + scheduled | Daily and on request | Retry and report state |
| Eval drift check | New profile + scheduled | Every candidate, weekly | Block profile promotion |

Cadences are proposed starting points. Tune after measuring; do not claim jobs exist until implemented and observed.

## 9. Observability and incident operations

Three telemetry planes: operational (latency, queue, DB, runner/Edge health); security (auth, roles, denials, keys, policies, tenant anomalies); execution/evidence (mission/step/run/proposal/action IDs, digests, event sequence, receipt verification).

Alerts: cross-tenant attempt; unknown/revoked signer; suspected QA false pass; lease/fencing mismatch; teardown residue; target unknown; stale Edge policy; outbox lag/DLQ; backup/restore failure; KMS outage; model spend anomaly/egress denial; evidence digest mismatch.

Runbooks must cover tenant data leak, runner compromise, KVM escape suspicion, receipt signer compromise, target mutation anomaly, stuck reconciliation, DB outage, model provider incident, lost Edge, evidence corruption and usage/billing mismatch. Each includes owner/severity, containment/stop action, scope, evidence, recovery, communication and postmortem.

## 10. Backup, restore, RPO/RTO

Define numerical RPO/RTO before external pilot. Do not claim achieved until measured. Restore exercise includes DB, objects/evidence references, outbox/inbox, secrets/key refs and projections. After restore, reconcile Nexus mission state with Workflo/Handrail native sources because saga projections can lag independent engines.

## 11. Lean-pilot cost controls

Cost categories: control-plane compute/ingress; Postgres/backups; artifact storage/egress; logs/traces; KMS/secrets; customer runner/Edge; model tokens; Git/CI/observability providers; support/security operations.

Rules:
- Per-tenant/mission/agent token and cost limits.
- Local model only after measured task-quality benchmark on target hardware.
- Avoid unbounded logs and full-source model upload.
- Evidence retention tiers and deletion policy.
- Use event counters/rollups instead of heavy analytics on OLTP.
- Consolidate services only where security and scaling permit.
- Customer strict runner is the initial cost-shift mechanism.
- Use [AWS Pricing Calculator](https://calculator.aws/) for actual region/service/traffic; include runner, model, support and recovery costs.

## 12. Release qualification checklist

- [ ] Region/service availability checked.
- [ ] Network zones and firewall reviewed.
- [ ] DB role/RLS/PITR/backup verified.
- [ ] Restore test and measured RPO/RTO.
- [ ] Private encrypted object storage and digest validation.
- [ ] KMS/key custody/rotation/revocation verified.
- [ ] Customer runner enrolled and strict KVM qualified.
- [ ] Two physically distinct hosts tested if failover is advertised.
- [ ] Edge outbound-only, policy watermark and target ledger tested.
- [ ] QA false-pass/malformed fixtures pass.
- [ ] Outbox/inbox crash/replay tests pass.
- [ ] Monitoring, alerts, support and runbooks tested.
- [ ] Model provider region/retention/egress terms approved.
- [ ] Security/privacy review complete.
- [ ] Separate demo/shadow/live action flags and kill switch tested.

## 13. References

- [Firecracker production host setup](https://github.com/firecracker-microvm/firecracker/blob/main/docs/prod-host-setup.md)
- [Firecracker jailer](https://github.com/firecracker-microvm/firecracker/blob/main/docs/jailer.md)
- [Firecracker getting started](https://github.com/firecracker-microvm/firecracker/blob/main/docs/getting-started.md)
- [AWS Regions](https://aws.amazon.com/about-aws/global-infrastructure/regions_az/)
- [AWS Pricing Calculator](https://calculator.aws/)
- [OpenTelemetry](https://opentelemetry.io/docs/)
