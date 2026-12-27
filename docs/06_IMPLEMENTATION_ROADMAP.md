# 06 · Implementation Roadmap
**Version:** 1.0 · **Status:** planned work; check actual tests and open PRs before calling an item done.

## Ten architecture decisions
| Decision | Accepted target | Rejected shortcut |
|---|---|---|
| ADR-NX-01 | One Nexus product/API/CLI/web; separately deployable engines | force Python and TypeScript into one process |
| ADR-NX-02 | Nexus owns durable saga; Workflo bounded agent graph | model-led business state |
| ADR-NX-03 | Workflo Python runtime reuse | TypeScript Workflo imitation |
| ADR-NX-04 | Handrail typed proposals, policy, approvals and outbound Edge remain authority | Nexus direct target DB writes |
| ADR-NX-05 | Signed Workflo handoff + independent deployment binding | trust `run_id` alone |
| ADR-NX-06 | Per-record `max_rows:1`, human approval, explicit stale/undo | claim set-level atomicity |
| ADR-NX-07 | Strict production untrusted execution via verified Firecracker/KVM | Docker as production fallback |
| ADR-NX-08 | Independent QA, evidence and receipt verification | agent claims “tests passed” |
| ADR-NX-09 | Tenant-separated provenance-aware memory; policy-bound model routing | unscoped cross-customer RAG |
| ADR-NX-10 | Separate real shadow pilot and synthetic write demo; production gated | enable customer live writes by demo success |

## Repository ownership
| Repository | Owns | Nexus changes allowed through |
|---|---|---|
| `Kshitij-Tripathi87/Project-Nexus` | mission API/saga, adapters, canonical Nexus frontend, CLI, contracts, spec docs and integration tests | feature PRs + review |
| `Kshitij-Tripathi87/workflo` | Python agent/workflow engine, runner, isolation, QA and execution receipts | upstream Workflo PRs |
| `Kshitij-Tripathi87/Handrail` | TS action registry, policy, approvals, proposal, Edge, readback, undo and audit | upstream Handrail PRs |

This spec does not justify checking out/mirroring all engine source into Nexus or copying `apps/dashboard` into another frontend. `packages/workflo/`, if it appears under Nexus, is solely a thin typed client/adapter.

## Dependency graph
```mermaid
flowchart TD
 Baseline[Exact upstream baselines + ownership] --> Contracts[Versioned cross-engine contracts]
 Contracts --> Identity[Identity / tenant mapping]
 Contracts --> Attest[Signed Workflo attestation]
 Identity --> Saga[Mission DB / saga / event inbox/outbox]
 Attest --> Deploy[Deployment provenance verifier]
 Saga --> Adapter[Handrail action adapter]
 Deploy --> Adapter
 Adapter --> Repair[Five-record repair coordinator]
 Repair --> Front[Canonical Nexus web + CLI]
 Saga --> Front
 Contracts --> Harness[Grant / independent QA harness]
 Harness --> Evals[Agent eval + adversarial cases]
 Front --> Demo[Three clean synthetic demonstrations]
 Evals --> Demo
 Demo --> Pilot[Customer read-only shadow partner G6]
 Pilot --> Live[Separate G7 live-write decision]
```

## Ordered work packages
| Work package | Deliverable | Evidence |
|---|---|---|
| WP-01 | Freeze commit snapshots and ownership paths | linked SHAs, dependency manifest, no engine rewrite |
| WP-02 | JSON Schema/OpenAPI contracts, golden test fixtures | Python/TS schema parity, invalid payload rejection |
| WP-03 | Nexus identity and tenant mapping | OIDC tests, role/revocation and cross-tenant negative tests |
| WP-04 | Durable mission DB and saga | restart, fencing, event order, idempotency and migration tests |
| WP-05 | Workflo adapter and receipt verifier | signed/forged/expired attestation suite |
| WP-06 | Independent deployment binding | source/image/rollout/health negative tests |
| WP-07 | Handrail adapter and synthetic actions | one-row policy, five previews, approval and stale scenarios |
| WP-08 | QA/harness capability grant binding | host/no-host, tool denial, evidence truth tests |
| WP-09 | Model router and memory minimum | provider privacy and tenant leakage evals |
| WP-10 | Nexus API/CLI/web projection parity | authenticated E2E for every exposed route |
| WP-11 | Incident export and evidence tree | offline verifier rejects tampering |
| WP-12 | Pilot qualification and user validation | 3 clean demos, signed NO-GO/GO scope record |

## Criteria for an implementation PR
1. Link requirement IDs, diagrams and exact source baseline.
2. Specify owned repository and migration plan; do not mix Workflo and Handrail code by copying.
3. Include threat model and safe-failure/unknown behavior.
4. Ship API/schema tests, unit tests, negative auth cases and integration test evidence.
5. Update CLI and web state truth surfaces together where relevant.
6. Produce evidence artifacts from real runners; label simulated tests as simulated.
7. Capture output hashes, versions, CI job/run URLs and candidate commit.
8. Gate production behavior behind server-side configuration, not client flags.
9. Link new ADR when a controlling assumption changes.
10. Keep PR narrow and revertible; document rollback.

## Gating beyond the 12-day demo
- **P0 demo gate**: synthetic case, per-action approvals, 2/1/2 stale, refresh and re-review, real code/tests as available, truthful deployment classification, export.
- **P1 pilot gate**: partner agreement, IdP, DBA-verified select-only access, shadow lock tested, audit and retention reviewed, customer data minimization.
- **P2 production execution gate**: Workflo strict KVM Gate B, independent QA trust, signer/key custody, multi-host failover, teardown proof, incident drills, independent security review.
- **P3 live business action gate**: Handrail G7, fresh MFA step-up, SoD, policy review, customer target function approval, explicit writes-enabled attestation, readback/undo validation. Demo success cannot approve G7.

## Delivery accounting
Track each requirement `NOT_STARTED / CODED / TESTED / EVIDENCED / ACCEPTED / BLOCKED`. Do not use “done” without exact-SHA evidence and reviewer sign-off where required. Assign one accountable owner per work package even when solo. Use a risk register with cause, impact, trigger, mitigation, owner, due date and residual status.

## Risk register
| Risk | Trigger | Mitigation |
|---|---|---|
| Integration contract drift | Workflo/Handrail API changes | pinned schemas, compatibility adapters, golden fixtures |
| Too many product surfaces | parallel dashboards | one Nexus web; engine UIs internal/legacy |
| Signed but unproven deployment | Git SHA without runtime digest | deployment binding must validate all links |
| False approval safety | self-approval or stale preview | Handrail validation, independent identity, one-use nonce |
| Partial data repair | stale row after A/B | halt + reconcile; no automatic undo |
| KVM not qualified | Docker CI green | strict flag remains off |
| Agent autonomy expands too early | unrestricted tools | capability grants and independent QA |
| Premature customer writes | shadow pilot mistaken as live | enforce shadow at Handrail server, Edge and DB |

See [12-day task breakdown](PILOT_12_DAY_EXECUTION_PLAN.md) and [master agent context](../AGENTS.md) for executable work order.
