# P15 · Signed staging observations for shadow review

Base 5e360d5 on PR 18. Workflo 9782c2b and Handrail ca81267 remain pinned. No schema changes or engine releases. Production, live data, autonomous repair and Gate B remain blocked.

## What the reviewer can rely on

A separate Ed25519 public key verifies a statement covering the mission identity, tenant, workspace, binding, policy, plan revision, delivery digest, inspection digest and signed regression (including routing package, tests and deployment). The key must differ from the API, QA, runtime and build keys. The control plane checks the current statement when projecting an AWS rehearsal and before and after reading Handrail records. Missing, expired, drifted or invalid observations suspend record review. Historical agreement events remain available. A new observer generation after interruption changes the review binding so that an engineer must refresh each preview. The same healthy generation retains existing reviews across regular observations. The worker signs deployment observations only. Independent production QA and Workflo deployment status remain separate.

## Operator setup

Use a separate operator under read-only AWS inspection permissions plus InvokeFunction restricted to the exact synthetic version. Provision a distinct Ed25519 signing key on the observer host only. The staging utility expects 32 raw private bytes in a mode 0600 file. Pin the public hex file independently on the API host using NEXUS_STAGE_PIN. Set NEXUS_STAGE_FEED to a read-only directory of receipts published by this observer. Keep the key pin outside that directory. Use a trusted, ordered replication channel with atomic replacement, protected against rollback. The local publisher writes mode 0600 so a separate host must explicitly copy receipts under the API reader's ownership. Never distribute the private key with receipts.

Obtain the raw reviewed assessment from the authenticated mission assessment endpoint and check its scope and expected rollout ARN independently. Use a trusted checkout with boto3 installed. Supply a qualified ARN ending in the numeric version. Run one supervised process per assessment, restarting on a new delivery or plan.

    python -m integration.stage_watch assessment.json "$STAGING_VERSION_ARN" /protected/observer.key /observer/out

The observer performs a fresh AWS read, package comparison and nine synchronous synthetic invocations per cycle. It waits 45 seconds between cycles. Use --once for one sample. Each acquisition is bounded to 60 seconds. Stop the supervisor to end polling and charges. The three-minute receipt window and existing five-minute Workflo runtime window are separate. A new Workflo delivery requires a new assessment. Reload the console after changing inputs. The API enforces freshness even on an open page.

## Qualification boundaries

The disposable joined harness uses a fresh rehearsal signing key within the test process. It checks the AWS capture against the pinned package and QA, tests missing observation, completes browser feedback, then injects a signed drift status. No production trust store is modified. The injected condition tests response to drift, without changing AWS code. The observed AWS configuration and nine invocations were obtained via the connected account. The previously retrieved P14 ZIP was compared with the latest AWS CodeSha256 and deterministic build. The separately hosted watcher, independent account custody, durable anti-rollback storage, long-running supervision and external review are outstanding. The file feed relies on trusted storage. A replay of a still-valid signed file is a residual risk if that storage is compromised.

For an archived P15 snapshot, pass --observer-key /trusted/observer.pub to python -m integration.verify_joined DIRECTORY. Keep all trust pins independently authenticated. The P14 file prefix is retained for archive compatibility. Historical P14 exports remain verifiable without an observer assertion. To roll back, suspend review and preserve journals before restoring the P14 application and console together. P14 lacks this guard, so keep external review disabled during rollback.

## 31 December 2026 results

Targeted Python 66 passed, PostgreSQL suite 47 passed (overlapping coverage), synthetic app 8 passed, Node 2 passed, contract check and production build passed. Upgrade replay and logical restore passed for 42 tables. Fresh Workflo probe reproduced the active Pro failure with seven passing controls, then passed all eight checks. GitHub CI source matched the running Workflo bundle. The separate Workflo deployment provider remains unconfirmed. The synthetic AWS version passed nine live checks. Authenticated Chromium review recorded five agreements. The missing receipt prevented attachment. Injected signed drift made all five stale and refresh returned 409. Six Handrail previews, five unchanged rows, zero non-preview tasks. Historical verification reported matched_at_review and execution_allowed false. A credential-free observer attempt returned a signed unavailable status. Hosted CI does not qualify AWS or hardware isolation.
