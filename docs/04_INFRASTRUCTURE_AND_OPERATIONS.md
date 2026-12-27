# 04 · Infrastructure & Production Operations
**Version:** 1.0 · **Deployment strategy:** hybrid, customer-controlled execution; production trust gates pending

## Topology
```mermaid
flowchart LR
 Browser[Customer browser / CLI] --> WAF[TLS ingress / auth / rate limits]
 WAF --> Nexus[Nexus API + saga + workers]
 Nexus --> NDB[(Nexus Postgres database)]
 Nexus --> Obj[(Encrypted evidence object store)]
 Nexus --> WAPI[Workflo API]
 Nexus --> HAPI[Handrail control plane]
 WAPI --> Runner[Customer runner pool]
 Runner --> KVM[Firecracker/KVM worker host]
 HAPI --> Edge[Outbound-only Handrail Edge]
 Edge --> Target[(Customer target DB)]
 Secret[Secret/KMS control] --> Nexus
 Secret --> WAPI
 Secret --> HAPI
 Monitor[Logs / metrics / tracing / alerts] --- Nexus
 Monitor --- WAPI
 Monitor --- HAPI
```

## Environments and effect boundaries
| Environment | Source execution | Target action | Qualification |
|---|---|---|---|
| Developer laptop | static analysis / mock / explicitly labeled development runtime | synthetic fixture only | no production claims |
| CI disposable | dev isolated fixture, unit/integration contract tests | synthetic PostgreSQL container | automated |
| Pilot demo | bounded Workflo development run, signed evidence only if actual verifier validates | synthetic five-record repair | manual + automation |
| Customer shadow | approved read-only observation only | **zero mutations** via DB role & Handrail server lock | partner agreement and G6 |
| Production strict | fresh qualified KVM guest only | denied until **independent G7** authorization | blocked pending gates |

## Networking
Public inbound only to HTTPS gateway; private control-plane workers/databases/object storage. Keep Nexus, Workflo and Handrail separate runtime identities and trust zones. Handrail Edge establishes outbound mutual/authenticated HTTPS; no inbound target DB port into SaaS. KVM host has dedicated egress and zero privileged control-plane tokens inside guest. Source fetching through allowed network proxy, provenance checks and dependency prefetch. Database admin, signer and deployment authority inaccessible to agent runtime.

## Identity & secrets
Use human IdP OIDC PKCE and short sessions; workforce RBAC is server-enforced. Service-to-service short-lived audience-bound credentials with rotation; key material in managed KMS/HSM where supported, not in container images or git. Every issuer has independent signing domain and revoke mechanism. CI uses OIDC workload federation; never static long-lived cloud access keys. Separate bootstrap roles from runtime roles; least privilege and RLS verified at database level.

## Data custody
- Nexus database: durable mission, event/outbox/inbox, identity mapping and read model; no direct customer target records beyond minimized preview fields authorized by Handrail.
- Workflo database and evidence: independently owned, backups/migrations and receipts.
- Handrail database and Edge: independently owned policy, audit, encrypted preimage (where allowed), Edge records, approval and authoritative target outcomes.
- Object storage: content-addressed encrypted evidence, lifecycle retention, deletion workflow, non-public ACL and tamper-evident manifest. Log only redacted/hashed identifiers when sufficient.
- Never replicate all partner target data into Nexus; limit previews to typed action contract and privacy scope.

## Infrastructure as code
One `infra/` tree owned by Nexus for gateway, mission DB, observability and IAM; Workflo KVM fleet/IaC stays Workflo-owned; Edge customer deployment stays Handrail-owned. Use environment-separated state backends, plan review, drift detection, policy-as-code and immutable release images. No automatic deployment to production from a coding agent.

## Deployment pipeline
1. Signed pull request and required CI; SBOM, dependency license and vulnerability scans.
2. Build digest-pinned containers; record provenance with exact source commit and builder identity.
3. Deploy staging with migrations using bounded backwards-compatible expand/contract.
4. Verify rollout identity, image digest, smoke checks, health, integration and rollback readiness.
5. Approver signs promotion; prod deployment and smoke evidence is appended.
6. Mission repair can reference only deployment proof issued by authorized deployment pipeline.
7. Deployment revocation or health failure invalidates pending repair eligibility.

## Runtime observability
Metrics tagged by tenant (cardinality-safe internal key), mission, service and environment: `nexus_missions_total`, `saga_step_latency`, `outbox_age_seconds`, `inbox_dedup_total`, `projection_lag_seconds`, `approval_queue_age_seconds`, `repair_stale_total`, `unknown_effect_total`, `attestation_reject_total`, `tool_permission_deny_total`, `model_cost_micros`, `handrail_edge_online`, `receipt_verify_fail_total`. Route alert to actionable runbook. Traces carry correlation IDs but never customer row values or raw model prompts by default.

## Recovery and backup
Separate point-in-time backup procedures for Nexus, Workflo and Handrail; restore one independently without corrupting another. Reconcile cross-engine state from authenticated read-only APIs after restore. Snapshot identifiers, object manifest availability, schema migration version and signer key set. Rehearse loss of worker, Nexus DB failover, Handrail CP outage, Edge offline, key compromise, object-store read failure and network partition.

Suggested targets **subject to acceptance**: Nexus control-plane RPO <= 15 minutes, RTO <= 2 hours for demo/pilot operations; fail-closed write-path availability takes priority over these service objectives. Do not claim targets achieved without measured restore drill.

## Incident runbook
1. Stop new Nexus repair dispatch and preserve event/evidence.
2. Invoke Handrail independent kill switch via authorized operator (not model).
3. Determine last authoritative Handrail action readbacks; mark unknown effects, do not silently retry.
4. Query Workflo run verification and deployment state; detect signer/release mismatch.
5. Rotate/revoke compromised grants; capture forensic envelope and timeline.
6. Restore service, replay inbox/outbox with fencing and idempotency, reproject without rewriting evidence history.
7. Require human incident lead approval for resumption; document lost/incomplete evidence.

## Security acceptance gates
| Gate | Requirement |
|---|---|
| INF-01 | Terraform/other IaC review + drift plan with restricted credentials |
| INF-02 | TLS and outbound Edge channel tested, zero inbound DB |
| INF-03 | Workload identity, KMS signer custody and key rotation proven |
| INF-04 | Tenant RLS/access tests including invalid mapping |
| INF-05 | Real strict KVM isolation evidence before strict production claims |
| INF-06 | Backup and restore from independently captured backups |
| INF-07 | Host/Edge kill switch during Nexus and Workflo outage |
| INF-08 | Duplicate/out-of-order event and network partition chaos tests |
| INF-09 | Privacy, retention, deletion, logging and audit signoff |
| INF-10 | Customer production writes separately approved at Handrail G7 |

## Cost-control strategy
Start with isolated small staging and synthetic local demo. Measure database/storage cost, KVM host minutes, hosted inference input/output tokens, CI load and evidence retention. Hard stop budgets for model usage, worker concurrency and hosted infrastructure. Choose managed services only when their operational cost is justified; preserve deployability on customer infrastructure. No hardcoded cloud price estimate is a guarantee.
