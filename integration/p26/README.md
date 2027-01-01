# P26 · Historical shadow repair

This optional authenticated console lab stacks on P25 and pins [Workflo #188](https://github.com/Kshitij-Tripathi87/workflo/pull/188) at e9d1e3f7d47e6da989122f64eaa9daa72850c1c8. Its two incidents use actual parent commits with no seeded changes. The Python locator and prompts were designed after inspecting the fixes. This is an in-sample engineering evaluation. There is no claim of blind generalization.

## Results

| Incident | Parent | Scope and outcome |
|---|---|---|
| [Packaging parser cause](https://github.com/pypa/packaging/commit/8cba45c9f372f2c285cd74c4e2b5b43c58979bd9) | 7930b73 | 14 modules, two locations in two files. First attempt matched both full reference files. |
| [Click group defaults](https://github.com/pallets/click/commit/f85a35daa401b1aa2e9303e092890884fd11a890) | 166b312 | 16 modules, three sites in two files. Initial inverted condition rejected. Second attempt matched the scoped group and command class-default contract. |

Click excludes the upstream argument and option changes. The original explicit command_class guard is retained. See judge.reference for the exact normalization. Matching is a static comparison against these whole-file targets. The verifier checks Python parsing without importing or running the code. The original Git blobs are unchanged. Neither upstream test suite ran. Runtime QA is unproven.

## Boundaries

The server starts two fixed missions using the development profile. A separate reviewer with fresh step-up can submit an empty JSON object to POST /nexus/v1/missions/{mid}/historical-repair. There is no override for models, repositories, prompts or execution. The existing mission endpoint supplies progress once per second during active work. Duplicate submissions reuse the same in-memory job. Only the dedicated lab registers the handler. This does not grant production permissions.

The locator reads parent library blobs and scores syntax and ticket matches without supplied line numbers. Workflo uses the local P25 Qwen model to decode one shared suffix under a limited Python grammar. A renderer applies the same choice to every corresponding site in memory. QA compares the entire patch set and signs feedback in a separate process under a separate key. Revisions exclude rejected choices. At most three attempts are allowed, with no automatic application. The reference is held out of model prompts. Administrative custody is shared on one host.

The log and receipts capture one actual run. Validate the trusted Git revision first. Keys inside each bundle establish consistency only. Review is static at the signed observation time. Private keys are ephemeral. Receipts remain on disk after shutdown. Jobs cannot resume after process loss. Start with a fresh directory to retry. End the local server to stop the lab. No customer repository support, external inference, live writes or production isolation is enabled.

## Reproduce

Use the [P25 environment](../p25/README.md) with the P26 Workflo pin. Set P26_ROOT to the absolute directory containing click and packaging Git clones, runtime/bin/python with llama-cpp-python 0.3.38, and model.gguf containing the pinned P25 weights. Full Git history is needed. Run non-root on Linux with libseccomp. Follow the P22 Python and PostgreSQL setup with PG_BIN, CHROME_PATH and WORKFLO_ROOT absolute.

```sh
set -eu
umask 077
export PYTHONPATH="$WORKFLO_ROOT/worker/src:$WORKFLO_ROOT/packages/workflo-schema/src:$PWD"
python -m integration.p26.verify "$P26_ROOT" integration/p26/receipts
python -m integration.p26.negative "$P26_ROOT" integration/p26/receipts
npm ci
npm run build
export NEXUS_P26_HOME="$(mktemp -d)"
bash integration/p19/qualify.sh
python -m integration.p26.verify "$P26_ROOT" "$NEXUS_P26_HOME"
```

For manual use, repeat the qualification with a fresh home and P26_INTERACTIVE=1. Use the temporary reviewer token file only on loopback. Open All missions, select a ticket, open Investigation and click Investigate with Qwen. The session closes after nine minutes. Omit P26_ROOT and NEXUS_P26_HOME to disable the lab.

The archived run passed 23 negative evaluations covering tampered signatures, expiry, scope, file substitution, snapshot drift, duplicate lines, execution flags and incomplete fixes. CI is separate from this local inference exercise.
