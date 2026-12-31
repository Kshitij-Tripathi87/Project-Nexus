# P16 · Private synthetic staging observer

Base f5bce2e on PR 19. Workflo 9782c2b and Handrail ca81267. No customer authority, production deployment, autonomous execution or inference. Gate B remains closed.

## Deployment and verification

In ap-south-1 the nexus-p16-observer role runs Lambda version 1 with permission to inspect and invoke the qualified P14 synthetic version, read and conditionally update its own DynamoDB table and sign with the dedicated KMS key alias/nexus-p16-observer. The key policy denies direct Sign outside the observer role. The account administrator still controls policies and function deployment. Independent organizational custody requires a separate administrator and independent review. No public URL was configured.

CloudFormation failed with an invalid provisioning token and rolled back. Direct AWS API provisioning succeeded. The template in infra/p16 is a reference for an empty account with the same target name. It does not own these live resources. Do not redeploy over them. The deployment ZIP contained observer.py as index.py. AWS published CodeSha256 NZvaUYQ0WyDehKjgUk1FFJ1wmbGryQ+025ty8EZaDRY=. Temporary upload storage was removed.

EventBridge invokes the qualified observer every two minutes. Each successful cycle performs a configuration check, nine invocations, one KMS signature and a DynamoDB conditional update. The table holds the latest signed observation and sequence. The scheduled heartbeat tests the service. To renew a particular mission, run its subscriber separately. A heartbeat cannot authorize a mission. State and invocations incur ongoing AWS charges. Stop polling by disabling the dedicated EventBridge rule and subscriber. Preserve the ledger and public verification material. Remove the target before deleting the rule. Retire the isolated function and role after checking consumers. Keep key deletion and ledger removal subject to evidence retention approval.

## Rehearsal

Use the P14 prerequisites and a fresh AWS evidence directory. In a private, empty NEXUS_KMS_REHEARSAL directory provision trust.json independently. Its fields are key (full KMS key ARN), der (hex encoded DER public key), target (qualified synthetic ARN), and package (expected lowercase ZIP SHA-256). Verify the values against a separately controlled channel. Keep the pin immutable to the relay. Use one mailbox per mission.

    python -m integration.kms_feed "$NEXUS_KMS_REHEARSAL"
    # In the test shell with the same mailbox and P14 prerequisites
    python integration/run_pg.py --joined
    python -m integration.verify_joined .engines --observer-key /trusted/trust.json

The harness writes a scope digest after candidate review. The subscriber needs boto3 and permission to invoke only the observer version. It sends only this digest to AWS, validates the receipt and publishes atomically every minute. The test used the authenticated AWS connector to relay two real mission invocations and publish the second receipt. The standalone long-running subscriber was not deployed or qualified. Preserve original exports before reruns, as joined retains P14 names.

Outside rehearsal set NEXUS_STAGE_PIN, NEXUS_STAGE_FEED and NEXUS_STAGE_LEDGER in the API process. Initialize a private persistent ledger once using nexus.stage_sequence.initialize(path). Missing databases fail closed. Mount ledger storage separately from the writable feed. KMS receipts expire in 180 seconds. Read the existing P15 limits for Workflo refresh. The database tracks the highest accepted sequence per scope. Exact repeats are idempotent. Lower or conflicting entries are rejected. Checks survive process restart. Protect the database against rollback and do not share a writable SQLite file across replicas. Multi-host consensus and stale backup recovery remain open. A KMS signature proves a fresh observation for the supplied digest. The observer does not independently re-run Workflo QA or authenticate the submitter as a human.

## Evidence

The API accepted signed observation 4 for five review slots. Removing the local pin made all five stale and refresh returned 409. No AWS key was disabled. Replay verification across four fresh processes accepted 3, 4 and the identical 4, then rejected 3. The command python -m integration.replay_check DIRECTORY expects challenge, trust.json, receipt1 and receipt2. This is historical verification at each signed time. The operator must authenticate trust.json independently.

67 targeted Python tests and 48 PostgreSQL suite checks passed with overlapping coverage. Node tests 2 passed. Production console build and contract check passed. Workflo reproduced the active Pro failure then passed all eight controls. Six native Handrail previews, five unchanged rows and zero non-preview tasks. Restore replay passed for 42 tables. The AWS observation and runtime checks were live. The underlying P14 report was reused within its validity window. The unmodified published observer source has four Ruff findings including a broad failure handler returning unavailable. Production remains NO-GO.
