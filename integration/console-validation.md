# Mission console and evidence validation

The local branch `feat/mission-console-evidence` starts from Nexus `25bce812b64bc5c209c520144f807d7cba8df404df507f2fda192db1229a739d`. It uses Workflo `9782c2bd62de38c40d6e1b94506ea85b807cd2df` and Handrail `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa` with the integration patches.

## Decision and scope

For NX-501 through NX-506, the Nexus repository owns a React entry point at `/console/` served by the loopback API. This keeps authentication same-origin and limits synthetic SQLite history to the older prototype. Overview totals use all fetched mission pages and may change during pagination. Health indicators reflect the last probe. The detail view requires matching mission, workflow and history versions. Commands carry the reviewed version, a reason and an idempotency key. Plan acceptance can request only observation or shadow work. There is no business approval control.

## Local evidence

- `npm run build` and `npm test` passed, including two legacy prototype tests.
- `ruff check nexus integration` passed. The [Python regression command](README.md) with `integration/test_audit.py` added passed 79 tests. There was a collection warning for the imported Workflo TestCaseResult.
- `.venv/Scripts/python.exe integration/run_pg.py "../../../../integration/test_engines.py" -s` passed, including reader export, scoped issuance records, redaction and unchanged target. Migration replay and logical restore covered 15 forced-RLS tables.
- `npm run test:console` passed with CHROME_PATH pointing to the installed Chromium headless shell build 1260. The test used an ephemeral API, PostgreSQL, Workflo test workspace and Handrail pilot harness. It checked reader restrictions, dialog focus return, replan, stale acceptance from a concurrent request, cancellation, simulated list outage, sign-out, 390px width and the offline verifier. The API and browser suites emitted a Starlette test client deprecation warning.
- `npm run pilot` started interactively, accepted a disposable token, printed a local URL and shut down on Enter. Its database was discarded.

The browser exported synthetic mission `ddab7bab-1a4b-46ed-ac56-f5c29495a074`, version 8. Manifest SHA-256 was `0cbb1ee0b5052c8251124fc3b2ea5c50802119cbd1a4211975dd2d2406a2197f`. Downloaded file SHA-256 was `f58615f981f6706bd1c85a107fb56501d7c565ed775672b1a45205e2579a4e04`. The temporary signing identity was generated in the fixture. Reproduction generates fresh identifiers and keys.

## Release limits

The API recorded an observation. Its verdict remained unverified. The fixture substitutes the Workflo sandbox executor and uses synthetic source metadata. Coverage excludes autonomous patching, production isolation, native attestations, deployment verification, independent approval and the five-row stale-repair sequence. Production and customer writes remain blocked. No customer validation, independent sign-off or deployment was performed.
