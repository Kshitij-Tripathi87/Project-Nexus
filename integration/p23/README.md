# P23 · Synthetic coding workspace

Nexus base 26dba15, Workflo cd2e6959f996a439822c5a1457ba2075f13baa2e. Follow the [P22 setup](../p22/README.md) using these checkouts on a non-root Linux development account with libseccomp, PostgreSQL, Chromium and the pinned dependencies. No external services are needed.

## Reproduce

From the Nexus root with WORKFLO_ROOT, PG_BIN and CHROME_PATH set to absolute paths, use a clean local checkout and a private temporary directory.

```sh
umask 077
unset NEXUS_P20_HOME NEXUS_P21_HOME P22_INTERACTIVE
export NEXUS_P23=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
npm ci
npm run build
export P19_SCREEN_DIR="$(mktemp -d)"
NEXUS_P22_HOME="$(mktemp -d)" bash integration/p19/qualify.sh
unset P19_SCREEN_DIR
NEXUS_P22_HOME="$(mktemp -d)" bash integration/p19/qualify.sh
```

The first run opens an authenticated Chromium session and captures the shipping incident. The second runs the destination-first revision while listening on an already-open event stream. The outputs are recorded in [browser qualification](browser.txt) and [stream qualification](stream.txt). The scripts create a disposable PostgreSQL cluster and use real local Git snapshots, SQLite, the filtered Python planner and two signing keys.

## Operate manually

After the build, run the following command with the same environment.

```sh
P22_INTERACTIVE=1 NEXUS_P23=1 NEXUS_P22_HOME="$(mktemp -d)" bash integration/p19/qualify.sh
```

Use the printed loopback URL and private reviewer token file. Do not share the token, private keys or lab directory. Open the shipping mission and select Investigation. Search for postage cost, inspect the caller and the fee rule, then choose Revise and one instruction. Compare Patch 2 against Patch 1 and the original, inspect Evidence, and endorse or reject the new receipt. The server automatically closes after the review window. To roll back, unset NEXUS_P23 and use a separate P22 home. Keep the evidence directories isolated.

## Decision boundaries

- Source search uses the scoped Git index with symbol vocabulary expansion and direct caller edges. It covers Python under synthetic/dispatch. It is not an embedding service. Search terms are sent to the authenticated console API as query parameters. Do not enter secrets.
- Planner, locator, author and critic are deterministic roles. Only structured requests to document trial fees or check destination first can start a second job. Free text never becomes an instruction to a model, interpreter or shell. The critic checks structure outside the return expression. Separate QA interprets the constrained expression across twelve cases. No generated code executes.
- One SQLite transaction records the review and enqueues the revision. Its key includes the parent receipt, mission scope, instruction and reviewer. The original deadline is retained. Replayed identical feedback is idempotent. The new receipt requires a fresh review. Endorsement cannot merge, deploy, modify a target or initiate another revision.
- The local model adapter accepts an optional operator-provisioned policy scoped to a particular job. It sends only file and caller counts to a trusted local Ollama or llama.cpp endpoint and can suggest a review focus. No policy is installed by the demo. Both transports were unavailable here. No successful model completion is claimed.
- GET agent-stream uses the mission's authenticated bearer context, rechecks access and streams durable activity with a numeric after cursor. Short connections reconnect from the last event. Activity is diagnostic, not the signed QA record. The existing managed and production surfaces do not install these lab routes.
- Remaining boundaries include qualified KVM execution, separately administered QA, actual local model responses, and cross-host recovery. No external inference, deployment or business action is enabled. The 59-file runner source overlay rebuilt twice with SHA-256 26dab0a77a38f46950f4395d7b29b9a9d752a823ba56d0abff53f599cae797af.
