# P24 · Plus member benefits

Stack on P23 with [Workflo #186](https://github.com/Kshitij-Tripathi87/workflo/pull/186) at 148d4d81f40e8711de43f36abb4c251cef90897d. This opt-in development profile uses only synthetic Git files. No external inference, target writes, candidate execution or deployment. Remove NEXUS_P24 and use a fresh lab directory to return to the prior profile.

## Reproduce

Follow the [P22 prerequisites](../p22/README.md) with the above Workflo revision. Use a non-root Linux account, libseccomp, a full checkout, installed Python dependencies and absolute WORKFLO_ROOT, PG_BIN and CHROME_PATH. From the Nexus root run

```sh
umask 077
unset NEXUS_P20_HOME NEXUS_P21_HOME NEXUS_P23 P22_INTERACTIVE
export NEXUS_P24=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
npm ci
npm run build
export P19_SCREEN_DIR="$(mktemp -d)"
NEXUS_P22_HOME="$(mktemp -d)" bash integration/p19/qualify.sh
```

Compare the output to [qualification.txt](qualification.txt). For manual inspection unset P19_SCREEN_DIR and rerun with P22_INTERACTIVE=1 and a new private home. Keep temporary credentials local.

## What to inspect

Search for “postage and reimbursement”. The learned encoder ranks file and symbol names by cosine similarity per clause. The six single-term probes are in vocabulary. This measures wiring and in-domain ranking only. Both expected files must be retrieved. The model cannot expand its authority.

Inspect the two diffs. Workflo's small supervised decoder predicts syntax tokens and references to input values. The approved new tier comes from the fixed grant. The first proposal extends both rules to domestic Plus members. Request “Please evaluate location before the subscription tier in both rules.” The grammar and model must agree on ordering. Only one order revision is permitted. Feedback binds to the current receipt and cannot deploy.

Compare both receipts. A separate process using a distinct QA key interprets a restricted syntax tree against an independently specified contract. Both proposals must pass all 40 checks, with only two domestic Plus outcomes changed. Partial patches, invalid hashes, unrelated statements and wrong outcomes must fail. The browser journey automates the reviewer. Inspection and endorsement confer no production authority.

The model is task-specific. The QA process shares the host administrator. Independent custody, a general coding LLM, unrelated repository evaluation and hardware-isolated execution remain outstanding.
