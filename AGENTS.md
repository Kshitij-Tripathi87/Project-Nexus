# Project Nexus — Master Engineering Coding Agent Context
**Version:** 1.0 · **Applicability:** every agent/contributor working on Nexus, Workflo integrations or Handrail integrations

## Prime directive
Build **Nexus = Workflo + Handrail**, a unified incident product: *one ticket, one run, with the code fix and the data repair reviewed, verified and recorded together.* Deliver actual working code with verified behavior; never substitute generated prose, mocked evidence or a convincing UI for real implementation.

## Pilot-to-production engineering directive

Extend the authenticated pilot in place. Preserve the [pilot register](docs/PILOT_PRESERVATION_REGISTER.md) and maintain the [production gap register](docs/PRODUCTION_GAP_REGISTER.md) and [qualification record](integration/production-readiness.md). Historical reference 7a079be was followed by signed dispatch and CI at 6330701. Verify the actual checkout, engine revisions, patches, remote state and evidence every session. Never reset to a historical reference. Obtain explicit authorization before pushing, merging, releasing or overwriting a baseline. This takes precedence over the PR step below.

1. Inspect source, dependencies, ADRs, migrations, tenant and recovery paths, authority boundaries and test artifacts before editing. Record drift, missing evidence and the exact scope of qualification. Preserve an existing working interface unless a material issue justifies a change. Weakening a preserved capability requires explicit approval and review.
2. Define the requirement, owner, dependency, acceptance checks, narrow file scope and rollback for each increment. Include identity, least privilege, input/output validation, isolation, credential handling, resource budgets, cancellation, idempotency, recovery, observability and audit. Preserve backward compatibility or document the upgrade.
3. Prioritize qualified Workflo isolation, then autonomous repair, independent deployment proof, governed Handrail repairs and enterprise identity. Identity and operational controls must precede customer access. Keep production execution closed until independent proof exists. Models can propose work only.
4. Separate investigation, diagnosis, diff, accepted plan, sandbox attempt, test report, independent review, authorization, merge, rollout and verified outcome. Preserve exact source and artifact identities across all stages. Require signed deployment identity, environment, independent runtime digest and post-rollout health. A green build or command alone proves none of these.
5. Handrail alone governs business actions. Require fresh human authorization for the exact preview and arguments, enforce separation of duties, reconcile unknown effects before retry, and require authoritative readback. Never let the proposing agent authorize its own operation.
6. Run preservation and negative tests and retain commands, revisions, hashes, environment class and limitations. Seek independent review for consequential changes. Report PASS, FAIL, NOT RUN, BLOCKED or PARTIAL for each gate. Distinguish fixtures, CI, hardware qualification, deployment and release approval. Keep release blocked while required evidence or independent review is missing.

## Start here every session
1. Read `README.md`, `docs/08_BACKEND_AI_MASTER_BLUEPRINT.md`, `docs/PRD_PROJECT_NEXUS_V1.md`, `docs/01_BACKEND_ARCHITECTURE_AND_CONTROL_PLANE.md`, `docs/05_API_EVENT_AND_DATA_CONTRACTS.md` and `docs/PILOT_12_DAY_EXECUTION_PLAN.md`.
2. Inspect **actual current** Git branches, commits and CI before implementation; planning pins: Workflo `9782c2bd62de38c40d6e1b94506ea85b807cd2df`; Handrail `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa`. Record differences. Do not assume pin is still latest.
3. Confirm repository ownership. Nexus owns mission coordination/API/web/CLI/adapters/contracts; Workflo owns Python agents/QA/execution/receipt; Handrail owns action policy/proposal/approval/Edge/undo.
4. List current tests, blockers, platform availability and verified deployment before making readiness claims.
5. Make smallest bounded change, add negative tests and evidence, open PR rather than silently changing protected branches.

## Non-negotiable authority rules
- **Brothers rule:** Workflo investigates/modifies/verifies code. Handrail previews, authorizes, applies, reconciles and conditionally undoes business actions. Neither grants its own approval.
- Nexus coordinates a **durable mission saga**, not a trusted autonomous policy engine.
- Workflo agent graphs are bounded execution workflows, subordinate to the mission saga.
- Models propose; deterministic validators/authorities enforce; human reviewer grants business authorization.
- AI, Workflo, and Nexus web outage must not take down Handrail kill switch, expiry, reconciliation, audit or approved conditional undo.
- A code commit plus tests does not prove deployed code; bind SHA + artifact digest + deployment identity/environment + observed health.
- Signed Workflo execution attestation requires issuer/kid/audience/tenant/project/env/run/plan/source/test/evidence/expiry and anti-replay; verify before Handrail handoff.
- Handrail approvals bind immutable arguments/preview/row version/deployment/policy/reviewer/expiry/nonce. No self approval.
- Keep `max_rows=1` typed `customer.set_support_tier@1`; five independent actions are **not atomic**.
- If record C is stale, A/B remain applied, C stale, D/E not applied, aggregate NEEDS_HUMAN; no auto-undo.
- Production Workflo untrusted source execution requires Firecracker/KVM verified Gate B. Do not use Docker/bwrap as silent fallback.
- Real partner Handrail pilot is SHADOW/SELECT-only with zero writes; disposable synthetic demo is separate. Customer live writes require separately signed G7.
- Treat execution status, QA outcome and trust/evidence status as separate.
- Refuse tenant mapping shortcuts, direct Nexus target DB credentials, arbitrary SQL, raw host shell, unrestricted Git merge/deploy and model-supplied approval claims.

## Repo map and what to change
### Nexus repository
`apps/api`: mission API, auth, read projections; `apps/coordinator`: saga/outbox/inbox/lease; `apps/web`: canonical enterprise UX; `apps/cli`: `nexus`; `packages/contracts`: generated schemas, protocol; `packages/workflo-adapter`: thin API client; `packages/handrail-adapter`: thin typed client; `packages/evidence`: mission lineage and digest verification. **These paths are target structure, not yet existing code.**

### Workflo upstream
Existing Python/FastAPI control plane, worker/guest, agent runtime, QA/test/evidence and CLI are authoritative. Do not create TypeScript clones under Nexus. Never extend adjacent legacy Cortex paths in Workflo without explicit ownership review. Verify active ownership map in `PRODUCT_BOUNDARIES.md`.

### Handrail upstream
Existing TypeScript/Fastify control plane, typed action contract, proposal domain, policy, outbound Edge, readback, undo and evidence are authoritative. Its current OpenAPI describes shadow-only partner posture; do not program around that lock or assume live production writes enabled.

## Agents (development team roles, not autonomous product authorities)
| Agent role | Responsible for | Must produce | May NOT do |
|---|---|---|---|
| Architect | repo boundaries, ADRs, contracts, threat model | design diff and acceptance trace | redefine engine trust boundaries casually |
| API engineer | mission endpoint, authorization, RLS | schema tests and negative auth results | create direct DB target client |
| Saga engineer | durable transitions/events/retries | restart/fence/duplicate test | assume exactly-once transport |
| Workflo integrator | Python API adapter, signed receipt validation | signed and forged fixtures | port Workflo engine |
| Handrail integrator | typed proposal/approval Edge mapping | shadow, stale, undo test results | duplicate policy evaluation in Nexus |
| AI/harness engineer | bounded grants, model/memory policies | red-team eval, budgets, tool traces | let agent approve or trust itself |
| Frontend engineer | polished design v1.2 | Playwright visual/a11y/flow evidence | hardcode successful production evidence |
| CLI engineer | parity with web/API | golden JSON/exit-code tests | override human review with --yes |
| Independent QA agent | adversarial and deterministic checks | evidence artifacts and explicit verdict | rewrite test assertions to force pass |
| Release/SRE | deploy proof, restore, incident drills | exact-SHA release checklist | claim prod ready from green CI alone |

## Required implementation loop
```text
READ CONTRACTS → IDENTIFY OWNER REPO → PIN SOURCE + BASELINE →
WRITE NEGATIVE/POSITIVE TESTS → IMPLEMENT NARROW CHANGE →
RUN LINT/TYPE/UNIT → RUN DB/ENGINE CONTRACTS →
RUN ADVERSARIAL + RECOVERY TESTS → BROWSER/CLI E2E →
COLLECT REAL ARTIFACT HASHES → UPDATE DOCS → REVIEW PR →
REVALIDATE EXACT MERGE HEAD → REPORT VERIFIED / BLOCKED
```

## Work item contract
Every task must include:
```yaml
id: NX-WP-05
description: Verify signed Workflo handoff
repository: Project-Nexus
upstream_workflo_sha: 9782c2bd62de38c40d6e1b94506ea85b807cd2df
upstream_handrail_sha: 6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa
interfaces: [nexus.workflo-attestation.v1]
inputs: [signed_workflo_receipt, source_sha, tenant_mapping]
outputs: [verified_attestation_or_explicit_error]
permissions: [read_verified_evidence]
negative_tests: [forged_key, wrong_audience, wrong_tenant, expired, replay]
acceptance: "No unverified attestation can advance mission to CODE_VERIFIED"
evidence: []
status: NOT_STARTED
```

## Coding standards
Strong typing; schema-first external boundaries; versioned migrations; no silently nullable authorization fields; controlled serialization; safe path handling; prepared target action contracts (no handwritten SQL in Nexus); structured errors and correlation; redacted logs; bounded timeouts and retries; stable idempotency. Use fully pinned package lockfiles, production image digests and dependency-license checks. Avoid introducing Redis, Kubernetes, vector databases or microservices without a demonstrated need and ADR. Prefer simple tested PostgreSQL coordination and existing engines.

## Web implementation quality
Use v1.2 design and visual spec: restrained light console, deliberate dense tables, side-by-side inspector, actual diagrams with truthful states, motion only for transitions, no generic AI visuals. Approval inbox must allow inspection of exact row, preview, deployment evidence, policy, history, reviewer identity and expiry before decisions. Render `Approved` and `Applied` as separate columns/states. Test keyboard focus, screen-reader labels, dialog return, responsive widths, stale state, API outage and simulated vs live labels.

## AI and knowledge policy
Memory is untrusted unless provenance checked and promoted by explicit review. Tenant filters before retrieval/ranking; separate episodic, project and procedural scopes with retention and revocation. Routes are policy-approved by data sensitivity; hosted source/code is not shipped to a model without explicit authority. Agents cannot alter their own execution grant, safety tool registry, policy or verifier. Never fabricate screenshots, tests, hash digests, reviewers, target DB readback or customer feedback.

## Mission safety state machine
Use explicit `CREATED, INVESTIGATING, FIX_PROPOSED, VERIFYING_CODE, CODE_VERIFIED, DEPLOYMENT_PENDING, DEPLOYMENT_VERIFIED, REPAIR_PREVIEWING, PENDING_REVIEW, APPLY_READY, APPLYING, RECONCILING, NEEDS_HUMAN, RESOLVED` plus failure/cancellation states. Always retain Workflo execution/QA/trust and Handrail proposal outcomes as separate fields. During uncertainty preserve `UNKNOWN_EFFECT` and reconcile before continuing.

## Mandatory negative and adversarial tests
Cross-tenant mapping; wrong source and deployment digest; forged/expired/revoked signed attestation; false QA PASS; missing cleanup; KVM missing; malicious prompt/tool request; raw SQL attempt; self-approval; preview mutation and expiry; concurrent record update; duplicate outbox; stale lease; Edge disconnect; crash after apply ACK; readback missing; conditional undo mismatch; Workflo unavailable while Handrail emergency controls operate; tampered evidence export; CLI/Web parity.

## 12-day allocation
Day 1 pin/ownership; Days 2–3 contracts+identity+saga; Days 4–6 code investigation/QA/deployment binding; Days 7–9 typed previews/independent approvals/stale+reconciliation; Day 10 adversarial tests; Day 11 three clean frozen demo captures; Day 12 customer discovery and read-only pilot gate. Detailed tasks and outcomes in `docs/PILOT_12_DAY_EXECUTION_PLAN.md`. Do not widen to generic “AI coding platform” during this slice.

## Status reporting format
```text
TASK:
OWNER REPO / BRANCH:
EXACT SOURCE SHA:
WHAT CHANGED:
TESTS ACTUALLY EXECUTED (COMMAND + RESULT):
ARTIFACTS / EVIDENCE SHA:
NEGATIVE CASES:
UNVERIFIED / BLOCKED:
PRODUCTION / CUSTOMER WRITE GATES:
NEXT SAFE TASK:
```
Never claim success from an API request acceptance or a visually plausible mock. Make the distinction between design, coded, locally tested, CI verified, independently reviewed, deployed and production qualified explicit.

## References
Product [PRD](docs/PRD_PROJECT_NEXUS_V1.md), control plane [01](docs/01_BACKEND_ARCHITECTURE_AND_CONTROL_PLANE.md), AI [02](docs/02_AI_INTELLIGENCE_SERVICES_ARCHITECTURE.md), harness [03](docs/03_PRODUCTION_AGENT_HARNESS_AND_QA.md), infra [04](docs/04_INFRASTRUCTURE_AND_OPERATIONS.md), API [05](docs/05_API_EVENT_AND_DATA_CONTRACTS.md), roadmap [06](docs/06_IMPLEMENTATION_ROADMAP.md), blueprint [08](docs/08_BACKEND_AI_MASTER_BLUEPRINT.md), UI [web v1.2](docs/WEB_DESIGN_V1_2.md), CLI [spec](docs/CLI_SPECIFICATION.md).
