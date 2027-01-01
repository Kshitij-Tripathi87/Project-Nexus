# P22 · Shipping fee shadow lab

Base Nexus cb5db3c. Use Workflo 133d5fcf65006451f6ddf27be1c834f38d2f19ef and the [P21 Linux prerequisites](../p21/README.md). Install the worker and Nexus dependencies in the same environment. Set WORKFLO_ROOT, PG_BIN and CHROME_PATH to absolute paths. Run as a non-root user from the Nexus root with a full local Git checkout. The source snapshot comes from HEAD, never staged or untracked edits.

## Run the automated journey

```sh
umask 077
unset NEXUS_P20_HOME NEXUS_P21_HOME P22_INTERACTIVE
export NEXUS_P22_HOME="$(mktemp -d)"
export P19_SCREEN_DIR="$(mktemp -d)"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
npm ci
npm run build
python -m pytest -q integration/p22/test_judge.py
bash integration/p19/qualify.sh
```

For a manual decision after building the console, use a fresh private home and run

```sh
P22_INTERACTIVE=1 NEXUS_P22_HOME="$(mktemp -d)" bash integration/p19/qualify.sh
```

Open the printed loopback URL. Use the temporary reviewer token from the private file named by the launcher. Keep that credential local. Choose the Plus shipping mission, inspect checkout.py and the proposed fees.py rule, then open Evidence to review all twelve cases. Endorse, request revision or reject with a note. The test server closes after nine minutes or shortly after feedback. Its PostgreSQL cluster is disposable. Retain the operator-owned home privately for signed local output and SQLite feedback. Do not publish the private keys, database or access token.

## What changes

- The synthetic harness submits an immutable scoped assignment, reopens the store, then starts the polling thread. The P21 queue limits leases and fences completion. Only completed work with a matching receipt can expose a report. A local supervisor must restart this thread after host loss. This is a single-host implementation.
- Workflo reads a bounded Git subtree, indexes Python definitions and direct imports, maps a caller, scores changes against four examples and proposes one change under the P21 filter. The deterministic agents are restricted to this rule grammar. The policy gateway defaults to denial. The demo opts only its own scope into local TF-IDF ranking. No general model endpoint, external inference or arbitrary repository execution is enabled.
- A separate QA subprocess checks the signed proposal, original file pins and structure. It interprets a restricted expression over four plans and three destinations. Eight cases are held out from planning. The verifier has a separate signing key. Both keys share a local administrator. This is static verification only. The candidate has no expected digest hard-coded into QA. A generated package is never executed on this host.
- POST /nexus/v1/missions/{mid}/repair-feedback requires synthetic detached mode, a separate reviewer and current step-up. The note and action are bound to the current bundle SHA-256. Exact retries return the decision. Conflicting feedback returns 409. Decisions are local records outside the signed QA envelope. Requesting revision records a handoff, without scheduling another patch or granting approval.
- Disable by unsetting NEXUS_P22_HOME. The standard control plane does not mount this endpoint. Existing P19–P21 demonstration modes remain available. Never use customer data in this lab.

## Qualification

See [local run](qualification.txt). The 57-file Workflo source overlay rebuilt identically twice with SHA-256 7348b863441072b6c5aa5d1ca63a0c18fa7c1dc7351c679ab217a7155842a039. This does not establish KVM isolation. External deployment, customer identity, Handrail execution, independent administrative custody and live model inference remain outside this test.
