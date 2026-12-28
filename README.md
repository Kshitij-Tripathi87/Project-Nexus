# Project Nexus

The existing GitHub specification pack is preserved in [the documentation index](docs/README_ORIGINAL_SPEC_PACK.md). Original repository specifications remain under `docs/`. Supplemental design documents from the implementation workspace are included alongside them.

The [PostgreSQL coordinator](nexus/control.py) serves authenticated mission APIs and processes signed events. An accepted shadow plan starts a real Workflo admission inspection, then requests a Handrail preview against a configured staging fixture. It cannot approve a repair or write a target. See the [P1 guide](nexus/README.md), [OpenAPI contract](nexus/openapi.json), [engine setup](integration/README.md) and [runner review](integration/runner-review.md).

Reproduce the whole workflow with disposable data in this prepared workspace using PowerShell.

```powershell
.venv/Scripts/python.exe integration/run_pg.py "../../../../integration/test_engines.py" -s
```

## Authenticated mission console

In this prepared Windows workspace, run `npm run pilot` from an interactive PowerShell terminal. For a fresh checkout, complete [engine and PostgreSQL setup](integration/README.md) and `npm ci` first. Wait for the prompt, choose a **disposable** token of at least 16 printable ASCII characters without spaces, open the printed loopback URL and sign in with that token. Never enter a real credential. Press Enter in the terminal to stop and discard the test databases. Save any exports first.

Choose **New mission** and **Staging shadow preview**, enter a title and inspect the proposed plan. Choose **Accept plan** with a reason within the five-minute reviewer window. The worker requests an inspection and a preview. Inspect both native IDs and digests in Engine observations. **Export evidence** downloads a signed JSON snapshot. The title labels a fixed workflow. This synthetic pilot uses the upstream test workspace with a substituted Workflo sandbox executor and a disposable Handrail target. No code patch, deployment, business approval or repair is performed.

For a persistent installation, build with `npm run build`, configure the [API and worker](nexus/README.md) and visit `http://127.0.0.1:8090/console/`. The console keeps its bearer token in memory. Reloading signs out. The server serves the console only if the bundle exists at startup. A dedicated browser entry point keeps the SQLite prototype separate.

### Verify a download

Obtain the current Ed25519 public key and expected tenant from the operator (printed by the local pilot). Record the mission UUID and version from the console independently. Substitute these values in the command.

```powershell
.venv/Scripts/python.exe -m nexus.audit .\download.json --public-key PUBLIC_HEX --tenant TENANT_UUID --mission MISSION_UUID --version 8
```

Exit 0 confirms integrity at the specified version. Exit 8 indicates invalid, expired or unreadable evidence. Snapshots expire after 24 hours. The manifest covers event order, actor IDs, detail digests, plan digest, engine observations, evidence references, attention and missing proofs. Free-text titles, reasons and raw event payloads are omitted. Keep exports private. They contain identifiers. The verifier checks the Nexus signature and scope, and does not retrieve native artifacts or certify the engineering outcome.

Run `npm run test:console` with a matching Playwright Chromium installation or `CHROME_PATH` set to a local Chromium executable. It exercises the same disposable system and saves screenshots and an export in ignored `.engines/`.

## Separate UI prototype

Run with Node.js 26 and npm. From the project folder run `npm ci`, `npm run build` and `npm start`. Open http://127.0.0.1:4173. Rebuild after changing the UI. The server binds only to IPv4 loopback.

## Try the workflow

1. Open Missions and choose New mission. Give the local tier correction a title.
2. Accept the plan and run checks. Inspect the proposed change from Free to Pro.
3. Approve the repair or cancel the mission. A preview expires after 15 minutes.
4. Review the event history and export evidence. Reload to see the persisted result.

The server generates illustrative history on first use and stores local changes in workspace.sqlite. Set NEXUS_DB to a different file path for a separate workspace. The activity grid uses UTC weeks and four six-hour intervals per day. Click a day to see matching missions. Table times use the browser timezone.

## Boundaries

This is a standalone React and SQLite exercise for evaluating the interaction design. It does not decide frontend ownership for the engine repositories. Engine telemetry, agents, repository names, environment labels and seeded outcomes are simulated. Mission titles label a fixed scenario. Approval updates only a per-mission SQLite record. The same process reads it back. There is no independent verifier, user authentication, signed evidence, model execution, code runner, deployment or external integration. Use sample data only.

## Checks

Run `npm test` for transition tests. After building, run `npx playwright install chromium` or point CHROME_PATH at an installed Chromium executable, then run `npm run smoke`. The browser check uses an in-memory database on port 4273 and writes smoke.png.

