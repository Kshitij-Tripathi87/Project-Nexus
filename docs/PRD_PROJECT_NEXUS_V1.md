# Project Nexus — Product Requirements Document
**Document:** NX-PRD-001 · **Version:** 1.0 · **Date:** 2026-12-27 · **Stage:** synthetic integration demo → read-only partner pilot → gated production

## 1. Executive product definition
Nexus is a unified engineering incident execution and assurance product: **Workflo determines and verifies what changed in the software; Handrail independently governs what may change in business data; Nexus connects them into one mission, UX, CLI and evidence record**.

> One ticket, one run, with the code fix and the data repair reviewed, verified and recorded together.

A customer should not need to reconcile disconnected IDE agents, CI, deployment dashboards, admin SQL, approvals and spreadsheet audit logs to close a code+data incident. Nexus provides a continuous, evidence-backed workflow, but never claims safety because an AI model says so.

### First wedge
Multi-tenant B2B SaaS engineering/platform teams handling incidents in which a software regression creates incorrect production business data: support tiers, entitlement flags, billing metadata or feature assignments. First **typed action**: `customer.set_support_tier@1`, one row per proposal. The action is demonstrable against synthetic PostgreSQL and shadow-evaluable on partner infrastructure. No generic production SQL executor.

### Business problem
- Code fix and data repair require different owners, credentials and controls.
- CI pass is not proof a deployed environment contains that exact code.
- A DBA script can repair an incorrect row without traceability to tested root-cause fix.
- Automated repair creates separation-of-duties, stale-data, duplicate-effect and rollback hazards.
- Audit asks for one timeline: who proposed, what was verified, who approved, what was applied and whether the intended state now holds.

### Product outcome
An incident is resolved only when independently verified software/deployment evidence is linked to individually authorized target repairs and authoritative readbacks. Every partial outcome remains visible, explainable and recoverable.

## 2. Personas and jobs to be done
| Persona | Job | Access boundary | Evidence of success |
|---|---|---|---|
| Incident engineer | Reproduce, fix and test bug, propose bounded repair | no approval of own proposed action | test+receipt lineage; proposal submitted |
| Authorized reviewer | Review business target change before effect | cannot self-approve; server-enforced role | preview, version, policy, deployment provenance and action history |
| Platform/SRE operator | Coordinate releases and recover failed/partial missions | no bypass of signed policy | truthful health/deployment/reconciliation |
| Security/compliance auditor | Inspect immutable activity and exports | read-only, tenant-scoped | offline verification, no missing evidence silently hidden |
| Organization owner | Configure mapping, roles and controls | constrained administrative actions | verified access/revocation and policy ownership |
| Customer DBA/Edge operator | Enforce target access and readback | customer-owned credentials; outbound Edge | bounded action and independent target-state proof |

## 3. Product principles
1. A single Nexus identity, mission and navigation shell.
2. Workflo and Handrail are peers in separate trust domains, not agent subprocesses of Nexus.
3. Deterministic policy and independent QA are authoritative, models propose only.
4. No source commit or green CI is equated with deployed release.
5. Each Handrail action `max_rows=1`; a set is a saga, never a cross-row SQL transaction.
6. Every mutation needs a human reviewer, current preview and exact deployment binding.
7. Partial success is a first-class outcome; no blanket rollback.
8. The full customer journey requires both engines; Handrail safety controls remain independent of Workflo.
9. Read-only partner shadow pilot and synthetic live demo are physically and visually distinguished.
10. Production untrusted code requires strict qualified KVM; no insecure fallback.

## 4. Scope by maturity
| Scope | Included | Explicitly excluded |
|---|---|---|
| S0: interactive frontend prototype | mission, inbox, inspection, simulated approval and stale recovery | real persistent authorization and target writes |
| S1: 12-day vertical slice | one ticket, one pinned repo, one code defect, test receipt, verified or labelled deployment, five synthetic one-row actions, evidence export | arbitrary SQL, autonomous merge/deploy, broad agent marketplace |
| S2: partner 30-day pilot | read-only Handrail shadow evaluation, tenant onboarding, observation metrics and audit | customer target mutations |
| S3: gated live extension | customer-reviewed action, fresh MFA, separation of duties, Edge readback, production-qualified Workflo execution | universal autonomous repair |
| Deferred | large batch discovery, marketplace connectors, many languages/actions, managed GPU fleet, rich billing | claims of present availability |

## 5. User journeys
### J-01 Incident intake and scoping
Engineer enters ticket reference, affected environment, repository and immutable source SHA. Nexus verifies tenant-to-engine mapping, policy version, permission and source access. A rejected source or unauthorized environment is blocked with explicit reason. Agent may recommend an investigation plan, never silently broaden scope.

### J-02 Investigation and code patch
Workflo agent graph receives bounded tools, contextualized repo at pinned SHA and run budget. It reproduces a defect, proposes diff, and identifies tests. Human can inspect the diff and QA profile before invoking tests. All edits occur in qualified or explicitly labelled development execution, not uncontrolled host shell.

### J-03 Software QA and execution receipt
Run stage states show execution, QA and trust independently. Verify pinned source, test report, evidence manifest, teardown and signed Workflo receipt. Any missing or invalid element prevents “code verified” promotion. A passing test with missing receipt is incomplete, not verified.

### J-04 Deployment proof
A separate authorized release system supplies build provenance, immutable image digest, deployed environment, rollout ID and post-deployment health check. Nexus independently verifies signature, digests, freshness and source matching. Demo-only human attestation must be visibly lower assurance and cannot satisfy a production gate.

### J-05 Bounded repair plan
Engineer proposes `customer.set_support_tier@1` for five synthetic customers. The exact record ID, expected version, before value, intended after value and action contract are validated. Handrail issues one proposal/preview per record with independent policy, action digest and expiry.

### J-06 Reviewer inbox
Reviewer sees actionable queue sorted by urgency and expiry; can inspect each row's before/after preview, current version, change reason, policy decision, deployment evidence, test/receipt source, expiration, proposer, previous decision log and linked incident. Approval is a separate explicit confirmation. Reject requires reason; approval may capture optional rationale. Self-approval, wrong tenant, stale preview and expired approval are blocked server-side.

### J-07 Sequential repair and partial failure
An authorized engineer requests apply after all required reviews. Handrail Edge applies record A and B, but C has concurrent version change (v14→v15) and returns STALE. Nexus halts; D/E remain NOT_APPLIED. Aggregate NEEDS_HUMAN, and UI distinguishes authorization state from execution state.

### J-08 Reconciliation and recovery
An operator checks authoritative readback for A/B. New previews for C/D/E invalidate old approvals; reviewer signs each new version; then explicit apply resumes. Or reviewer denies; mission remains blocked. Conditional undo of applied records is a **new** separately authorized action with version check, never automatic set-wide rollback.

### J-09 Evidence export
Auditor downloads evidence tree with manifests, verification statuses, signer identities and source hashes. Export includes incomplete and rejected items, no reconstructed success claims. Offline verifier catches tampering, missing references and unauthorized tenant access.

### J-10 Service disruption
When model or Workflo fails, Nexus marks incomplete but Handrail still permits stop, readback, reconciliations and approved conditional undo. When Handrail is down, no new target writes. Network retries never fabricate observed business outcome.

## 6. Functional requirement catalogue
| ID | Capability | Priority | Acceptance |
|---|---|---|---|
| NX-F-001 | Unified mission identity | P0 | same mission ID in UI, API, CLI and evidence |
| NX-F-002 | Explicit identity mapping | P0 | tenant mismatch blocked pre-dispatch |
| NX-F-003 | OIDC human sessions and CSRF | P0 | role/revocation tests pass |
| NX-F-004 | Persona role matrix | P0 | reviewer != proposer enforced on server |
| NX-F-005 | Ticket and immutable repo binding | P0 | exact source SHA recorded, no moving branch reference |
| NX-F-006 | Workflo investigation integration | P0 | correct run ID, state, owner |
| NX-F-007 | Bounded planner and tool gateway | P0 | invalid tool denied |
| NX-F-008 | Separate execution/QA/trust states | P0 | incomplete result cannot display PASS |
| NX-F-009 | Offline receipt verification | P0 | tampered receipt fails |
| NX-F-010 | Signed Workflo attestation | P0 | wrong tenant, audience, signature rejected |
| NX-F-011 | Deployment provenance binding | P0 | image/source/rollout/health match required |
| NX-F-012 | Handrail typed action adapter | P0 | no arbitrary SQL or Nexus target access |
| NX-F-013 | One-row bounded preview | P0 | max_rows=1 enforced by Handrail |
| NX-F-014 | Five-record repair set | P0 | five independent proposal IDs |
| NX-F-015 | Reviewer approval inbox | P0 | preview, evidence, history before decision |
| NX-F-016 | Approval digest and expiry | P0 | changed value/version invalidates prior approval |
| NX-F-017 | Sequential apply with stop-on-stale | P0 | exactly 2 applied, 1 stale, 2 untouched fixture |
| NX-F-018 | Readback reconciliation | P0 | unknown result never marked successful |
| NX-F-019 | Fresh preview / re-review flow | P0 | old approvals rejected |
| NX-F-020 | Conditional separate undo | P1 | independent approval + current-value check |
| NX-F-021 | Mission event ledger | P0 | immutable ordered hashed history |
| NX-F-022 | Durable outbox/inbox | P0 | duplicate requests cause one effect |
| NX-F-023 | Fencing and recovery | P0 | restart no double dispatch |
| NX-F-024 | Tenant-scoped evidence export | P0 | offline verifier recognizes missing digest |
| NX-F-025 | Web/CLI shared read model | P0 | state parity in same user session |
| NX-F-026 | Action search/filter/pagination | P0 | status/tenant scoping correct |
| NX-F-027 | Agent Trace inspector | P1 | tools, grants, evidence and status visible |
| NX-F-028 | Workflow canvas | P1 | canonical saga vs bounded agent graph shown accurately |
| NX-F-029 | Hybrid model router | P1 | sensitivity and budget policy enforced |
| NX-F-030 | Provenance-aware project memory | P1 | tenant leakage, expiry/revocation tests |
| NX-F-031 | Notifications/alerts | P1 | actionable state with no false urgency |
| NX-F-032 | Read-only shadow pilot lock | P0 | zero partner target writes at CP/Edge/DB |
| NX-F-033 | Emergency safety independence | P0 | Workflo down, Handrail stop/readback works |
| NX-F-034 | Strict production KVM gate | release | no Docker/bwrap downgrade |
| NX-F-035 | Release and action audit | P0 | actor, time, action, plan and signer |
| NX-F-036 | Organization audit/retention | P1 | retention and deletion policy documented |
| NX-F-037 | API idempotency/conflict handling | P0 | repeat same key safe; changed digest 409 |
| NX-F-038 | Accessibility and keyboard UX | P0 | tab, focus, screen reader, modal handling |
| NX-F-039 | Responsive layouts | P0 | no critical horizontal overflow at supported widths |
| NX-F-040 | Truthful empty/error/stale states | P0 | missing data never fake “all verified” |

## 7. Nonfunctional requirements and SLO proposals
| ID | Target | Validation |
|---|---|---|
| NX-NF-01 | zero unauthorized target writes | authz/replay/Edge tests, DB privileges |
| NX-NF-02 | zero cross-tenant evidence access | direct SQL and API negative tests |
| NX-NF-03 | mission recovery with idempotent effects | restart/fencing network partition |
| NX-NF-04 | P95 mission read projection under 500ms on declared demo load | measured benchmark |
| NX-NF-05 | approver action returns authoritative acceptance or explicit pending | end-to-end latency/timeout test |
| NX-NF-06 | no unbounded agent spend | transactional budget reconciliation |
| NX-NF-07 | no unverified success | QA/trust/readback truth table tests |
| NX-NF-08 | server-side disable for shadow and write operations | bypass UI test |
| NX-NF-09 | verified KVM host in strict mode | host observation and adversarial suite |
| NX-NF-10 | accessible controls meeting WCAG 2.2 AA objective | automated and manual audits |
| NX-NF-11 | no secrets in logs/reports | fixture injection + scans |
| NX-NF-12 | export with hash, schema and provenance | independent verification of tampered export |

All numbers are acceptance **proposals**, not presently measured achievements.

## 8. Data model and evidence
Core entities: organization, identity map, project, environment, mission, mission event, run/attempt ref, source revision, QA profile, signed attestation, deployment binding, repair set, Handrail proposal ref, preview, approval binding, action outcome, readback, evidence manifest, model budget and scoped knowledge artifact. Normalize shared IDs rather than copying upstream authority tables. Use append-only mission event history and deterministic projections.

## 9. UX information architecture
Home, Missions, Mission detail, Approval Inbox, Deployments, Agent Runs, Evidence, Activity, Organization Settings. Primary view is a mission workspace: clear incident header, state, code/deployment verification, five-record repair table, activity timeline and links to approval detail. Reviewer role defaults to Inbox. Auditor role defaults to Evidence. See web design v1.2.

## 10. CLI product
One `nexus` command with `auth, project, mission, investigate, verify, deployment, repair, approval, evidence, doctor` command groups. JSON stable output, explicit confirmation gates, same role backend. Never let `--yes` bypass Handrail's required human identity or approval. See CLI spec.

## 11. Acceptance tests for the five-row mission
| Test | Preconditions | Action | Expected |
|---|---|---|---|
| NX-E2E-01 | unapproved mission | engineer starts investigation | Workflo run ref recorded |
| NX-E2E-02 | signed valid QA | verify receipt | CODE_VERIFIED |
| NX-E2E-03 | signed QA forged | verify receipt | blocked |
| NX-E2E-04 | deployment image mismatch | bind rollout | blocked |
| NX-E2E-05 | correct rollout | create repair set | five proposal IDs |
| NX-E2E-06 | reviewer inspects A | open inbox detail | before/after and deployment shown |
| NX-E2E-07 | reviewer approves A–E | five independent approvals | authorized, zero writes until apply |
| NX-E2E-08 | proposer tries own approval | decide action | denied |
| NX-E2E-09 | C version concurrently changed | apply in sequence | A/B applied, C stale, D/E untouched |
| NX-E2E-10 | process restarts after B | restart saga | one effect each and correct stop |
| NX-E2E-11 | refresh previews | re-evaluate C/D/E | old approvals invalidated |
| NX-E2E-12 | reviewer reapproves | resume apply | all valid records reconciled |
| NX-E2E-13 | auditor tampers evidence | verify export | failed verification |
| NX-E2E-14 | production partner shadow | attempt apply | denied at all layers |

## 12. Risks and dependencies
AI hallucinated root cause, KVM not production-qualified, deployment provenance weak, tenant-mapping drift, self-approval, target version changes, disconnected Edge, vendor privacy leakage, missing independent QA, outbox replay, user misunderstanding demo limitations and untested recovery. Each maps to one or more tests and a release gate in the roadmap.

## 13. Success measures
Demo: three clean end-to-end runs with unedited evidence; reviewers can explain why C stops; measured time from ticket to reconciled synthetic outcome; zero false success states; zero unauthorized writes. Partner shadow: number of legitimate proposals, would-deny/would-approve accuracy assessed with customer, reviewer minutes, integration effort, observed zero writes, ability to audit decisions. Avoid claiming incidents “prevented” from hypothetical shadow decisions.

## 14. Explicit release decision
**Nexus v1.0 is a specification, not a product launch.** Shipping any customer write flow requires Handrail G7, independent partner controls and Workflo production execution qualification wherever untrusted code is executed. The 12-day pilot is a vertical slice and discovery tool; it does not close production readiness.
