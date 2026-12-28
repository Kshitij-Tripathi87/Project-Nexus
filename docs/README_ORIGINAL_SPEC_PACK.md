# Project Nexus — Product & Engineering Specification Pack v1.0

> **One ticket, one run, with the code fix and the data repair reviewed, verified and recorded together.**

**Product equation:** Nexus = **Workflo** + **Handrail**, unified by a Nexus control plane, mission identity, frontend, API and CLI. The engines remain separately deployable and authoritative over their own domains.

**Specification date:** 2026-12-27 · **Status:** Engineering design baseline; **not** a production-readiness certification or a claim of implemented cross-engine integrations.

## What this repository contains

This repository holds the Nexus product and integration specifications. It does **not** copy or replace either upstream engine. The baseline source snapshots verified for this package are:

- [Workflo @ `9782c2bd62de38c40d6e1b94506ea85b807cd2df`](https://github.com/Kshitij-Tripathi87/workflo/tree/9782c2bd62de38c40d6e1b94506ea85b807cd2df): Python execution, verification, evidence, agents and CLI. Its production/public-beta gates remain **NO-GO**, including strict Firecracker/KVM isolation and independently verified operational recovery.
- [Handrail @ `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa`](https://github.com/Kshitij-Tripathi87/Handrail/tree/6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa): TypeScript/Fastify proposal, policy, action, Edge, approval, audit and observer infrastructure. Its [current OpenAPI](https://github.com/Kshitij-Tripathi87/Handrail/blob/6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa/docs/openapi/control-plane.v1.yaml) is shadow-pilot-oriented; **customer production writes are not authorized**.
- [Frontend prototype](https://nexus-incident-workspace-87.kshitij-2562.chatgpt.site): a standalone simulated incident/approval-inbox experience, **not a live API-connected release**.

The Nexus repository was empty when this pack was prepared. References to the “previous PRD and design” in the briefing are reconstructed here from the approved conversation requirements and prototype; no absent source document is falsely represented as imported.

## 15-file reading map

| Order | File | Purpose |
|---|---|---|
| 01 | [Backend Architecture](docs/01_BACKEND_ARCHITECTURE_AND_CONTROL_PLANE.md) | Boundaries, mission saga, persistence, tenancy, identity, recovery |
| 02 | [AI Intelligence Services](docs/02_AI_INTELLIGENCE_SERVICES_ARCHITECTURE.md) | Supervisor, planners, model routing, memory, knowledge and evals |
| 03 | [Production Harness & QA](docs/03_PRODUCTION_AGENT_HARNESS_AND_QA.md) | Capability grants, isolation, independent verification, attestations |
| 04 | [Infrastructure & Operations](docs/04_INFRASTRUCTURE_AND_OPERATIONS.md) | Hybrid topology, networking, secrets, backup, incident response |
| 05 | [API, Event & Data Contracts](docs/05_API_EVENT_AND_DATA_CONTRACTS.md) | External endpoints, schemas, status models, sample payloads |
| 06 | [Implementation Roadmap](docs/06_IMPLEMENTATION_ROADMAP.md) | Ownership, dependencies, gates, pilot-to-production progression |
| 07 | [Master Engineering Agent Context](AGENTS.md) | Rules for coding agents and repository-specific work boundaries |
| 08 | [Backend/AI Master Blueprint](docs/08_BACKEND_AI_MASTER_BLUEPRINT.md) | Ten controlling decisions, target architecture, reading order |
| 09 | [Product Requirements Document](docs/PRD_PROJECT_NEXUS_V1.md) | Users, journeys, detailed functional and safety requirements |
| 10 | [Web Application Design v1.2](docs/WEB_DESIGN_V1_2.md) | UX information architecture, screens, approval and incident journeys |
| 11 | [Tech Stack & Automation](docs/TECH_STACK_AND_AUTOMATION.md) | Stack and exact automation responsibilities, CI, dependencies |
| 12 | [Visual Design System](docs/VISUAL_DESIGN_SYSTEM_V1_2.md) | Reference-derived design tokens, component patterns, accessibility |
| 13 | [12-Day Pilot Tasks](docs/PILOT_12_DAY_EXECUTION_PLAN.md) | Day-by-day implementation, test cases and demo qualification |
| 14 | [CLI Specification](docs/CLI_SPECIFICATION.md) | `nexus` command grammar, JSON, status and exit contracts |
| 15 | This README | Reading order, limits, status and source of truth |

## Architectural invariants

1. **One external product; independent engine authority.** Nexus coordinates but does not duplicate Workflo's QA decisions or Handrail's policy/approval decisions.
2. **Never treat a model answer as proof.** Signed or independently measured evidence must be verified by a deterministic verifier.
3. **Reviewer decides; executor acts later.** The approval binds exact tenant, environment, actor, operation, row version, preview and deployment.
4. **Safe failure.** One stale row stops the repair set. Already-applied rows remain visible; remaining rows are unapplied; undo is independently approved.
5. **Safety availability.** Handrail kill switch, reconciliation, audit, expiration and conditional undo remain operable without Workflo or Nexus AI.
6. **Separate operating tracks.** Disposable synthetic live-write demo; real partner 30-day read-only shadow pilot; production live writes only after distinct Handrail G7 authorization.
7. **Production isolation.** Workflo's strict production source execution requires verified Firecracker/KVM (Gate B), never automatic Docker/bwrap fallback.
8. **Tenant and environment binding.** Never equate Nexus, Workflo or Handrail IDs without an audited mapping.

## First scenario

Incident `INC-2841` on synthetic `customer.set_support_tier@1`: Workflo investigates and verifies the code change; Nexus binds source, artifact, deployment and health to a mission; Handrail previews five separately approved actions. Apply A/B; C goes stale; D/E remain unapplied; Nexus records **NEEDS_HUMAN**. Fresh previews and new decisions can reconcile. Every datum in the frontend demo is explicitly **simulated**.

## Non-goals of this documentation commit

No source rewrite, worker deployment, hosted model provisioning, production write authorization, real partner data, or security qualification is performed by publishing specifications. Unknown current capabilities are marked **proposed**, **needs code verification**, or **release-gated**.

## Source of truth & implementation protocol

Use this pack to open traceable issues and pull requests. For every implementation task, record the exact upstream commit, owner repository, contract revision, tests, negative-path evidence and rollback plan. Source code and measured CI are authoritative for implementation claims; prose is not. Start with the [Roadmap](docs/06_IMPLEMENTATION_ROADMAP.md), [12-day tasks](docs/PILOT_12_DAY_EXECUTION_PLAN.md), and [Agent Context](AGENTS.md).
