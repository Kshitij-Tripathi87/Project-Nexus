# Project Nexus

[P7 incident response](integration/P7-qualification.md) · In-app alerts, assignment, acknowledgment deadlines, evidence capture and human closure. Shadow only.

[P6 integration health and operator setup](integration/P6-qualification.md) · Managed GitHub App, signed webhook intake and independent refresh worker. Shadow only.

[P5 delivery evidence walkthrough and test procedure](integration/P5-qualification.md) · Shadow pilot only. This review branch includes [P2 governance](integration/P2-qualification.md), [P3 capabilities](integration/P3-qualification.md) and [P4 review](integration/P4-qualification.md).

[Managed organization setup and qualification](integration/identity-qualification.md) covers the optional managed console. Live provider qualification and production access remain blocked.

## Run BUG-101 with Workflo and Handrail

After [preparing the pinned integration engines](integration/README.md), run `npm run demo:engines` in an interactive Windows terminal. Choose a temporary reviewer token when prompted, open the printed loopback URL and sign in. Review and accept the plan within the five-minute reviewer window. Press Enter in the terminal to end this disposable session. Export evidence before stopping. The terminal prints the session verification key in hexadecimal.

Each BUG-101 plan binds a signed shadow task. Acceptance queues a Workflo admission-consistency inspection and a Handrail Edge preview for one staging fixture. A missing or inconsistent observation blocks regression. This initial inspection still uses the upstream test workspace with a substituted sandbox.

**Run regression** starts the Workflo development worker in a separate process. It runs the same two pytest cases against the fixed supplied baseline and candidate in temporary directories. Only the expected paid failure on the baseline and two passes on the candidate unlock the five previews. The local worker has no KVM qualification. It accepts no submitted code or repository path.

**Actions** uses a separate disposable Handrail pilot harness per mission. A private pipe carries typed commands to that harness. The five native proposals use Handrail's apply-capable mode only inside the temporary staging SQLite target. Each reviewer decision uses the harness reviewer session and exact preview digest. Edge applies one row at a time. Nexus requires receipt, effect digest, verified event chain and target readback. Stale C leaves A and B intact. Lost acknowledgement suppresses the C response after Edge execution and requires receipt reconciliation. The initial shadow proposal never receives an apply command. There is no partner or production endpoint, and the harness clock and identities are test-only.

Run `npm run test:engines` for browser coverage and signed downloads in `.engines/demo-evidence/`. This launcher uses disposable databases and test identities. Use the separate persistent local mode below to exercise restart recovery without engine services.

## Run BUG-101 locally

On the prepared Windows checkout run `npm run demo` and open [the authenticated console](http://127.0.0.1:8091/console/). Use the two-hour reviewer token printed in your terminal. Keep it private. The launcher needs Node dependencies, the Python environment in `.venv` and PostgreSQL binaries via `PG_BIN` or the existing local pg-bin.txt pointer. It creates a separate loopback database. No engine services or external credentials are needed.

1. Choose normal, stale or lost acknowledgement. Create the incident, inspect the plan and accept it within one hour.
2. Run regression. Inspect **Plan & QA** for the fixed Python functions and both paid and free outcomes. **Actions** shows the five versioned previews. Inspect and approve each separately.
3. Apply A through E in order. Stale C stops the run. A lost acknowledgement requires **Reconcile C** before D. Reopen an existing mission from history after a restart.
4. Export evidence and run `.venv\Scripts\python -m integration.demo verify path-to-export.json` against the current local public key. An optional second path selects a separately trusted public.bin. A signature authenticates the exported snapshot, including incomplete or failed runs.
5. Stop with Ctrl+C. Restart with `npm run demo`. While stopped, `npm run demo:reset` archives only the demo folder, including its secrets, under a unique ignored backup name. The next launch creates a fresh database and key. Keep all private folders local.

`npm run test:demo` runs Playwright on a separate cluster, restarts the API and database, and writes screenshots, JSON and the verification key to the printed directory's **evidence** subfolder. Set `CHROME_PATH` to an installed Chromium executable if needed. Share only reviewed evidence files.

The demo process serves authenticated GET and POST at `/nexus/v1/demo` (history and creation) and `/nexus/v1/demo/{mission}` (signed snapshot and decision). POST requires Idempotency-Key. Decisions bind version, action and the exact plan or preview digest. The signed timeline distinguishes fixture_checked, row_approved, row_rejected, row_stale, unknown_effect, readback_failed and readback_verified. Only the disposable fixture can reach demo_complete. This path runs fixed local functions and synthetic PostgreSQL mutations. It does not dispatch Workflo or Handrail, prove deployment or issue production authorization.

The existing GitHub specification pack is preserved in [the documentation index](docs/README_ORIGINAL_SPEC_PACK.md). Original repository specifications remain under `docs/`. Supplemental design documents from the implementation workspace are included alongside them.

The [PostgreSQL coordinator](nexus/control.py) serves authenticated mission APIs and processes signed events. An accepted shadow plan starts a real Workflo admission inspection, then requests a Handrail preview against a configured staging fixture. It cannot approve a repair or write a target. See the [P1 guide](nexus/README.md), [OpenAPI contract](nexus/openapi.json), [engine setup](integration/README.md) and [runner review](integration/runner-review.md).

Reproduce the whole workflow with disposable data in this prepared workspace using PowerShell.

```powershell
.venv/Scripts/python.exe integration/run_pg.py "../../../../integration/test_engines.py" -s
```

## Authenticated mission console

In this prepared Windows workspace, run `npm run pilot` from an interactive PowerShell terminal. For a fresh checkout, complete [engine and PostgreSQL setup](integration/README.md) and `npm ci` first. Wait for the prompt, choose a **disposable** token of at least 16 printable ASCII characters without spaces, open the printed loopback URL and sign in with that token. Never enter a real credential. Press Enter in the terminal to stop and discard the test databases. Save any exports first.

The console lands on **All missions** with the newest creations first. Search by defect, ID or stage. Use **Created** to reverse the date order, or filter by stage. The list fetches ten records at a time and refreshes every 20 seconds. Creation time stays fixed when a mission changes.

Select **New mission**, confirm the displayed project and environment and enter a defect summary. No ticket or source revision is required. Creating a mission records a Nexus plan without dispatching it. If a response is lost, the browser retries once with the same key. After a reload, sign in again in the same tab to recover a committed creation. The pending key is scoped to the user and workspace in session storage. The token and summary are never written to browser storage.

During plan review, **Link GitHub evidence** records human-reported identifiers and digests. A mismatch blocks deployment assurance. The GitHub links are for manual inspection. The console never fetches a repository or runs submitted code.

For the native staging exercise, choose **New mission** and **Staging shadow preview**, enter a title and inspect the proposed plan. Choose **Accept plan** with a reason within the five-minute reviewer window. The worker requests an inspection and a preview. Inspect both native IDs and digests in Engine observations. Open **Approval inbox** for the recorded preview. The launcher uses a fixed Handrail clock and a single reviewer, so expired or self-proposed records cannot receive feedback. Independent review requires a separate provisioned reviewer with a current preview and step-up. **Export evidence** downloads a signed JSON snapshot. The title labels a fixed workflow. This synthetic pilot uses the upstream test workspace with a substituted Workflo sandbox executor and a disposable Handrail target. No code patch, deployment, business approval or repair is performed.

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


## P28 offline research increment

See [P28 qualification](integration/p28/README.md) for the twenty-case historical cohort, signed receipts, reference scores, model pins and reproduction steps. Hybrid function retrieval and the indexed statement protocol are opt-in CLI experiments. They do not activate autonomous execution or replace the existing authenticated console. P28 has not qualified repair accuracy, independent behavioral QA or production isolation. Keep shadow mode and production NO-GO.


**P29 experimental repair intelligence:** [architecture, actual blind evaluation and limitations](integration/p29/README.md). 20 real inference cases, 5 static-valid candidates, 0 exact fixes; accuracy gate FAIL, Gate B still blocked. No production execution.

**P30 security and retrieval regression:** [qualification and development environment](integration/p30/README.md). Improved bounded context coverage on a known cohort and separated QA signing authorities; no blind repair or hardware qualification claimed. Shadow only.
