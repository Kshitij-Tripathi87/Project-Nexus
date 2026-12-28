# Project Nexus — Backend, AI Intelligence, Agent Harness & Infrastructure Master Blueprint

**Version:** 1.0-draft · 27 December 2026 · **Status:** Proposed target system.  
**Companion documents:** Backend Architecture, AI Intelligence Architecture, Agent Harness & QA, Infrastructure Operations, API/Data Contracts, Implementation Roadmap and Master Engineering Agent Context.

## 1. Executive summary

Project Nexus is a unified evidence-governed engineering platform coordinating Workflo and Handrail as two specialised, interdependent engines. Its differentiator is not AI agents; it is binding software change, QA evidence, human governance, target action and post-action verification into one durable mission record.

The AI platform is reusable, but authority is separated. Model outputs are proposals. Workflo owns source execution/QA evidence; Handrail owns target actions/policy; Nexus owns cross-engine orchestration and aggregate verdict. A mission cannot complete because an agent claimed success or a test command returned zero.

## 2. Founder decisions

Unified platform + reusable harness; hybrid customer runners; tiered isolation and strict Firecracker/KVM for untrusted source; durable saga + agent graphs; policy-tiered autonomy; full QA suite; multi-scope memory/evaluation; hybrid local/cloud models; selected Git/CI/sandbox/MCP/browser/typed-action/observability integrations; lean India-first pilot.

## 3. Recommended initial deployment

Add Nexus coordinator/API as logically isolated module in maintained Workflo control-plane deployment after an ADR, with separate `nexus` schema/DB role and separate worker process. Workflo remains its own engine. Handrail remains separate TypeScript/Fastify control plane, database, policy, Edge and evidence authority. Customer runner and Edge are separate customer-side deployments.

One public API does not require one process. Avoid greenfield monolith and microservice explosion. Split only for measured security, scale, SLO or ownership need.

## 4. Architecture map

```mermaid
flowchart TB
  subgraph UX[One product]
    WEB[Web application]
    CLI[nexus CLI]
    SDK[SDK / Integration API]
  end
  subgraph NX[Nexus control plane]
    IAM[Identity/workspace mapper]
    M[Mission API + saga]
    PC[Plan validator/compiler]
    AP[Engine adapters]
    EV[Evidence index + adjudicator]
    PROJ[Overview / canvas / attention / trace]
    MEM[Memory gateway]
  end
  subgraph AI[AI intelligence plane]
    SUP[Supervisor]
    GRAPH[Specialist agent graphs]
    ROUTER[Hybrid model router]
    TOOLS[Capability tool gateway]
    EVAL[Agent eval + QA intelligence]
  end
  subgraph W[Workflo]
    WCP[Python control plane]
    WR[Customer strict runner]
    VM[Firecracker/KVM guest]
    WQA[Independent QA + receipt]
  end
  subgraph H[Handrail]
    HCP[TypeScript control plane]
    POL[Deterministic policy + approval]
    EDGE[Customer outbound Edge]
    TARGET[Typed target API + ledger]
  end
  WEB --> IAM
  CLI --> IAM
  SDK --> IAM
  IAM --> M --> PC --> AP
  PC --> SUP --> GRAPH --> ROUTER
  GRAPH --> TOOLS
  TOOLS --> WCP
  WCP --> WR --> VM --> WQA
  TOOLS --> HCP
  HCP --> POL --> EDGE --> TARGET
  WQA --> EV
  TARGET --> EV
  EV --> PROJ
  EV --> MEM
  EVAL --> MEM
  PROJ --> WEB
```

## 5. Golden path

Ticket -> Nexus plan -> accepted plan -> Workflo code and QA -> signed Workflo attestation -> exact deployment receipt -> Handrail typed proposals -> human review -> Handrail apply -> target readback -> Workflo postcheck -> evidence verification -> deterministic Nexus verdict. A partial set remains partial; unknown effects reconcile; compensation is a new Handrail action.

## 6. Differentiators

- One durable mission across software and governed operations.
- Named authority and immutable digest for every consequential step.
- Capabilities enforced outside prompts.
- QA result and runtime trust are separate.
- Deployed artifact must match tested artifact.
- Approval binds exact preview and target version.
- Target change reconciled from target ledger/readback.
- Agent trace/evidence inspectable without hidden reasoning or secrets.
- Memory improves continuity but remains non-authoritative and deletable.
- Agent/model improvement uses reviewed datasets and canaries.

## 7. Launch cut-lines

**Synthetic demo:** one synthetic bug/repo/environment, five repair rows, manually confirmed deployment labelled `human_reported_demo`, per-row review, deterministic QA fixtures and evidence export.

**Shadow pilot:** zero customer target writes; observe source/runner/Edge/approval/data mapping, action previews and reconciliation. Minimise collected data.

**Limited live pilot:** only after Workflo strict KVM/QA/receipt gates, Handrail production action gates, independent security review, operational recovery and customer agreement. Exact action allowlist and human approvals.

**Public beta/GA:** feature manifest, availability/support, cost/billing, legal/privacy, restore/DR, advertised failover, security and compliance gates.

## 8. Release posture and source evidence

Exact-SHA push workflows checked 27 Dec 2026: Workflo eight push workflows and Handrail CI completed successfully. This is CI evidence only. Workflo release plan remains NO-GO for production/public beta due strict KVM qualification, QA report truth, two-host failover, production signer/KMS custody, offline verifier and operations/restore. Handrail OpenAPI currently describes shadow-pilot mode; live target mutation and production approval/apply/undo remain gated. Do not mark these closed because this pack exists.

## 9. Document order

1. This master blueprint.
2. `PROJECT_NEXUS_BACKEND_ARCHITECTURE.md` — backend boundaries, saga, data, APIs.
3. `PROJECT_NEXUS_AI_INTELLIGENCE_ARCHITECTURE.md` — agents, model routing, memory, intelligence.
4. `PROJECT_NEXUS_AGENT_HARNESS_QA_PLATFORM.md` — runtime, tools, isolation, QA/evals, attestation.
5. `PROJECT_NEXUS_INFRASTRUCTURE_OPERATIONS.md` — cloud, runner, Edge, deployment, backup and ops.
6. `PROJECT_NEXUS_API_DATA_CONTRACTS.md` — API, event, SQL and CLI contracts.
7. `PROJECT_NEXUS_IMPLEMENTATION_ROADMAP.md` — ADRs, tasks, dependencies and acceptance.
8. `PROJECT_NEXUS_MASTER_ENGINEERING_AGENT_CONTEXT.md` — mandatory coding-agent context.
9. Use earlier PRD + approved Web Design Spec v1.2 for frontend requirements.

## 10. ADR checklist

- [ ] NX-001 canonical frontend.
- [ ] NX-002 coordinator placement.
- [ ] NX-003 saga and event contracts.
- [ ] NX-004 signed Workflo-to-Handrail attestation.
- [ ] NX-005 durable workflow/agent graph framework.
- [ ] NX-006 model route/egress policy.
- [ ] NX-007 memory storage and retention.
- [ ] NX-008 tiered runtime profile/strict KVM.
- [ ] NX-009 customer runner/Edge enrolment.
- [ ] NX-010 DB/RLS ownership.
- [ ] NX-011 India region and cost.
- [ ] NX-012 evidence retention/export.

## 11. Source links

- [Workflo baseline](https://github.com/Kshitij-Tripathi87/workflo/tree/9782c2bd62de38c40d6e1b94506ea85b807cd2df)
- [Workflo release readiness](https://github.com/Kshitij-Tripathi87/workflo/blob/9782c2bd62de38c40d6e1b94506ea85b807cd2df/docs/release/WORKFLO-PRODUCTION-READINESS-AND-BETA-EXIT-PLAN.md)
- [Handrail baseline](https://github.com/Kshitij-Tripathi87/Handrail/tree/6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa)
- [Handrail OpenAPI](https://github.com/Kshitij-Tripathi87/Handrail/blob/6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa/docs/openapi/control-plane.v1.yaml)
