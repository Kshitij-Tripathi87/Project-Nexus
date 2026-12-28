# Project Nexus — Backend & AI Platform Specification Pack

**Version:** 1.0-draft · 27 December 2026  
**Status:** Proposed target architecture and implementation documents; not implementation evidence.

## Document order

1. `PROJECT_NEXUS_BACKEND_AI_PLATFORM_MASTER.md` — complete system view and launch posture.
2. `PROJECT_NEXUS_BACKEND_ARCHITECTURE.md` — backend services, boundaries, saga, identity, data and security.
3. `PROJECT_NEXUS_AI_INTELLIGENCE_ARCHITECTURE.md` — agents, autonomy, model routing, memory and quality intelligence.
4. `PROJECT_NEXUS_AGENT_HARNESS_QA_PLATFORM.md` — production harness, tools, isolation, QA, evals and trust receipts.
5. `PROJECT_NEXUS_INFRASTRUCTURE_OPERATIONS.md` — managed control plane, customer runner/Edge, network, deployment, backups and ops.
6. `PROJECT_NEXUS_API_DATA_CONTRACTS.md` — public/internal APIs, events, entities, SQL sketch and CLI.
7. `PROJECT_NEXUS_IMPLEMENTATION_ROADMAP.md` — ADRs, repository path ownership, tasks, dependencies and acceptance.
8. `PROJECT_NEXUS_MASTER_ENGINEERING_AGENT_CONTEXT.md` — mandatory coding-agent rules and knowledge base.

Earlier PRD, Web Design Spec v1.2, tech/automation preamble, visual overview and master build spec are included where available. Web Design Spec v1.2 remains the frontend authority.

## Founder decisions applied

Unified product plus reusable agent/QA platform; hybrid customer runners; tiered isolation; durable saga and bounded agent graph; policy-tiered autonomy; full QA suite; project/episodic/procedural/graph/policy memory plus evaluation-driven improvement; hybrid local/cloud model routing; Git/CI/sandbox/MCP/browser/typed-action/cloud-observability integrations; lean India-first pilot.

## Current source limitations

Planning snapshots checked: Workflo `9782c2bd62de38c40d6e1b94506ea85b807cd2df`; Handrail `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa`. Exact-SHA push workflows were green during recheck. Workflo production release plan remains NO-GO due strict KVM qualification, QA report truth, two-host failover, production signer/KMS and recovery gates. Handrail OpenAPI describes shadow-pilot mode; live customer target writes and production approval/apply/undo remain gated. Refresh repos and source evidence before implementation.

## Non-negotiable rules

- One customer-facing product; separate Workflo and Handrail authority and runtimes.
- Nexus does not write engine databases directly.
- Workflo does not perform target writes or approve.
- Handrail owns policy, approval, Edge, apply, reconciliation and compensation.
- Models propose; deterministic services enforce/adjudicate.
- No agent approval/undo.
- No QA pass from guest-writable report alone.
- No silent runtime/model/provider fallback.
- Unknown effects reconcile before retry.
- Green CI alone is not production qualification.

Treat each file as a specification. Coding agents must read repo `AGENTS.md`/`CONTEXT.md`, refresh exact SHAs, use path allowlists and provide test evidence. No repo code change, branch, merge or deployment is implied.
