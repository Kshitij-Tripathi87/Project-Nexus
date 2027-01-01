# P25 · Local coding LLM qualification

Nexus P24 plus [Workflo #187](https://github.com/Kshitij-Tripathi87/workflo/pull/187) at d1b51f2edf63c8f456b6415cb5ad7e1e3175b301. This opt-in integration CLI is separate from the authenticated P24 web lab. Existing missions do not dispatch to this model. There is no execute mode.

## Results on pinned Git blobs

| External repository | Selected lines | Generated method | Whole files restored | Boundary checks | Denials |
|---|---|---|---|---|---|
| [Click](https://github.com/pallets/click/tree/fb0a8e1a6283e5267478120a6cc0a01909fff3b0) | _compat.py 13, _termui_impl.py 477 | startswith | 2/2 | 12/12 | 9/9 |
| [Packaging](https://github.com/pypa/packaging/tree/2903858e691f5e135cd4b95c2f7667b942da90ae) | _ranges.py 754, specifiers.py 511 | endswith | 2/2 | 12/12 | 9/9 |

The harness deliberately changes one string call per file in memory. The model gets a masked line, filename and instruction on each call. It generates an identifier without a multiple-choice list. Workflo constructs one two-file proposal per repository. No repository checkout is edited. These are seeded regressions at known locations on two projects outside the P24 fixtures. Neither pretraining exclusion nor autonomous fault localization was established. The model sees no reference hashes, tests or original identifier. The paired edits are independent completions, not cross-file reasoning.

The QA subprocess imports no model code. It rereads the pinned blobs, checks both complete candidate hashes against the originals, parses Python syntax and compares the selected string methods with a slicing oracle on six cases per call. It does not import or run the target packages. This cannot replace their test suites. Seven invalid inputs and two signature mutations are rejected per bundle. The author and verifier use distinct ephemeral Ed25519 keys under one OS account. Bundled public keys establish consistency only. Use the trusted Git revision to anchor archived receipts. Administrative independence, runtime attestation, Gate B and production remain open.

## Reproduce

Use non-root Linux with libseccomp, Git, Python 3.12, Nexus dependencies and a trusted isolated model environment. Set WORKFLO_ROOT to the absolute path of the pinned checkout. Run from Nexus. Acquire the model from [Qwen](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF/tree/ebb2015119c907b064c512bf053e945850b5875f) under its license. Set GGUF to the absolute path of qwen2.5-coder-0.5b-instruct-q4_k_m.gguf. Keep this file immutable during inference.

```sh
set -eu
umask 077
root=$(mktemp -d)
export PYTHONPATH="$WORKFLO_ROOT/worker/src:$WORKFLO_ROOT/packages/workflo-schema/src:$PWD"
git clone --no-checkout https://github.com/pallets/click.git "$root/click"
git clone --no-checkout https://github.com/pypa/packaging.git "$root/packaging"
python -m integration.p25.verify "$root" integration/p25/receipts
echo "1d9614638d18024d0fbb36575a15f1302a3adf044df10345688ec4f6e1c4ff32  $GGUF" | sha256sum -c -
python -m venv "$root/model"
"$root/model/bin/python" -m pip install --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu llama-cpp-python==0.3.38
python -m integration.p25.run --root "$root" --weights "$GGUF" --runtime "$root/model/bin/python" --out "$root/results" --shadow
python -m integration.p25.verify "$root" "$root/results"
```

New missions have fresh IDs, keys, deadlines and signatures. Compare the candidate and prompt digests, not whole receipt bytes. Incomplete output is not a successful run. Stop the CLI and use a new output directory for recovery. Rollback by disabling the optional CLI and removing its local runtime. No schema change or hosted service is involved.

The Workflo runner layer rebuilt twice with SHA-256 a1e1cd782980f50546a5244e15df54ca97bebfa98c286a90be5216df9a8fb714. It excludes weights and native inference dependencies. GitHub checks are separate from the local model qualification.
