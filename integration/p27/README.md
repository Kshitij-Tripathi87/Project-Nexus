# P27 · General Python investigation and blind evaluation

Development only. Workflo 64121bb9117ea8e1928105bbbef574fcdf4e6500 and Nexus extend the opt-in authenticated historical console. Production NO-GO. Nothing in this profile applies a patch or starts target code.

## What the model actually achieved

| Cohort | Repositories | Correct top file | Window intersects fix | Exact source repairs |
|---|---|---:|---:|---:|
| A | Requests, Flask, Werkzeug | 1/3 | 0/3 | 0/3 |
| B | Jinja, Build, tox | 1/3 | 0/3 | 0/3 |
| Named symbol diagnostic | Older Flask case | 1/1 | 0/1 | 0/1 |

Five of the six primary candidates failed validation. Flask in A parsed but changed the wrong file. No successful repair is claimed. A model cannot correct a line outside the supplied windows. The narrow file and context budgets, vocabulary mismatch and docstrings all matter. On the separate named case both functions ranked first and second, but the top window contained documentation. Three subsequent **known**, unscored retries in known/ show a syntax rejection, a proposal affecting text in docstrings and a final rejection. The eventual locator prefers statements, supports two named symbols in a single file, and rejects non-statement and AST-equivalent edits. The final changes have no fresh blind accuracy estimate.

Scoring compares complete changed library files to the historical revision. It does not establish behavioral equivalence. Neither package tests nor proposals were executed. Reference changes outside the library prefix are excluded.

## Evaluation protocol

Use full public Git clones. A and B use the most recent eligible non-merge commit by Git log order before June 1, 2026 for each prefix. Selection uses the subject and numstat, requiring a fix keyword and one to four insertions and deletions in each of one or two Python files. See prepare.py for exact exclusions. The separate pre-2024 symbol eligibility check found a qualifying case only for Flask among the original three repositories. This case was selected after the two cohorts and is reported separately.

The model saw the upstream commit subject and ranked parent-source windows only. No changed paths, target line numbers or reference diffs were fed to the repairer. Metadata selection used change sizes, so this is a title-based historical benchmark, not issue-only evaluation. Predictions were committed locally before opening each batch of withheld references. The grader ran separately. The same development host held both Git revisions. This is procedural blinding without independent custody or training-set exclusion. Signatures bind receipts to ephemeral keys. Use the trusted Git revision as the external anchor.

| Directory | Workflo freeze | Nexus freeze | Predictions before grading |
|---|---|---|---|
| evidence | 14bd3199 | 1416c0a2 | 2a58b913 |
| second | 8388ea13 | 19a48be4 | 08f8f30f |
| symbol | 1f1d31b8 | 51ca4cc3 | 9b3073b4 |

Each folder contains the case inputs, file hashes, signed predictions, held-out commit IDs and grades. To reproduce inference use the corresponding frozen pair. Production code continued to change after each batch. Replaying known cases cannot improve the blind score.

## Run

Follow the P26 Linux setup with a non-root account, private directory, PostgreSQL, Chromium, trusted Python environment, Node dependencies and libseccomp. Set WORKFLO_ROOT, PG_BIN, CHROME_PATH and P27_ROOT to absolute paths. Use the isolated runtime from P25 with llama-cpp-python 0.3.38. Put it at P27_ROOT/runtime. Supply [Qwen2.5-Coder-1.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/tree/f86cb2c1fa58255f8052cc32aeede1b7482d4361) as P27_ROOT/model.gguf. Required SHA-256 cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046. No external model requests. The alternate 0.5B pin requires its own matching weights.

Clone psf/requests, pallets/flask, pallets/werkzeug, pallets/jinja, pypa/build and tox-dev/tox into directories matching repository names under P27_ROOT using git clone --no-checkout. The authenticated profile allows only the three archived A inputs. Run from Nexus.

```sh
set -eu
umask 077
export PYTHONPATH="$WORKFLO_ROOT/worker/src:$WORKFLO_ROOT/packages/workflo-schema/src:$PWD"
for batch in evidence second symbol; do
  python -m integration.p27.grade "$P27_ROOT" integration/p27/$batch | cmp - integration/p27/$batch/grades.jsonl
done
npm ci
npm run build
export NEXUS_P26_HOME="$(mktemp -d)"
bash integration/p19/qualify.sh
```

For manual use choose a fresh NEXUS_P26_HOME and set P26_INTERACTIVE=1 before running qualify.sh. Use the temporary reviewer token on loopback. Open a mission, choose Investigation and Start investigation. The UI polls the mission, shows ranked symbols and lets you follow dependency edges. A possible call is a heuristic. Cancellation stops publication and interrupts local inference at the next heartbeat. A completed job can have a rejected patch.

To repeat a frozen CLI run copy the relevant cases.json into a private model root with Git clones and use python -m integration.p27.worker "$P27_ROOT" "$OUTPUT" with a fresh private output directory. Set umask 077. Keep the reference manifest outside the worker input. The CLI trusts operator-supplied public manifests. Do not accept untrusted checkouts or manifests.

## Recovery boundaries

Single-host SQLite backs IDs, immutable requests, progress, generation fences and signed results. Duplicate submits reuse the key. A worker polls for pending and expired jobs. Three generations maximum. An old worker cannot publish after reclaim or cancellation. The isolated crash test exits a real process and reopens the database after lease expiry. Console recovery needs the same mission scope and database. The disposable PostgreSQL demo itself creates fresh IDs on restart. No multi-host failover or hosted recovery claim. The model process restricts sockets but is not a microVM. Gate B, independent custody, runtime QA and customer execution remain blocked. Unset P27_ROOT and remove the optional local runtime to disable P27.
