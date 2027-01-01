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

Twenty historical fixes from Requests, Flask, Werkzeug, Jinja, Build, tox and HTTPX. The sampler uses commit subject, date, numstat and modified-file status only. It excludes the P27/P28 reference commits. One or two modified Python library files per case, up to 35 changed lines per file; references outside the library prefix are excluded. Ten cases use 3B and ten use 7B. The parent source and commit subject are visible to the model; target diffs and changed paths are not. This is procedural blinding on one development host, not independent custody, training-set exclusion, or a representative enterprise defect distribution.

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
python -m integration.p29.run "$CASE_ROOT" "$MODEL_3B" "$OUTPUT" 3B
python -m integration.p29.run "$CASE_ROOT" "$MODEL_7B" "$OUTPUT" 7B
# Keep the reference manifest outside inference input. Seal predictions first.
# Audit/grade the committed evidence independently:
python -m integration.p29.independent "$CASE_ROOT" integration/p29/evidence/primary "$NEW_QA_DIRECTORY"
python -m integration.p29.grade "$CASE_ROOT" integration/p29/evidence/primary integration/p29/evidence/qa
```

The benchmark is intentionally opt-in; no model downloads or historical script execution occur in CI. The same-host QA key authenticates audit records but does not establish independent administrative custody.

## Behavioral QA and release

The separate microVM admission contract requires an independently signed static audit, external Gate B release signature, distinct proposal/QA host and signing identities, two separately identified v5 microVM receipts, exact base/candidate snapshots and suite/report digest binding, a specific pinned baseline assertion failure and a passing unchanged case set. Missing or skipped cases, report mismatch, stale gates and non-independent identity reject. The positive hardware admission remains unqualified; no replacement of the production trust boundary with Docker or local execution.

A real pinned support-tier before/after QA rehearsal is retained under synthetic-qa: 8 tests, one expected baseline defect, all 8 green after the known historical correction. These are not tests of newly proposed historical patches. The P24 authenticated Chromium/PostgreSQL preservation path was also rerun. Keep Gate B NO-GO, external inference disabled and Handrail shadow-only. Disable P29 by not invoking its CLI. No database migration or UI redesign is needed.
