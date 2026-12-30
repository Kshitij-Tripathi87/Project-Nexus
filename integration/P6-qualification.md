# P6 · Managed integration health

30 December 2026 · Review increment on P5 8848897 · Shadow only · Production NO-GO

## Scope and ownership

Project Nexus owns the GitHub App client, webhook ingress, polling process, PostgreSQL journal, health projection and console. Workflo and Handrail have no new permissions. No customer write, rollout command, external inference or autonomous execution is exposed. The only outbound provider POST requests a repository-scoped installation token. All repository, workflow and deployment data is read with GET.

GitHub Deployments supplies the latest deployment and its latest status for one named environment. The other evidence source is the P5 signed build/runtime JSON pair. Refresh reads GitHub and re-evaluates the age and linkage of the stored evidence. It cannot mint a fresh runtime observation or discover a new artifact digest. A change of provider revision, deployment ID, workflow attempt or health must be investigated. A failed lookup stays unconfirmed. GitHub success by itself is insufficient.

## Operator setup

1. Apply the existing migrations through 015 as migration owner. Use a restricted nexus_runtime database identity. Preserve the binding and existing delivery history. Configure the managed site with its P5 github repository, numeric repository_id, workflow_id and independent public key pins. Omit token_env. Add this sibling to the site, initially without installation_id.

```json
{"github_app":{"app_id":201,"slug":"nexus-observer","environment":"staging","interval":300}}
```

2. Substitute actual identifiers. Use a dedicated GitHub App per pilot binding with read permissions on Actions, contents, deployments and pull requests plus GitHub metadata. Configure a high-entropy random webhook secret of at least 32 bytes. Store its exact text in the API environment under the site engine_prefix followed by _HOOK_SECRET. Supply the RSA private key as PEM under the same prefix followed by _APP_PEM for the API and integration worker. Keep both out of JSON, source control, screenshots and logs. Rotate by stopping the services, replacing the credential and restarting. No keys are provided by the project.
3. In Integration health review App setup. The GitHub link opens the installation page. Select only the pinned repository. Independently verify the installation ID and add it as a positive integer in github_app. Restart with the updated configuration. Installation is operator-pinned. There is no trust-on-first-callback. P5 checks from a different configuration require fresh proofs.
4. Configure the App webhook with JSON at the public HTTPS origin plus /hooks/github/{binding UUID}. Subscribe to workflow_run, deployment, deployment_status, pull_request and push as required. Forward the raw request unchanged, limit ingress, rate-limit by route, and protect the reverse proxy. The managed 64 KiB limit also applies to webhooks. Oversize requests receive 413. Polling remains necessary. The shared secret authenticates raw bytes. Headers are routing hints. Delivery UUID and raw-body hash deduplicate accepted events. The journal stores event type and fingerprint without payloads. Signed ping is a connectivity probe only.
5. Run the API and mission worker as before. Run a separate supervised process with NEXUS_MANAGED_CONFIG, NEXUS_DSN and App key access. It does not require customer database credentials, engine tokens or the Nexus signing key.

```sh
python -m nexus.runtime integrations-once
python -m nexus.runtime integrations
```

6. Open GitHub & CI as an engineer. Check the commit, optional PR and workflow run. Follow P5 signing instructions with the full updated context including source_pin. Runtime deployment identity must be github: followed by the numeric GitHub deployment ID, for example github:42. A 300-second-old runtime observation must be renewed before it expires. Never relabel prior evidence.
7. Inspect Integration health, select a historical row, follow Open incident graph and export the signed snapshot. The graph represents the current mission. The refresh field identifies the exact delivery observation. Compare the underlying provider SHA and evidence before recording shadow feedback. Governance audit includes hook, request and check events.

## Refresh and recovery contract

GET /nexus/v1/integration-health returns the last 30 checks, last webhook and active pins for the current scope. POST /nexus/v1/integration-refresh accepts authenticated engineer requests with ordinary managed CSRF headers and an empty JSON object. A 202 receipt does not prove completion. The console polls status every ten seconds. A prior green result in history is historical.

The worker scans configured sites sequentially every five seconds. One least-recently checked current delivery per binding is selected per eligible tick. The default interval is 300 seconds, configurable from 60 to 3600. Signals coalesce. The minimum spacing is 20 seconds, with a 15-second provider budget. A transaction-level advisory lock serializes claims. Provider calls hold no DB connection. Before saving, the worker checks configuration, active mapping, mission version, latest delivery and claim ownership again. An abandoned claim can be superseded after the spacing interval. Late results cannot replace the newer claim. After two polling intervals the graph treats an old refresh as expired. Backlogs can delay individual checks. Size the pilot accordingly.

Stopping the integration process and removing github_app disables automatic refresh. Remove the webhook and revoke the App installation independently. Preserve the journal and retain migration 015 for audit. No destructive rollback is needed.

## Verification and limits

Use the P5 local commands with the current console build. The managed Chromium test runs against a disposable OIDC issuer, PostgreSQL, real RSA App JWT signing, a simulated GitHub installation/token and deployment API, signed webhook bytes and disposable Ed25519 evidence. It compares an aligned deployment with a changed revision, inspects the resulting graph, verifies mobile layout and requires automatic clearing on session revocation. The API suite exercises wrong installation, suspended App, excess permissions, changed payload, duplicate replay, isolation, worker failure and audit. The public GitHub check is a separate P5 compatibility path and does not qualify App access.

No real App installation, externally reachable webhook, customer runner, cloud deployment or production keys were supplied. No second cloud vendor adapter, automatic runtime signing, independent security review, sustained-load test, retention automation or production qualification is claimed. Require real provider tests, independent trust and key custody review, ingress hardening, operational monitoring, isolation qualification and recovery drills before release.
