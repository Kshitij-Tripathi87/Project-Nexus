# P29 · Hierarchical repair intelligence and independent QA

P29 addresses P28's function-only coverage gap and unreliable exact-text editing. This is a public-source, offline shadow experiment; the authenticated mission console, durable scheduler and Handrail control plane remain unchanged. No customer data, network inference, repository execution, autonomous repair, deployment or target writing is enabled.

## Architecture and ownership

| Responsibility | Owner | Module |
|---|---|---|
| Module/class/function/statement spans, scope and graph ranking | Workflo | symbol_repair.py |
| Real model selection and scoped replacement decoding | Workflo | repair_model.py |
| Model/version/content pin and resource limits | Workflo | repair_model.py, local_coder.py |
| Metadata-only cohort selection and local evaluation lifecycle | Nexus | select_cases.py, run.py |
| Independent signature, source, patch and compile audit | Nexus | independent.py |
| Admission of independently produced KVM QA receipts | Nexus | qa_gate.py |
| Historical reference comparison after sealing | Nexus | grade.py |
| Paired same-cohort retrieval comparison | Nexus | retrieval_ab.py |

```mermaid
flowchart TD
    A["Parent source + ticket"] --> B["AST spans + ranking"]
    B --> C["Model selects anchor"]
    C --> D["Related context expansion"]
    D --> E["Constrained replacement"]
    E --> F{"Scope + compile"}
    F -->|Reject| G["Signed failure"]
    F -->|Proposal| H["Signed patch"]
    H --> I["Separate static audit"]
    I --> J["Historical score"]
    I --> K["KVM QA admission"]
    K --> L["Blocked until qualified host"]
```

The graph is heuristic import/possible-call information, not exact call resolution. Hybrid retrieval combines identifier/path/scope lexical rarity and corpus co-occurrence, not learned vector embeddings. The output is an exact line-span edit bounded to selected anchors; compile is only structural validation. The model cannot invoke tools. Selected anchors, source hashes, patch hashes, model pin and response digests are retained. Local keys provide integrity relative to the committed evidence, not separate administrative custody.

## Evaluation protocol

Twenty historical fixes from Requests, Flask, Werkzeug, Jinja, Build, tox and HTTPX. The sampler uses commit subject, date, numstat and modified-file status only. It excludes the P27/P28 reference commits. One or two modified Python library files per case, up to 35 changed lines per file; references outside the library prefix are excluded. The original allocation was ten 3B and ten 7B. Actual: 18 used 3B (including eight resource-driven fallbacks), two used 7B; six full and fourteen compact profiles. See the pre-reference profile-cutover record. The parent source and commit subject are visible to the model; target diffs and changed paths are not. This is procedural blinding on one development host, not independent custody, training-set exclusion, or a representative enterprise defect distribution.

The original 3B dependency bootstrap failure receipts are retained. They returned no model responses. The interpreter dependency-path correction did not alter prompts or retrieval; the same cohort was retried before reference scoring. The 7B group has a separately budgeted CPU/wall envelope. Do not confuse blocked attempts, completed model responses, valid proposals, full-line coverage and exact source matches. Historical executable QA is blocked; known synthetic regression is a separate real preservation test.

## Reproduce

Use full public Git clones under CASE_ROOT (requests, flask, werkzeug, jinja, build, tox, httpx), an operator-trusted non-root Linux environment, compatible runtime and libseccomp. No historical source checkout or installation. The benchmark reads Git blobs. Use a private CASE_ROOT/runtime/bin/python venv with llama-cpp-python 0.3.38. The Nexus Python interpreter must contain the trusted Workflo dependencies and point to the pinned Workflo checkout. Store model weights on disk, not RAM-backed /tmp.

| Pin | SHA-256 |
|---|---|
| [Qwen2.5-Coder 3B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/tree/f74adce6aa16316c625447af059dbebe4983757c) | 724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7 |
| [Qwen2.5-Coder 7B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/tree/13fb94bfda8c8cf22497dc57b78f391a9acb426a) | 509287f78cb4d4cf6b3843734733b914b2c158e43e22a7f4bf5e963800894d3c |

```sh
set -eu
umask 077
export PYTHONPATH="$WORKFLO_ROOT/worker/src:$WORKFLO_ROOT/packages/workflo-schema/src:$PWD"
cp integration/p29/evidence/primary/cases.json "$CASE_ROOT/"
# Original full protocol (requires sufficient RAM/CPU; this differs from recorded mixed run):
python -m integration.p29.run "$CASE_ROOT" "$MODEL_3B" "$OUTPUT" 3B
python -m integration.p29.run "$CASE_ROOT" "$MODEL_7B" "$OUTPUT" 7B
# The actual run used the documented cutoff/fallback sequence in profile-cutover.md.
# To reproduce its compact fallback group, after preserving completed receipts:
# python -m integration.p29.run "$CASE_ROOT" "$MODEL_3B" "$OUTPUT" 3B compact 7B
# Keep the reference manifest outside inference input. Seal predictions first.
# Audit/grade the committed evidence independently:
python -m integration.p29.independent "$CASE_ROOT" integration/p29/evidence/primary "$NEW_QA_DIRECTORY"
python -m integration.p29.grade "$CASE_ROOT" integration/p29/evidence/primary integration/p29/evidence/qa
```

The benchmark is intentionally opt-in; no model downloads or historical script execution occur in CI. The same-host QA key authenticates audit records but does not establish independent administrative custody.

## Behavioral QA and release

The separate microVM admission contract requires an independently signed static audit, external Gate B release signature, distinct proposal/QA host and signing identities, two separately identified v5 microVM receipts, exact base/candidate snapshots and suite/report digest binding, a specific pinned baseline assertion failure and a passing unchanged case set. Missing or skipped cases, report mismatch, stale gates and non-independent identity reject. The positive hardware admission remains unqualified; no replacement of the production trust boundary with Docker or local execution.

A real pinned support-tier before/after QA rehearsal is retained under synthetic-qa: 8 tests, one expected baseline defect, all 8 green after the known historical correction. These are not tests of newly proposed historical patches. The P24 authenticated Chromium/PostgreSQL preservation path was also rerun. Keep Gate B NO-GO, external inference disabled and Handrail shadow-only. Disable P29 by not invoking its CLI. No database migration or UI redesign is needed.

## Measured results — P29 accuracy gate FAIL

All twenty preregistered cases returned genuine local model results, 40 calls total, no mocks. The sealed predictions and separately signed static audits were published in Nexus commit `723de9ab3a2004f4bcb4c37042aa254a29f80c0bf2c63159da94de4755357075` before opening the withheld reference manifest. Worker tree pin: `50f0559c63a591959b4bb138779a72f40cacc4d1`.

| Metric | Actual |
|---|---:|
| Completed cases | 20/20 |
| Actual 3B / 7B | 18 / 2 |
| Correct top file | 11/20 |
| Correct file in ranked pool | 17/20 |
| Correct file selected for edit | 9/20 |
| Full reference line coverage (pool / selection) | 0/20 / 0/20 |
| Valid proposed patches / static QA pass | 5/20 |
| Rejected before static candidate QA | 15/20 |
| Exact historical fixes | 0/20 |
| Historical executable independent QA | 0/20; blocked, not run |

Actual 3B: 4 static passes in 18 cases, 0 exact. Actual 7B: 1 static pass in 2 cases, 0 exact. Unequal profiles and sample sizes prohibit model-size superiority claims. Five valid candidates are not proven fixes; the other 15 were rejected for no structural change (5), invalid edit count (4) or invalid Python syntax/indentation (6).

Paired retrieval on the exact same cohort:

| Metric | P28 | P29 |
|---|---:|---:|
| Correct top file | 10/20 | 11/20 |
| Correct file anywhere in pool | 17/20 | 17/20 |
| Full changed-line coverage | 7/20 | 0/20 |
| Mean spans | 16 | 31.65 |
| Mean source-line budget (sum, includes overlap) | 528.65 | 52.65 |

This is a material coverage regression despite a modest ranking improvement and about 90% fewer source lines. It is not a repair-accuracy improvement. Do not replace the P28 retrieval default. Before the next blind evaluation, build adaptive window expansion across enclosing definitions and neighboring statements, coverage-driven context budgets and parser-aware indentation-preserving edits; validate on development cases, then freeze a fresh cohort. Never tune on the test cohort and present it as blind. Separately qualify Gate B on hardware, then measure true baseline-failing/candidate-passing repairs with unchanged test suites.

Verification: 33 focused Workflo tests, 5 Nexus evidence/QA tests, Ruff clean, real eight-case synthetic red/green test and preserved authenticated Chromium/PostgreSQL path. No real historical executable QA, no independent host custody, no production or customer execution. Workflo and Nexus changes remain draft review branches.
