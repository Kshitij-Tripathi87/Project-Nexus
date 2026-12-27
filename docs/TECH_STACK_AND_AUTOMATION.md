# Project Nexus — Tech Stack, Automation & Engineering Preamble
**Version:** 1.0 · **Target:** maintainable hybrid cross-engine product

## 1. Engineering preamble
Build a single product without flattening safety boundaries. Retain Workflo's Python runtime and FastAPI control-plane lineage; retain Handrail's pnpm/Node/TypeScript Fastify proposal/Edge lineage; Nexus adds an integration API, durable mission saga, canonical React frontend and CLI. Prefer versions already pinned in upstream lockfiles. Proposals in this document are decisions for implementation, not claims about current working deployments.

## 2. Stack table
| Area | Recommended technology | Ownership | Rationale |
|---|---|---|---|
| Nexus public API | TypeScript, Node 24, Fastify, Zod/OpenAPI | Nexus | schema parity with Handrail; integration emphasis |
| Nexus saga workers | TypeScript transactional outbox/inbox, PostgreSQL | Nexus | durability, fencing, recovery |
| Mission data | PostgreSQL 16+ logical DB `nexus_cp` | Nexus | transactions, row isolation, event log |
| Web | React 18+, TypeScript, Vite, TanStack Query, router | Nexus | clean app shell, predictable server state |
| UI styling | CSS variables, Tailwind or tokenized CSS, Radix accessible primitives | Nexus | design v1.2 and polished accessible behavior |
| Forms | Zod schemas + accessible controlled forms | Nexus | prevent preview/decision drift |
| Charts | lightweight SVG/CSS charts | Nexus | avoid large dependency for simple metrics |
| CLI | TypeScript Node binary `nexus` | Nexus | share generated API contracts; OS cross-platform |
| Core execution | Python/FastAPI, worker/guest, Workflo verifier | Workflo | no rewrite, existing trust lineage |
| Agent/graph runtime | Workflo bounded Python graph | Workflo | preserve checkpoint and worker tooling |
| Target actions | TS/Fastify, typed registry, policy, Handrail Edge | Handrail | independent controlled writes |
| Signed attestations | Ed25519 asymmetric verifier, canonical schema | respective issuers/Nexus verifier | protect cross-engine handoff |
| Build/deploy evidence | signed CI provenance and OCI image digest | customer CI/deploy authority | prove running software |
| Strict sandbox | Firecracker/KVM host+fresh guest | Workflo | production untrusted-code boundary |
| Model access | provider adapters behind policy router | Nexus AI + Workflo | tenant/privacy/budget isolation |
| Knowledge | PostgreSQL scoped relational knowledge first | Nexus | avoid overbuilding graph/vector store |
| Cache | optional, never source of authority | Nexus | reduce query cost without lost state |
| Evidence store | private S3-compatible encrypted object storage | Nexus refs; engine-owned artifacts | integrity, portability |
| Observability | OpenTelemetry-compatible trace + Prometheus metrics | all | cross-service correlation |
| Unit tests | Vitest/TypeScript, pytest/Python | owning repo | use existing suites |
| Browser tests | Playwright Chromium | Nexus | real approval flow and responsive tests |
| Contract tests | generated JSON Schema + golden fixtures | Nexus+engine adapters | avoid version drift |
| Infrastructure | digest-pinned containers, IaC, split deployment | owning repo | reproducibility and roles |

## 3. Repository and build boundaries
```text
Project-Nexus/
  apps/web/                  # canonical customer-facing Nexus app (future)
  apps/api/                  # public Nexus API and authorized projection (future)
  apps/coordinator/          # saga and workers (future)
  apps/cli/                  # nexus binary (future)
  packages/contracts/       # mission, action references and event schemas (future)
  packages/workflo-adapter/ # thin Python-service API client, NOT engine port
  packages/handrail-adapter/# typed Handrail API client, NOT policy copy
  packages/evidence/        # Nexus manifest/link verification (future)
  packages/ui/              # design system (future)
  infra/                    # Nexus-only infrastructure (future)
  docs/                     # this pack
```
Workflo repo remains authority for `apps/control-plane`, `apps/workflo-cli`, `apps/dashboard`, `worker` and related packages. Handrail remains authority for `apps/control-plane-api`, `apps/edge-gateway`, `packages/policy`, `packages/action-contracts` and `packages/evidence`. Do not accidentally fork them in this repo.

## 4. CI automation pipelines
| Pipeline | Trigger | Required checks | Output |
|---|---|---|---|
| `contract-compat` | every PR | JSON Schema, OpenAPI validate, golden Python/TS parity | schemas digest |
| `nexus-api` | API/code changes | lint, types, unit, Postgres migration, tenant and idempotency tests | JUnit + coverage |
| `saga-recovery` | coordinator changes | kill/restart, fencing, duplicate/out-of-order events | failure evidence |
| `workflo-integration` | adapter/engine version bump | signed attestation, QA truth, receipt verifier | contract matrix |
| `handrail-integration` | adapter/engine version bump | shadow locks, bounded actions, preview/approval/undo semantics | contract matrix |
| `browser-e2e` | web changes | Chromium, keyboard, mobile, reviewer and stale workflows | trace/video/screenshot |
| `security` | every PR/nightly | secret scan, dependency license/vuln, SAST, SBOM | signed reports |
| `harness-adversarial` | harness/agent changes | tool escalation, forged signer, cross tenant, KVM unavailable | red-team test output |
| `demo-acceptance` | candidate release | synthetic 5-record E2E run, export tamper test | immutable evidence pack |
| `release-provenance` | signed tag | reproducible container digest, signature, staging deploy verification | release attestations |

## 5. Workflow automations
**Automations are proposals for implementation, not active recurring jobs.**
- Issue created → triage mission preview (no automatic source execution).
- PR changed → contract compatibility/CI test matrix.
- Workflo run completed → independently verify signed receipt and ingest status; never infer from webhook alone.
- Deployment event → verify commit+image+environment+health, invalidate prior bindings if image changed.
- Handrail proposal previewed → notify reviewer with action digest and expiry; never automatically approve.
- Review decision changed → update mission projection from authoritative Handrail event.
- Approved set ready → notify engineer; **do not** dispatch by reviewer decision alone.
- Stale/unknown action → stop saga, notify operator, request read-only reconciliation.
- Evidence mismatch/revoked signer → quarantine artifact and alert, block mission.
- Retention window → tenant policy-driven archive/delete with audit and legal hold checks.
- Cost threshold → pause AI agent scheduling, not safety infrastructure.

## 6. Branching and quality rules
Use protected trunk, short-lived feature branches, one integration PR per work package. Require CODEOWNERS for contract, policy and trust boundaries; CI required on exact head; lockfiles committed; pinned action SHAs; secret scan and SBOM before release; no force-push on shared release branches. Engine changes are PRs in engine repos with compatibility contract tests, not unreviewed Nexus copies.

## 7. State and truth in telemetry
API accepts and queues work but does not label execution PASS. A `202 Accepted` means accepted intent. UI labels `SIMULATED`, `SHADOW_NO_WRITE`, `VERIFIED_STRICT`, `UNKNOWN` in addition to mission status. Offline verifier reports incomplete links. Model router records generated-vs-verified provenance.

## 8. Infrastructure automation and security
IaC separates environments and state; DB schema migrations are expand/migrate/contract with rollback rehearsal; continuous dependency/vulnerability reporting; periodic signer rotation and revocation tests; restore drill; queue and Edge outage chaos tests; cost alarms; network policy verification. Strict production execution toggles only after independent KVM evidence. Handrail production writes require distinct G7, not an environment variable alone.

## 9. Local development commands (future Nexus contract)
```bash
corepack enable
pnpm install --frozen-lockfile
pnpm -r typecheck
pnpm -r lint
pnpm -r test
pnpm --filter @nexus/web dev
pnpm --filter @nexus/api dev
pnpm --filter @nexus/cli nexus --help
```
These are **proposed future commands**; the Nexus repository currently contains documentation only. For verified Workflo and Handrail commands consult exact pinned upstream READMEs. Do not claim these commands run until package manifests and executable source exist.

## 10. Deployment readiness decisions
`GO_SYNTHETIC`: disposable DB, clear demo labels, five-row negative path and evidence export. `GO_SHADOW`: partner OIDC, DBA read-only role, server/Edge shadow locks and retention agreement. `GO_PRODUCTION_STRICT`: Workflo KVM + measured host, signer, two-host recovery. `GO_CUSTOMER_WRITES`: separate Handrail G7 and signed customer change approval. Each decision independent; absence means NO-GO.
