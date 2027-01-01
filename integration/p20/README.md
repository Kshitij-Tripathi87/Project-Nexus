# P20 · Engineering rehearsal

This is a development-only path for the synthetic Active Pro incident. It has no route to merge code, deploy a package, approve a repair or mutate customer data. Gate B and production remain blocked.

## Reproduce

Start with a full Nexus checkout (the historical defect commit is required), Workflo at 313f5587269103542ed122c7c387d5ab87442c92 and the P19 Python, Chromium, Node and local PostgreSQL dependencies. Use a non-root Linux development account. Set WORKFLO_ROOT and PG_BIN to absolute paths. From the Nexus root run

```sh
export NEXUS_P20_HOME="$(mktemp -d)"
export P19_SCREEN_DIR="$(mktemp -d)"
export CHROME_PATH="$(command -v chromium)"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
npm ci
npm run build
bash integration/p19/qualify.sh
```

Use a private local filesystem with advisory locking, hard links and directory fsync. Retain the evidence directory separately from the disposable database. Do not publish the home directory. It contains both development private keys. The joined integration can opt into the same session with an already provisioned home. Never enable it against a customer system.

## What runs

1. The P19 scheduler test races twelve real PostgreSQL clients and restarts PostgreSQL. This is a separate admission test. It does not dispatch this proposal through a qualified worker.
2. The authenticated synthetic mission supplies a scope binding tenant, workspace, project, environment, binding, mission and plan. The local harness accepts only the pinned engine. The planner receives source and five behavioral examples. It finds one change among four alternatives without seeing candidate bytes or the QA suite. Nexus rejects anything outside the known source and package allowlist before execution.
3. After publication of proposal.json, the process can resume under the same scope. QA checks the proposal signature, obtains the pinned suite separately, rebuilds the package, verifies its digest and runs both versions. It tests the candidate via real loopback HTTP and signs the two reports, proposal digest, package, suite and timeline with a separate key. No Lambda invocation occurs.
4. The signed bundle.json is published once per scope. A repeated delivery reuses it. A new plan is required after expiration. The reader checks both signatures and pins on each projection. Invalid or stale evidence cannot grant authority. The signed files are local checkpoints, not an immutable external ledger. The API reader needs only public keys and proof files.
5. From a trusted copy of the public keys and proofs, supply the independently expected scope JSON on stdin to python -m integration.p20.check HOME. This checks historical integrity only. Online revocation, delivery, current plan validity and deployment identity require separate checks. The UI deliberately keeps production assurance unverified.

## Local results

See [run log](qualification.txt). The original failed only test_active_pro. The proposal passed eight tests and 11 HTTP cases. Chromium opened the mission as a reader, switched between patch and file, inspected alternatives and signed hashes, then checked desktop and mobile layout. The source layer rebuilt twice with identical bytes and 53 files, SHA-256 149d587403c687c82376754f76e189b64937bb0cb9389c124b3add19b54083b3.

The two processes share an OS administrator. Independent custody, guest execution, external deployment, live Handrail and hardware-backed replay recovery were not tested. No AWS calls are needed for this rehearsal.
