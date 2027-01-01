# P28 · Function-level investigation and blind historical evaluation

This increment improves source localization, not production autonomy. Workflo owns ranking, model inference and proposed patch validation. Nexus owns the cohort, receipt custody and offline scoring. P27's authenticated console and single-host queue remain unchanged. This is an opt-in CLI experiment, not a new customer API. No live target access, deployment, repository-script execution or customer data is permitted.

## Implementation and boundaries

- Rank Python functions using lexical rarity, identifier/path matching and repository-local term co-occurrence. Expand the shortlist along imports and possible calls. This is hybrid statistical retrieval, **not** a learned embedding or sound program dependency analysis.
- Supply a bounded shortlist to a real local coding model. The first call selects functions and the second proposes up to four edits across two files. Full functions over the context budget are omitted; absence of context is not evidence of absence of a defect.
- Validate source digests, exact unique statement anchors, shape, overlap, byte limits, syntax and structural changes. A valid patch is a proposal, never authorization or successful QA. An experimental indexed protocol avoids having the model retype original statements, limits the shortlist to eight, selects up to two functions and resolves integer anchors against actual source. It is not the frozen primary protocol.
- Require a non-root Linux process, pinned GGUF weights, llama-cpp-python 0.3.38, local resource limits and seccomp denial of socket creation, connection, process execution and io_uring setup. No arbitrary source is executed. This remains a development sandbox, not Firecracker/KVM isolation. The operator grant binds scope, payload, deadline and model but is not an independently issued production authorization.

## Evaluation contract

Twenty fresh cases across Requests, Flask, Werkzeug, Jinja, Build and tox. The metadata-only selector excludes P27 references and picks eligible fix subjects before June 1, 2026 from one or two changed Python library files. Ten inputs alternate to each model. The model receives only the commit subject and parent-source contexts. Reference paths, line numbers and target changes are withheld from model input. This is procedural blinding on the same host, not independent custody, a training-set exclusion guarantee, or a representative SWE-bench sample. Titles can reveal useful identifiers. Numstat-based selection creates sampling bias. Some subjects concern typing or presentation; do not generalize the result to enterprise incidents.

The primary benchmark retains all initial attempts, including timeouts and failed subprocesses. Infrastructure-only retries are separate; the indexed protocol follow-up is separately labelled and cannot replace a primary score. Each receipt binds case, source snapshot digest where available, model, ranked functions, selection, outcome and patch bytes or failure type. Real inference call digests and token counts appear when a result returns. Ephemeral local Ed25519 signatures detect tampering relative to the committed evidence; these are not independent attestations. The grader opens held-out references only after all initial receipts are sealed, verifies signatures and case/snapshot scope, and compares complete changed library files. Exact match is not a behavioral test. Pool coverage asks whether all changed old-source line spans lie inside ranked functions; selected coverage asks the same for the actual model-selected context. An exact-source mismatch can still be a behaviorally equivalent repair, so do not mislabel it as a failing test suite. No historical package code or proposed patches are executed.

## Reproduction

Use the P27 setup: full public Git clones named requests, flask, werkzeug, jinja, build and tox under a private path, no source checkout or execution, trusted runtime with llama-cpp-python 0.3.38. Use a non-root Linux account, libseccomp, a caller-trusted private model directory and enough RAM for the actual model. Put both trusted runtimes at the respective model roots as runtime/bin/python and weights as model.gguf. Avoid a RAM-backed filesystem for weights on a constrained host. Do not use network inference or customer code. Required pins:

| Model | GGUF SHA-256 |
|---|---|
| [Qwen2.5-Coder-1.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/tree/f86cb2c1fa58255f8052cc32aeede1b7482d4361) | cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046 |
| [Qwen2.5-Coder-3B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/tree/f74adce6aa16316c625447af059dbebe4983757c) | 724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7 |

Use the exact frozen Workflo/Nexus revisions recorded in the evidence when reproducing the primary run. Keep the reference manifest outside inference input. No reference-based editing or retries count as blind. From Nexus root:

```sh
set -eu
umask 077
export PYTHONPATH="$WORKFLO_ROOT/worker/src:$WORKFLO_ROOT/packages/workflo-schema/src:$PWD"
cp integration/p28/evidence/initial/cases.json "$CASE_ROOT/cases.json"
python -m integration.p28.run "$CASE_ROOT" "$SMALL_ROOT" "$OUTPUT" 1.5B
python -m integration.p28.run "$CASE_ROOT" "$LARGE_ROOT" "$OUTPUT" 3B
# On a separate scoring process after sealing predictions, copy cases/withheld to output.
python -m integration.p28.grade "$CASE_ROOT" integration/p28/evidence/initial
```

## Gates

Production NO-GO. Gate B, customer authorization, independent behavioral QA, independently controlled signing and cross-host recovery are not qualified by this offline experiment. Do not enable autonomous execution, production deployment, external inference or Handrail writes. Disable the experiment simply by not invoking its CLI; no existing mission mode, frontend authority or policy is changed.

## Recorded primary results (2027-01-01)

| Measure | 1.5B (10) | 3B (10) | All (20) |
|---|---:|---:|---:|
| Correct top-ranked library file | 7 | 4 | 11 |
| Any correct file in shortlist | 9 | 10 | 19 |
| All reference line spans covered by shortlist | 4 | 5 | 9 |
| Any correct file in model-selected functions | 3 | 0 | 3 |
| All reference line spans covered by selected functions | 1 | 0 | 1 |
| Returned model responses | 5 | 0 | 5 |
| Valid patch proposals | 0 | 0 | 0 |
| Exact historical source matches | 0 | 0 | 0 |
| Rejected by patch validator | 5 | 0 | 5 |
| Blocked or timed out | 5 | 10 | 15 |

All 20 primary receipts were committed locally and published to the Nexus feature branch (remote commit 2b0b39ad02f2cab29a13c8b7ec7d7665cd10e22d82d6bd5950252e24aacaf95a) **before** opening reference diffs. The score file is a deterministic offline comparison, not executed package tests. Five returned responses made ten inference calls. Three failed edit-count checks and two failed exact-anchor validation. Source localization is encouraging, but useful repair accuracy remains unproven: P27's top-file result was 2/6 on a different cohort, so this is not a controlled improvement estimate. Five primary cases timed out or exited in the 1.5B group, ten larger-model cases exited. A concurrent larger-model smoke attempt was killed; two completed original-protocol infrastructure retries also timed out. All such failures remain in the denominator. The larger-model weights were digest-verified and the smoke reached a model-selection call, but this does not qualify a successful historical 3B response.

The benchmark is **FAIL / PARTIAL**: 20 historical cases attempted and scored for retrieval; only 5 completed model responses; no exact validated repair. No behavioral QA. For P29, qualify one model on a suitable hardware runner first, add module-level declarations and imports to the retrievable spans, measure reranking against a frozen cohort, use indexed edits with small context budgets, and require an isolated independent test of every proposed repair. Do not expand agent autonomy to compensate for a poor model.

## Indexed follow-up and failure analysis

Two blocked 3B cases (Requests-2 and Flask-1) were preselected before references opened, using the post-freeze indexed protocol. The diagnostic code and cases were fixed before the primary scoring and no change was made during execution. Primary references were opened while this separate diagnostic continued, so report this as a follow-up, not a fresh independent blind batch.

| Case | Actual inference | Selected full reference span | Validator | Exact repair |
|---|---|---|---|---|
| Requests-2 | Two real 3B calls | No | Valid proposal in wrong file | No |
| Flask-1 | Two real 3B calls | Yes | Rejected invalid Python syntax | No |

Both 3B diagnostics returned real responses with signed token and response-digest records. The compact protocol resolved the process-completion bottleneck for these two cases, but did not produce a correct fix. No historical patch was executed. The original twenty-case score stays unchanged.

Post-score AST analysis shows five of twenty defects have at least one changed span outside any function, and six more are representable by functions but missed by the shortlist. The other nine had complete available shortlist coverage. Fix module/class/declaration retrieval first; then rerank using dependency links and progressively expand only missing areas. Add a parser-constrained edit decoder and independent regression tests on a qualified runner. Use a fresh blind cohort after changing the algorithm.

Local validation: 28 focused Workflo tests, two Nexus evidence tests, two Node tests, both web builds, real local PostgreSQL/Chromium P24 preservation journey (record matches prior qualification), reproducible twenty-case offline scoring, and signature tamper rejection for all primary receipts. Existing CI has simulated-engine steps; do not conflate it with these separate local runs or with hardware qualification. No frontend redesign was made in P28.

Reproduce diagnostic scores using `python -m integration.p28.grade "$CASE_ROOT" integration/p28/evidence/indexed 2`. Reproduce coverage analysis with `python -m integration.p28.analyze "$CASE_ROOT" integration/p28/evidence/initial`.
