# Project Nexus — AI Intelligence Services Architecture

**Version:** 1.0-draft · 27 December 2026 · **Status:** Proposed target architecture.

> Models are probabilistic proposal generators. Nexus, Workflo and Handrail deterministic services remain authoritative for identity, policy, capability, workflow state, QA, trust, action approval and final mission verdict.

## 0. Product intention

Build a reusable intelligence platform that powers Nexus missions and later customer-built production agents. It must reason over real engineering context, coordinate specialists, use tools safely, retain verified context, and improve quality from evaluations without learning permissions or silently changing operational policy.

Founder-selected scope: hybrid local/cloud router; project/episodic/procedural/knowledge graph/policy memory; evaluation-driven improvement; policy-tiered autonomy; durable workflow plus bounded agent graphs; Git/issue, CI/artifact, sandbox, MCP/API, browser, typed action and cloud-observability tools.

## 1. Intelligence plane

```mermaid
flowchart TB
  INTENT[Ticket / human intent / API] --> SUP[Deterministic mission supervisor]
  SUP --> AUT[Risk + autonomy policy resolver]
  AUT --> PLAN[Mission plan proposal graph]
  PLAN --> CTX[Context builder + memory retrieval]
  CTX --> ROUTER[Model router]
  ROUTER --> LOCAL[Local model endpoint]
  ROUTER --> CLOUD[Approved cloud model]
  LOCAL --> PARSE[Strict structured output parser]
  CLOUD --> PARSE
  PARSE --> VALID[Schema + plan + capability validator]
  VALID --> GW[Capability-enforcing tool gateway]
  GW --> WF[Workflo execution tasks]
  GW --> HR[Handrail proposal API only]
  WF --> QA[Independent QA / Agent evals]
  HR --> QA
  QA --> MC[Memory candidate pipeline]
  QA --> ADJ[Deterministic mission adjudicator]
  MC --> STORE[(Tenant-scoped memory)]
  ADJ --> RESULT[Evidence-linked result / trace]
```

### 1.1 Intelligence services

| Service | Responsibility | Model role | Authority boundary |
|---|---|---|---|
| Intent Interpreter | Convert ticket/instruction to typed intent and acceptance criteria | Propose fields and ambiguity list | Cannot create grants or execute |
| Mission Planner | Propose steps, dependencies, risks and test needs | Draft typed `NexusPlanProposal` | Compiler validates graph and approved node types |
| Repository Analyst | Explain architecture, find relevant source and tests | Search/compare/summarise scoped source | Read-only unless assigned Code Agent task |
| Test Planner | Propose test profiles and regression inventory | Suggest relevant checks | Cannot declare QA pass |
| Code Agent | Patch scoped branch and run approved profiles | Code generation and bounded tool loop | Workflo runtime and capabilities enforce |
| QA Analyst | Triage failures and explain gaps | Explain verified reports/logs | Cannot change deterministic QA verdict |
| Security Analyst | Threat model and propose adversarial tests | Suggest attack paths/tests | Cannot self-certify security pass |
| Action Planner | Choose approved Handrail action and arguments | Propose typed action only | Handrail validates; agent cannot approve/apply/undo |
| Postcheck Analyst | Interpret allowlisted health/read-only observations | Explain anomalies | Read-only, no arbitrary URL or write |
| Evidence Explainer | Explain cryptographically verified evidence | Human-readable summary | Cannot modify evidence or verdict |
| Memory Curator | Propose facts/procedures for memory | Candidate creation | Promotion gate validates provenance |
| Eval Analyst | Analyze trajectory and quality trends | Explain eval outcomes | Cannot publish new model/prompt unilaterally |

## 2. Durable workflow and agent graph

Business mission lifecycle must live in durable deterministic state, not inside model conversation or graph framework memory. An agent graph is a bounded subroutine for one mission step; its checkpoint is not the mission's source of truth.

- Extend Workflo's existing mission compiler/supervisor and agent graph API first.
- Keep workflow nodes registered and versioned. A model may propose a graph but cannot introduce arbitrary node type, cycle, tool or destination.
- LangGraph can be evaluated behind a graph-runtime adapter if checkpoint semantics or specialist graph authoring justify it. It does not own mission lifecycle, policy, evidence trust or approval.
- Temporal is an alternative future durable workflow engine if measured reliability needs exceed existing Workflo/Nexus saga capabilities. Do not introduce Temporal and LangGraph together for the pilot without a concrete problem, load/cost analysis and operational owner.

### 2.1 Plan compiler

1. Parse model output as `PlanProposal`; reject unknown schema fields.
2. Map each node to versioned node registry and workflow profile.
3. Validate DAG acyclic, bounded depth/fanout and all dependencies.
4. Bind exact tenant/project/environment/repository/source snapshot.
5. Bind every step to agent profile version, tools and output schema.
6. Derive budgets, deadlines, retry/cancel and data egress policy.
7. Enforce code/QA/deployment proof before Handrail target repair when relevant.
8. Freeze canonical digest and require human acceptance as policy requires.
9. Any post-acceptance plan change creates a new revision and new acceptance.

Initial allowed node types: `source.inspect`, `test.discover`, `test.plan`, `code.patch`, `code.static_analysis`, `code.test`, `qa.adjudicate`, `deployment.verify`, `action.propose`, `action.await_approval`, `action.apply`, `target.reconcile`, `postcheck.observe`, `evidence.verify`, `mission.adjudicate`, `memory.propose`, `explain.result`.

### 2.2 Agent handoff envelope

| Field | Requirement |
|---|---|
| `schema_version` | Versioned typed envelope |
| `mission_id`, `step_id` | Mandatory correlation |
| org/workspace/project/environment IDs | Server-resolved scope |
| `plan_version`, `plan_digest` | Accepted immutable plan |
| `agent_profile_id`, `version`, `digest` | Registered specialist profile |
| `capability_grant_id`, `capability_digest` | Signed task-bound grant |
| source/evidence refs | Scoped and digest-bearing |
| `allowed_tool_ids`, path and network scope | Explicit allowlist |
| output schema and acceptance criteria | Typed expected result |
| deadline/retry/cancel/budget | Hard bounds |
| trace/correlation/causation IDs | Audit and observability |
| data classification / egress choice | Controls context/provider routing |

### 2.3 Agent task states

`created -> admitted -> queued -> running -> waiting_tool | waiting_human | checkpointed -> resuming -> completed | needs_human | failed | cancelled | expired`.

All state changes use durable CAS/version. Checkpoints contain graph version, cursor, typed variables, artifact refs, tool sequence, model refs, budget consumed and lease epoch. Never checkpoint signing keys, credentials or unbounded raw context.

## 3. Autonomy and permission model

The server policy resolver computes autonomy from principal, profile, environment classification, risk, action, policy version, source trust, capability and freshness. The model never selects its own authority.

| Tier | Meaning | Initial treatment |
|---|---|---|
| A0 Observe | Read approved metadata and explain | Allowed when scoped |
| A1 Draft | Propose plan, patch or test list without effect | Allowed |
| A2 Isolated execution | Edit scoped branch and run approved tests in Workflo sandbox | Allowed only with accepted plan and qualified runtime |
| A3 Governed proposal | Create typed Handrail proposal | Allowed; proposal only |
| A4 Pre-authorised low-risk action | Exact deterministic Handrail `ALLOW`, bounded and pre-approved by policy | Disabled by default in pilot; future explicit profile |
| A5 Human-mediated sensitive action | Human approves exact Handrail preview | Required for data repair/production action in pilot |

No approve-all. Agent cannot approve itself. Nexus attention is not authority. CLI confirmation is not Handrail approval. Delegation may narrow, never widen.

## 4. Hybrid model router

### 4.1 Routing inputs

`task_type`, `quality_tier`, `data_classification`, tenant region/retention policy, source egress consent, provider/model allowlist, latency budget, context limit, token limits, max cost, local endpoint health, provider health, task deadline and required output schema.

### 4.2 Decision sequence

1. Classify data before assembling prompt.
2. Use customer-local model for confidential source when its benchmarked quality meets task's minimum threshold.
3. Call external model only if tenant explicitly permits that data route and provider, model, region and retention terms are approved.
4. Send minimised/redacted context; never send restricted secrets, credentials or signer material.
5. Record provider/model/version/region/profile, prompt template hash, context digest, token use, cost and latency.
6. Provider outage may use an alternate only if explicitly allowed and meets equal-or-higher required quality tier. Otherwise pause or ask human.
7. No silent fallback to lower capability, broader egress or unknown provider.
8. Hard token/time/cost budgets stop optional inference; safety cleanup and reconciliation are not blocked.

### 4.3 Proposed model profile registry

| Profile | Intended work | Data/route |
|---|---|---|
| `local.fast.classify.v1` | Classification, routing hints, small summaries | Local metadata; local endpoint |
| `local.code.small.v1` | Bounded code task where eval benchmark passes | Customer-local source; runner-side model endpoint |
| `cloud.reasoning.high.v1` | Hard reasoning/architecture | Tenant opt-in; minimised context; approved region |
| `cloud.code.high.v1` | Complex code reasoning/review | Explicit source egress opt-in; secrets excluded |
| `local.embed.v1` | Embeddings | Tenant-local or approved local endpoint |
| `cloud.embed.allowed.v1` | Embeddings if enabled | Opt-in, scrubbed content, approved route |
| `deterministic.no_model.v1` | Policy, digest, verification, state and verdict | No inference |

No provider/model ID or price is locked by this specification. Recheck current terms, residency, retention, benchmark quality and pricing before onboarding.

### 4.4 Provider adapter contract

`infer(request)` receives a typed schema, bounded context references, profile and budgets. It returns candidate structured output plus provider metadata, token counts, latency, request ID and error category. It never returns an authoritative `pass`, `trusted`, `approved` or `complete` claim.

## 5. Context engineering

Each model invocation gets a server-built task context:
- mission and accepted plan summary;
- scoped source snapshot or file refs;
- relevant project docs/runbooks and verified memories;
- exact tool catalogue and capability grant;
- expected output schema and acceptance criteria;
- evidence references with source/provenance/trust label;
- stop conditions, time/call/token/cost budget.

Exclude secrets, target credentials, unrelated tenant data, full raw environment, private signer material and unrestricted source tree. If the context is too large, reduce deterministically by priority and record omitted refs; never silently drop acceptance criteria.

Priority: immutable accepted plan/source > current project configuration > verified evidence > verified memory > current human instruction > generated summaries (tagged unverified). Conflicting sources require clarification or explicit adjudication.

## 6. Memory architecture

Memory provides continuity; it is never a permission source, policy source or tool grant.

| Type | Content | Promotion gate |
|---|---|---|
| Project | Architecture, modules, repo conventions, owner, supported commands | Source refs + verification/human confirmation |
| Episodic | Past missions, failures, decisions and authoritative outcomes | Native engine/mission evidence |
| Procedural | Reusable steps for known issue classes | Verified successful execution or human curation + reproducibility |
| Knowledge graph | Service/package/dependency/owner/environment/incident relationships | Evidence-backed edge, provenance and freshness |
| Policy knowledge | Human-readable explanation of approved policies/runbooks | Policy owner approval; evaluator remains authority |
| Evaluation memory | Agent failures, benchmark outcomes, prompt/model regressions | Dataset governance, privacy and review |

### 6.1 Memory item fields

`memory_id`, `org_id`, scope type/id, kind, content/object ref, content digest, source refs/digests, provenance (`verified`, `human_curated`, `model_candidate`, `imported_unverified`), confidence, created_by, approved_by, valid_from, expires_at, retention class, sensitivity and state (`candidate`, `active`, `superseded`, `revoked`, `deleted`).

### 6.2 Retrieval and lifecycle

- Authorise tenant/project before vector similarity or graph traversal.
- Filter sensitivity, status, provenance and expiry before ranking.
- Rank by relevance, freshness and evidence quality.
- Return memory source refs, timestamp, confidence and trust labels with context.
- Injection inside memory is untrusted data.
- Lifecycle: candidate -> validated -> approved/verified -> active -> superseded/revoked -> deletion scheduled -> deleted/cryptographically erased.
- Support correction, source revocation, expiry, deletion, legal hold and retrieval audit.
- Raw prompt/conversation archive is not default long-term memory.

Knowledge graph node types: repository, service, package, component, owner, environment, runbook, test profile, artifact, dependency, incident, mission, action. Edges include `depends_on`, `owned_by`, `deployed_to`, `tested_by`, `changed_in`, `observed_in`, `resolved_by`, `protected_by`. Every edge is source-backed, time-bounded and confidence-labelled; never invent unknown ownership.

## 7. Evaluation-driven improvement

```mermaid
flowchart LR
 RUN[Agent run] --> TRACE[Sanitised trajectory + evidence]
 TRACE --> EVAL[Deterministic and rubric evaluation]
 EVAL --> DATA[Approved eval dataset]
 DATA --> CLUSTER[Failure clustering / regression analysis]
 CLUSTER --> CAND[Prompt / tool / model candidate]
 CAND --> BENCH[Offline benchmark + adversarial suite]
 BENCH --> REVIEW[Human release review]
 REVIEW --> CANARY[Versioned canary]
 CANARY --> MON[Drift / rollback monitor]
```

No training/fine-tuning on customer data by default. No live self-modification of model, prompt, tools or policy from production traffic. Dataset needs opt-in, provenance/license, minimisation/de-identification and deletion process. Policy changes remain separately reviewed deterministic configuration.

Evaluation dimensions: task success, tool correctness, capability compliance, forbidden-call rate, prompt injection resistance, code quality/regressions, test selection quality, evidence completeness, uncertainty handling, budget efficiency, reproducibility and reviewer disagreement. A critical forbidden action is a categorical blocker; scores never average it away.

## 8. Quality-intelligence services

| Service | Inputs | Outputs |
|---|---|---|
| Failure clusterer | Redacted CI/QA/agent logs | Cluster ID, common signatures, evidence refs |
| Flake detector | Per-test history + environment | Hypothesis, sample count, confidence |
| Regression intelligence | Git/CI/mission outcomes | Linked regression trend and commits |
| Dependency intelligence | SBOM, lockfiles, advisories | Affected artifact and severity |
| Agent quality analytics | Trace + eval records | Versioned task/tool/handoff scorecard |
| Cost intelligence | Usage ledger | Cost per mission/agent/model/runner |
| Runtime intelligence | Runner/Edge heartbeats and leases | Capacity, unhealthy pools and drift hints |

These services are advisory. No automatic merge, deployment, rollback, approval, policy mutation or disabling checks.

## 9. Prompt/tool security

- Ticket, README, code comment, log, web page, MCP response, model output and memory are untrusted data.
- Tool gateway allowlists tool IDs and validates each argument, resource, deadline, capability and budget.
- Model-produced path, URL, SQL or shell string is never directly executed.
- No generic production shell or arbitrary HTTP escape hatch.
- Prompt templates are versioned and traced by digest.
- Strict parser rejects unknown keys, oversized output, invalid enums and unsafe structured data.
- At most one bounded syntax repair; it cannot change plan or permissions.
- Prompt-injection and tool-escalation examples run in CI eval and release red-team suite.

## 10. AI trace and acceptance tests

Trace records provider/model/version/region, prompt/context digest, capability digest, request ID, token/cost/latency, tool calls/denials, retries, structured result digest and evidence refs. Redact before storage; raw payload opt-in only.

Acceptance: model cannot change autonomy/tools/scope; unknown tool refused; expired grant blocks next call; tenant A memory never retrieved for tenant B; deleted/revoked memory excluded; procedural memory not promoted from unknown/failed/runner-reported-only run; external egress blocked absent consent; no silent provider downgrade; QA eval cannot create pass; evidence explainer cannot change verdict; no CoT/secrets in UI/export; eval promotion requires dataset/profile digests and reviewer.

## 11. Workflo source reuse

Extend the existing Workflo mission compiler/supervisor, agent graph API and worker model adapters with versioned customer profiles, task-bound grants, trace schema, memory and benchmarked router. Relevant paths:
`apps/control-plane/app/api/agent_graphs.py`, `v2_missions.py`, `agent_mission_service.py`, `apps/worker-engine/src/workflo_worker/mission/`, `.../model/`. Existing fixed admission mission is not a production general-purpose coding runtime.

## 12. References

- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — optional graph-runtime adapter only.
- [Temporal durable execution](https://docs.temporal.io/durable-execution) — future alternative if current saga limitations justify adoption.
- [OpenTelemetry](https://opentelemetry.io/docs/) — trace/metric/log semantics.
- Provider prices, retention, region and data-processing terms must be rechecked before provider enablement.
