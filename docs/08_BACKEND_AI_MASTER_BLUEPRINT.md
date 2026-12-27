# 08 · Project Nexus — Backend & AI Master Blueprint
**v1.0 · Controlling architecture**

## Product promise
**One ticket, one run, with the code fix and the data repair reviewed, verified and recorded together.**

Nexus = Workflo + Handrail. Nexus is neither an umbrella brand with disconnected tools nor an AI assistant with database write access. It is an engineering incident mission product that connects a proven code change and deployment with human-governed bounded data repair and one independently inspectable incident record.

## Top-level architecture
```mermaid
flowchart TB
 User[Engineer / Reviewer] --> Product[Nexus Web + CLI + Public API]
 Product --> Mission[Nexus identity, policy coordination, durable saga, evidence index]
 Mission --> AI[Nexus AI supervisor / bounded graphs / model router / memory]
 AI --> WF[Workflo Python runtime, agents, QA, runner, receipts]
 Mission --> WF
 Mission --> HR[Handrail TS policy, approvals, Edge, readback, audit]
 WF --> KVM[Qualified customer runner (future production Gate B)]
 HR --> E[Customer outbound Edge]
 E --> T[(Authorized target data)]
 Mission --> Ledger[(Nexus event/outbox/projections)]
```

## Ten decisions
1. One Nexus external product and public surface, independent internal engines.
2. Nexus durable business saga, Workflo bounded AI graph: never reverse authority.
3. Reuse Workflo Python agent, graph, worker and verification infrastructure, no language rewrite.
4. Handrail TypeScript proposal, policy, approval and Edge are independent action authorities.
5. Signed cross-engine execution attestation plus independently verified build/deployment binding.
6. Five separate one-row typed proposals, individually approved, sequential apply and explicit reconciliation.
7. Strict KVM for production untrusted source runs, with no runtime downgrade.
8. Independently evaluated QA, cleanup and trust; model self-report never upgrades these.
9. Tenant-isolated, provenance-aware memory and privacy-governed hybrid model routing.
10. Separate synthetic write demo, customer shadow partner pilot and post-G7 production live extension.

## Operational safety rule
The customer-facing complete incident journey involves both engines. The safety plane (Handrail stop, audit, expiry, target readback and conditional undo) must operate if Workflo, AI or Nexus's presentation layer is down. An orchestrated failure must never obscure the authoritative target result.

## Product-state rule
Do not reduce multiple statuses to one success badge. A mission can have code verification PASS and deployment verified while business action is STALE; aggregate `NEEDS_HUMAN`. A passing test may coexist with incomplete trust. A refused action is not an engine outage. All states have explicit timestamps and source authority.

## Pilot operating rule
The **five-record live write demonstration is synthetic, disposable and isolated**. The **30-day real partner track is read-only shadow** with zero target mutation. Production customer writes are an independently signed Handrail G7 event. Firecracker/KVM qualification is separate Workflo production Gate B. Neither gate is waived by this document.

## Repository source baselines
- Workflo exact snapshot: `9782c2bd62de38c40d6e1b94506ea85b807cd2df`.
- Handrail exact snapshot: `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa`.
- This Nexus repo was empty when v1.0 specification drafting began. No prior code or docs were imported from Nexus.

## Mandatory reading order
[PRD](PRD_PROJECT_NEXUS_V1.md) → [Backend](01_BACKEND_ARCHITECTURE_AND_CONTROL_PLANE.md) → [API/contracts](05_API_EVENT_AND_DATA_CONTRACTS.md) → [Harness](03_PRODUCTION_AGENT_HARNESS_AND_QA.md) → [AI](02_AI_INTELLIGENCE_SERVICES_ARCHITECTURE.md) → [Infrastructure](04_INFRASTRUCTURE_AND_OPERATIONS.md) → [Tech/Automation](TECH_STACK_AND_AUTOMATION.md) → [UX](WEB_DESIGN_V1_2.md) → [Roadmap](06_IMPLEMENTATION_ROADMAP.md) → [12 days](PILOT_12_DAY_EXECUTION_PLAN.md) → [Agent instructions](../AGENTS.md).

## Definition of verifiable pilot completion
A real captured demonstration at exact source SHAs shows a bounded incident from ticket → patch → independently measured tests → deployment proof or explicitly labelled human demo attestation → five previews → five separate human decisions → A/B applied → C stale → D/E untouched → explicit `NEEDS_HUMAN` → fresh previews and renewed review → reconciled resolution → exportable manifest. The demonstration must show both happy path and negative cases without substituting prerecorded fabricated “verification”.
