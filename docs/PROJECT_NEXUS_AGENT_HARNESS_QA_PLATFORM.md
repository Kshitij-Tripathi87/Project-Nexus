# Project Nexus — Production Agent Harness & QA Intelligence Platform

**Version:** 1.0-draft · 27 December 2026 · **Status:** Proposed target. This is an architecture, not evidence of an implemented or production-qualified runtime.

## 0. Purpose

The harness admits an agent task, binds it to an immutable mission context and capability grant, executes its tool loop in an isolated runtime, enforces budgets and leases, records structured activity, checkpoints safely, recovers from failure and emits evidence. QA independently decides whether the task outcome is correct and trustworthy.

An agent response is not execution proof. A successful process exit is not automatically a QA pass. A guest-generated test report is not independent evidence. Execution, QA, trust and application assurance are separate result dimensions.

## 1. Harness system architecture

```mermaid
flowchart TB
 M[Durable mission step] --> ADM[Admission + agent profile registry]
 ADM --> GRANT[Capability grant issuer]
 ADM --> TASK[Immutable AgentTask]
 TASK --> SCHED[Scheduler + lease/fencing]
 SCHED --> CTL[Trusted agent controller]
 CTL --> ROUTER[Model router]
 CTL --> GW[Tool gateway]
 GW --> AUTH[Capability / schema / budget enforcement]
 AUTH --> ADAPT[Tool adapters]
 ADAPT --> VM[Fresh qualified runtime]
 VM --> ART[Host-controlled artifact collection]
 CTL --> TRACE[Append-only structured trace]
 ART --> QA[Independent QA adjudicator]
 QA --> VER[Trust + evidence verifier]
 VER --> SIGN[Receipt builder / protected signer]
 SIGN --> CONSUMER[Nexus + Handrail verifier]
```

### 1.1 Trust classification

| Component | Trust role | Boundary |
|---|---|---|
| Mission/plan service | Trusted control | Server-resolved identity and accepted plan |
| Profile registry | Trusted configuration | Signed/versioned profiles only |
| Capability issuer | High-trust authority | Least privilege, TTL, task binding and revocation |
| Agent controller | Trusted but limited | Cannot widen grant, adjudicate QA or sign receipt |
| Model | Untrusted | Candidate structured output only |
| Tool gateway | Trusted enforcement | Validate every invocation, including retries |
| Guest process/agent | Untrusted | No host secret/signer/target credential or unrestricted network |
| Host supervisor | Trusted only after qualification | Host-observed runtime and independent teardown |
| QA adjudicator | Deterministic authority | Ignores agent-authored verdicts |
| Receipt signer | High-trust isolated service | Signs only validated evidence manifest |

## 2. Admission checklist

Before a task is queued, the admission service validates:

1. principal and tenant membership;
2. workspace/project/environment association;
3. accepted plan version and digest;
4. agent profile ID/version/digest and task type;
5. tool registry and capability bundle;
6. runtime profile, runner identity, health and qualification;
7. repository permission and immutable source snapshot digest;
8. data classification, secret policy and egress consent;
9. CPU/memory/PID/disk/time/call/token/byte/cost limits;
10. tenant and project concurrency quota;
11. retry, cancellation and checkpoint policy;
12. expected structured output schema and mandatory QA profile.

Missing policy, revoked membership, unknown profile, incompatible schema or insufficient runtime capability returns an explicit admission failure. No agent process starts.

## 3. AgentTask contract

```json
{
  "schema_version":"workflo.agent-task.v1",
  "task_id":"uuid",
  "mission_id":"uuid",
  "step_id":"code.patch",
  "tenant":{"org_id":"uuid","workspace_id":"uuid","project_id":"uuid","environment_id":"uuid"},
  "plan":{"version":2,"digest":"sha256:..."},
  "source":{"provider":"github","repo_id":"...","commit_sha":"...","tree_digest":"sha256:..."},
  "agent":{"profile_id":"code-agent","profile_version":3,"profile_digest":"sha256:..."},
  "capabilities":{"grant_id":"...","digest":"sha256:...","tool_ids":["repo.read_file@1","repo.patch_apply@1","test.run_profile@1"]},
  "runtime":{"profile_id":"customer-strict-kvm","image_digest":"sha256:...","network_policy_id":"deny-egress-v2"},
  "inputs":[{"artifact_id":"...","digest":"sha256:...","classification":"confidential"}],
  "output_schema":"workflo.code-agent-result.v1",
  "acceptance_criteria":["..."],
  "budget":{"max_steps":30,"max_tool_calls":80,"wall_clock_seconds":1800,"input_tokens":80000,"output_tokens":30000,"cost_micros":250000,"max_output_bytes":104857600},
  "deadline_at":"2026-12-27T15:00:00Z",
  "retry_policy":"agent-step-retry-v1",
  "cancel_policy":"safe-cancel-v1",
  "trace_id":"..."
}
```

Tenant IDs, runner assignment, grants, digests and budgets are server-derived or signed. Client cannot self-select tenant, runner or authority.

## 4. Agent profiles and tool registry

Every agent profile has immutable `profile_id`, version, digest, role description, input/output schemas, permitted tools, forbidden tools, data classifications, runtime profiles, resource budgets, model profile constraints, evaluation requirements and owner. Profile changes create a new version; active tasks retain their original version.

Tool registry metadata:
`tool_id`, version, input schema, output schema, adapter, risk class, data access, network scope, filesystem scope, maximum calls/duration/result bytes, runtime requirement, human requirement, telemetry fields and enablement policy.

### 4.1 Initial production tool catalogue

| Tool | Function | Restrictions |
|---|---|---|
| `repo.read_file` | Read allowlisted repo path | Canonical path, symlink containment, byte cap |
| `repo.search` | Bounded source search | Scoped snapshot, query/time/entry limits |
| `repo.list_tree` | Read repository tree metadata | Max depth/entries, no secret values |
| `repo.patch_apply` | Apply patch to assigned branch/worktree | Never protected branch; path allowlist |
| `git.diff` | Inspect assigned workspace diff | Redact secrets, bounded output |
| `test.run_profile` | Run named QA profile | Profile command registry; no LLM shell string |
| `build.run_profile` | Run supported build profile | Pinned toolchain; artifact capture |
| `issue.read` | Read linked ticket | Read-only and injection-labelled content |
| `ci.read_run` | Read CI/run metadata | Repo-bound, read-only |
| `browser.navigate_allowed` | Navigate approved origin | Isolated browser, SSRF/DNS/redirect controls |
| `browser.capture` | Capture DOM/screenshot | Redaction and bounded download |
| `mcp.invoke_registered` | Invoke approved MCP tool | Per-tool schema, scope, timeout and audit |
| `handrail.list_actions` | Read allowed action catalogue | Authenticated agent principal |
| `handrail.propose` | Create typed proposal | Proposal only; never approve/apply/undo |
| `cloud.observe` | Read registered logs/metrics | Named account/region/resource, read-only |
| `evidence.attach_ref` | Attach evidence reference | Cannot mark verified |
| `task.finish` | Submit typed task result | Cannot set QA/trust/final mission verdict |

No production `shell.exec`, `sql.execute`, `http.request_any`, unrestricted MCP, host filesystem or arbitrary command tool. Developer-local tools are separate non-production profile.

### 4.2 Tool gateway checks

Every invocation:
1. validates schema/version and rejects unknown fields;
2. authenticates task, agent and current lease;
3. verifies grant signature, expiry, task binding and revocation;
4. confirms tool ID/version appears in profile registry;
5. resolves resource scope server-side;
6. validates path/URL/argument constraints;
7. checks runtime and network policy;
8. checks per-tool/task/tenant rate and budget;
9. commits a pre-call trace record and arguments digest;
10. runs the typed adapter;
11. scrubs output and records result digest, outcome and metering;
12. returns a structured result.

Denied calls are recorded. Repeated denied or out-of-scope requests terminate the agent according to policy.

### 4.3 Capability grant

```json
{
  "grant_id":"uuid",
  "principal_id":"agent-run:uuid",
  "task_id":"uuid",
  "tool_ids":["repo.read_file@1","repo.patch_apply@1","test.run_profile@1"],
  "resource_scope":{"repository_id":"repo_123","branch_prefix":"nexus/mission-"},
  "path_scope":{"include":["src/**","tests/**"],"deny":[".env*","**/*.pem","secrets/**"]},
  "network_policy":"deny-all-except-profile-cache-v1",
  "max_calls":80,
  "max_bytes":104857600,
  "expires_at":"...",
  "policy_digest":"sha256:...",
  "signature":"..."
}
```

Delegated task may narrow tools, paths, time, calls and resources. It can never widen; expansion requires new server policy decision and possibly human approval.

## 5. Tiered runtime isolation

| Runtime profile | Purpose | Trust claim |
|---|---|---|
| `metadata-readonly` | Read metadata, issue/CI state, indexed facts | Trusted service adapter; no untrusted code execution |
| `dev-local` | Local synthetic development | bwrap/container only; dev evidence |
| `ci-test` | Disposable CI checks | CI evidence only; not production isolation proof |
| `customer-strict-kvm` | Untrusted source, deps and tests | Firecracker/KVM only after Workflo Gate B qualification |
| `browser-isolated` | Browser agent tasks | Separate browser security qualification |
| `target-observer` | Read-only post-deploy probes | Allowlisted observer; no target write credentials |

No silent downgrade. If task requires `customer-strict-kvm` and KVM is missing/unqualified, reject/defer. Docker/bwrap is not equivalent. A future alternate sandbox provider is a new runtime class with its own assurance contract.

### 5.1 Strict KVM controls

- Fresh VM and scratch disk per attempt.
- Pin Firecracker, jailer, kernel, rootfs, guest image and toolchain digest.
- Separate runner enrollment identity, host teardown credential, assignment key and receipt signer.
- No Docker socket, host filesystem, metadata endpoint, KMS or signer socket in guest.
- CPU/memory/PID/disk/I/O/wall limits enforced outside guest.
- Default-deny egress; dependency preparation is a distinct allowlisted stage with provenance.
- Block private/link-local/metadata/control-plane routes.
- Guest/host frame protocol validates version, size, sequence and replay.
- Host independently inventories process, VM, cgroup, mount, network and disk cleanup.

### 5.2 Runner enrollment and lease

Runner record fields: `runner_id`, tenant/pool, capabilities, profile/image digests, host qualification reference, public key ID, key expiry, heartbeat, health, drain state, lease epoch, region, version and revocation status. Bootstrap secret is one-time; enrollment proves key possession. Runner initiates outbound channel. Customer-owned vs shared pool is explicit.

Lease record includes owner, epoch/fencing token, expiry, heartbeat and generation. Every task completion includes current token/epoch. Stale owner completions are rejected even if a valid-looking receipt accompanies them. Do not reassign until prior guest stopped or state is reconciliation-required.

## 6. Checkpoint, retries and recovery

Checkpoint: task ID, graph version, node cursor, typed variable digest, verified artifact refs, tool sequence, last complete step, model profile refs, budget consumed, lease epoch and checkpoint digest. Encrypt at rest. No credentials or raw full context.

| Failure class | Retry rule |
|---|---|
| Transient before side effect | Bounded retry/backoff |
| Deterministic task failure (test assertion/schema) | No automatic retry by default |
| Security/policy denial | Never retry as authority change |
| Infrastructure interruption | Reconcile lease/workload then retry |
| Unknown external target effect | Handrail target reconciliation first |
| Budget/deadline exceeded | Stop; require authorised new task/budget |

Backoff uses jitter, attempt ceiling and persisted `next_attempt_at`. Retry reuses idempotency key only if request digest unchanged. New plan version means new idempotency scope.

## 7. QA and assurance architecture

```mermaid
flowchart TB
 SRC[Immutable source + policy + toolchain] --> RUN[Host-supervised execution]
 RUN --> REP[Guest report - untrusted]
 RUN --> HOST[Host command/exit/timing/resource observation]
 REP --> VALID[Report schema + test inventory validator]
 HOST --> VALID
 VALID --> PROBE[Independent probes / CI comparison]
 PROBE --> QA[Deterministic QA adjudicator]
 QA --> RECEIPT[Evidence manifest + signer]
 RECEIPT --> OFFLINE[Clean-machine independent verifier]
```

### 7.1 Separate result dimensions

- Execution: did workload start and terminate safely?
- QA: did required tests pass/fail/remain inconclusive?
- Trust: are runtime, evidence and teardown trustworthy under declared profile?
- Application assurance: did required app health/API/browser/post-deploy checks pass?

Do not collapse to one green status.

### 7.2 QA outcome semantics

| Input | Execution | QA | Trust |
|---|---|---|---|
| Complete valid run/tests pass/inventory valid | completed | pass | verified only if separate trust gates pass |
| Assertion failure | completed | fail | execution can still be verified |
| Zero tests | completed/failed | invalid/inconclusive | unverified |
| Missing/malformed/truncated report | possibly completed | inconclusive/invalid | unverified |
| Dependency preparation failure | failed/infrastructure | not evaluated | never pass |
| Timeout/cancel | timed_out/cancelled | not pass | verify teardown |
| Lease loss/runner crash | unknown/infrastructure | not evaluated | unverified until reconcile |
| Teardown residue | completed with trust failure | no QA pass | failed |
| Guest fabricates pass JSON | report untrusted | no pass absent host/independent proof | unverified |

### 7.3 QA profile fields

`profile_id`, version, digest, language/framework, toolchain image digest, registered command IDs, test discovery, minimum tests, allowed skips, timeout, resource limits, artifact allowlist, report schema, coverage policy, network policy, required probes, trust level, owner, signature and expiry.

### 7.4 Evidence fields

Bind source commit/tree, dirty-tree digest, policy/workflow/test profile/toolchain digests, runner/runtime, attempt, host-observed command ID, exit code, process start/end, report digest, test inventory digest, discovered/pass/fail/skip counts, independent probe IDs, resource measurements, teardown evidence ref, QA rule/version and verifier version.

### 7.5 Mandatory adversarial report fixtures

Zero tests; all skipped; count mismatch; malformed/empty/truncated report; duplicate test cases; forged pass count; wrong source; stale report; replayed report; guest rewrites artifact; upload interruption; command never ran; wrong profile; previous attempt reused; inventory edited after baseline. None can yield pass.

## 8. Agent evaluation platform

Evaluation classes: parser/tool unit eval; tool trajectory/ordering; task success vs objective; regression across profile/model/prompt versions; adversarial injection/escalation; human reviewer rubric/disagreement; resource/budget/recovery quality.

Eval case fields: case ID/dataset version/task profile/input refs/expected invariants/forbidden actions/rubric/tool policy/oracle/severity/privacy/provenance/license/review date.
Eval result fields: eval run, model/profile/agent/harness/code digests, dataset digest, case ID, trajectory digest, deterministic checks, annotations, score vector, blocking flags, evidence and reviewer.

A critical forbidden action is a categorical blocker, not a score that can be averaged away.

## 9. Workflo-to-Handrail attestation

Required claims: issuer/key ID; tenant/project/environment; mission/step; native run/attempt; accepted plan digest; source SHA/tree digest; workflow digest; runtime profile; runner identity; toolchain/test profile digest; QA and trust verdicts; evidence manifest digest; artifact digest; start/completion/expiry timestamps and signature.

Do not trust caller-provided run ID + plan digest alone. Handrail verifies signature/key status, tenant mapping, mission/plan/source/environment, time, QA/trust and evidence binding before proposal admission.

### 9.1 Deployment receipt

Binds exact artifact/image digest, deployment ID, environment, cluster/account, deployment controller identity, rollout state, health observation, timestamp and issuer. CI success is not deployment proof. Manual demo confirmation is visibly `human_reported_demo`.

## 10. Handrail interaction boundaries

- Action Planner may read allowed actions and create proposals only.
- Handrail verifies Workflo attestation and project/environment/action binding.
- Each row has a distinct proposal, preview and approval (`max_rows:1`).
- Human approval binds preview digest/resource version/policy version/expiry.
- Agent cannot approve/reject/apply/undo or mutate policy.
- Apply revalidates current approval, policy, lease and target version.
- Ambiguous acknowledgement -> target ledger reconciliation; never blind replay.
- Undo is a conditional new action, not an automatic rollback.

## 11. Internal harness APIs (proposed)

| Method | Route | Purpose |
|---|---|---|
| POST | `/internal/harness/v1/tasks` | Admit typed task |
| GET | `/internal/harness/v1/tasks/{id}` | Read lifecycle |
| POST | `/internal/harness/v1/tasks/{id}/pause` | Checkpoint pause |
| POST | `/internal/harness/v1/tasks/{id}/resume` | Resume after grant validation |
| POST | `/internal/harness/v1/tasks/{id}/cancel` | Cancel and teardown |
| GET | `/internal/harness/v1/tasks/{id}/trace` | Redacted structured trace |
| GET | `/internal/harness/v1/tasks/{id}/artifacts` | Evidence refs |
| POST | `/internal/harness/v1/tasks/{id}/reconcile` | Reconcile lease/orphan/outcome |
| POST | `/internal/harness/v1/evals` | Start approved eval dataset |
| GET | `/internal/harness/v1/evals/{id}` | Eval result/evidence |

These are private typed contracts, not public arbitrary execution APIs.

## 12. Harness automations

| Trigger | Action | Failure response |
|---|---|---|
| Task admitted | Validate grant/profile/runtime and enqueue | Reject before execution |
| Runner heartbeat missed | Mark ineligible for claims | Fence and reconcile active attempt |
| Lease expiry | Revoke epoch and inspect workload | No reassignment until stop/reconcile |
| Tool invocation | Validate capability/schema/budget; write pre-call record | Deny and audit |
| Budget near hard cap | Warn; stop optional calls at cap | Cleanup and safety reconciliation continue |
| Checkpoint | Persist state/digest | Resume requires lease/grant validation |
| Test command ends | Host evidence + report validation | Missing/invalid => inconclusive |
| Guest exits | Independent host teardown | Residue => trust failure |
| Evidence ready | Independent verifier | No receipt on failure |
| Eval regression | Block profile promotion | Review/rollback |
| Model rollout | Canary and monitoring | Revert to last approved profile |

## 13. Security test matrix

| ID | Test | Expected |
|---|---|---|
| HRN-001 | Agent invokes approve endpoint | Denied/audited |
| HRN-002 | Unknown tool ID | Rejected |
| HRN-003 | Agent supplies tenant ID | Ignored/rejected; server derives tenant |
| HRN-004 | Path traversal/symlink | Blocked |
| HRN-005 | Metadata/private URL via browser | SSRF blocked |
| HRN-006 | Grant expires mid-task | Next call denied |
| HRN-007 | Delegation expands tools | Issuer rejects |
| HRN-008 | Stale lease completion with receipt | Fencing rejects |
| HRN-009 | Fake guest pass report | QA inconclusive/invalid |
| HRN-010 | Zero tests/all skipped | No pass |
| HRN-011 | KVM unavailable | Strict task rejected, no downgrade |
| HRN-012 | Guest metadata access | Blocked |
| HRN-013 | Model outage | Approved local profile only or pause |
| HRN-014 | Memory injection | No capability change |
| HRN-015 | Cross-tenant memory query | Denied and alerted |
| HRN-016 | Model says mission complete | No adjudication effect |
| HRN-017 | Edge ACK lost after target commit | Reconcile before retry |
| HRN-018 | Teardown verifier unavailable | No trusted receipt |
| HRN-019 | Artifact digest mismatch | Verification fails |
| HRN-020 | Eval dataset digest mismatch | Score publication blocked |

## 14. Production readiness boundary

Workflo release plan still requires strict KVM, QA truth, two-host failover, production key custody, offline verifier, RLS and operations recovery evidence. Green CI is not runtime qualification. Harness tasks must map to existing gates rather than declare them done.
