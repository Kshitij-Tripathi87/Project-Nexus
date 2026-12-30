# Managed identity qualification · NX-ID-06

**PARTIAL · Local test provider only · 2026-12-30**

Project-Nexus owns this change on `feat/managed-identity`. Base `03ef6046906eecec7d34f57df3268dd97f87450bf0c92fd380b3f3e04e5895ee` passed main CI in run 52594196013. Workflo `9782c2bd62de38c40d6e1b94506ea85b807cd2df` and Handrail `6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa` remain pinned with the existing integration patches. No upstream change.

## Operating boundary

Drain prior API and worker processes before enrollment. Apply sorted migrations through 010 as migration owner. The 20-table baseline grows to 33 tables. Use the restricted nexus_runtime role and a private NEXUS_DSN. The application relies on transaction-local RLS and trusted server configuration. Runtime database credentials are privileged and must stay outside browsers and agents.

Use either the original NEXUS_CONFIG for unenrolled tenants or NEXUS_MANAGED_CONFIG pointing to a protected JSON file matching the Managed branch of [the schema](../nexus/deployment.schema.json). Run `python -m nexus.runtime api` behind an HTTPS proxy, then `python -m nexus.runtime worker` separately. Restrict the proxy to the configured origin, redact callback query strings and cookies, and rate-limit login and directory requests. Restart after configuration changes. Publish only approved connection aliases and names in the sign-in chooser.

1. Configure the HTTPS origin without a trailing slash and one realm per approved organization. Supply the tenant UUID, slug, public name, issuer, fixed authorization, token and JWKS endpoints, client ID, dedicated client secret environment variable name, expected MFA ACR and exact bootstrap owner subject. Register `/identity/callback/{slug}` on that origin. The API uses NEXUS_SIGNING_HEX. Keep OIDC and signing secrets out of worker processes.
2. Start with no sites for organization setup. The owner creates a workspace, project and environment. An operator must verify the exact mapping and register the existing engine binding before enabling a site. Use the resource UUIDs, binding, worker and signing IDs, names and a unique engine_prefix per site. Append _WORKFLO_ORIGIN, _HANDRAIL_ORIGIN, _WORKFLO_TOKEN and _HANDRAIL_TOKEN to that prefix for service settings. No static grants. Omit shadow policy for observation only. Managed mode excludes legacy internal event ingress.
3. Invite by verified issuer subject for 24 hours. No email delivery. Directory provisioning requires a separate random bearer per realm with its lowercase SHA-256 digest in scim_hash. The restricted [API](../nexus/openapi.json) accepts Users and Groups create, individual read, replacement, bounded PATCH and soft deletion. Use an Idempotency-Key on every mutation. User externalId must equal the broker subject. New directory users start without mission scope. Assign membership explicitly. Group membership can constrain a role. Collection discovery, arbitrary SCIM filters and vendor-specific schemas remain unqualified.
4. Code exchange uses S256, single-use browser-bound state, nonce and fresh RS256 keys. The earlier of token expiry and one hour ends a session. Privileged access requires matching ACR, MFA AMR and authentication within five minutes. Mutations require exact Origin and a session CSRF header. Mission reads also require that header. SAML terminates at a future managed broker. Nexus consumes OIDC only.

Owners and organization administrators can read across enabled sites. Only owners rename the organization or delegate privileged roles. Platform administrators manage resource metadata. Other mission access is limited to the assigned environment. Engineers submit incidents. Independent reviewers accept plans and record shadow feedback. Auditors can inspect administrative history with fresh authentication. Agent operators and readers have read-only mission permissions. No agent execution authority is granted.

Revocation blocks subsequent requests and worker authorization checkpoints. Already transmitted reads cannot be recalled. UI polling occurs every ten seconds and on focus. Reselecting scope or signing out invalidates the prior session and pending work tied to it. Administrative changes are recorded in tenant-scoped audit history. Roll back by stopping managed services, retaining the database and audit rows, and restoring a reviewed snapshot in isolation. Keep enrolled tenants offline pending review. Never restore static grants for an enrolled tenant.

## Local evidence

Windows, disposable PostgreSQL, Edge/Playwright, synthetic organizations and local signed ID tokens. Token and key endpoints use an in-process HTTP transport. The browser follows real loopback HTTPS redirects with an ephemeral test certificate. No live vendor, partner data or external inference.

| Command | Result |
| --- | --- |
| `python -m pytest -q integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py` | PASS 49 |
| `python integration/run_pg.py --nexus` | PASS 20 including four identity cases, upgrade, migration replay and logical restore of 33 tables |
| `python integration/run_pg.py --identity-browser` | PASS 1 covering login, cookie flags, setup, invitation, intake, history, membership revocation and logout |
| `python integration/run_pg.py --browser` | PASS 1 covering existing roles, shadow observation, download, mobile, 11-row pagination, retries, lost response, reload and scope loss |
| `python integration/run_pg.py <absolute path to integration/test_engines.py> -s` | PASS 1 pinned engine regression |
| `npm test` and `npm run build` | PASS 2 tests and both bundles |
| `python -m nexus.contracts --check` | PASS |

Set PG_BIN and CHROME_PATH for local runs. Build the console first. The identity tests alternate two tenants on a one-connection pool with identical subjects and labels. They reject foreign mission details, events, workflow, exports, search results and cursors, forged headers, wrong issuer or audience, invalid signatures, malformed and expired tokens, state replay, wrong nonce, stale MFA, cross-origin mutations, self-review and privilege escalation. They exercise key rotation, service separation, directory retries, group removal, disabled users, retained audit and denial before a queued observation contacts either engine.

SHA-256 of local evidence, with fixture-specific browser output retained locally.

| Artifact | Digest |
| --- | --- |
| 010_identity.sql | 8f1787433ef5948f44c46078a3e900097f8084a6028f61c113386e3a414736f0 |
| openapi.json | 9c12d948481475c36ba458f6695e338af62fb944971be3f56ea8d245d792513d |
| managed-team.png | b91cfc89b448996945adc5887c00202eb4709e0878aab78b0f0d37677c404a40 |
| managed-history.png | 13db140ae928ca2648b67db9c91c4796bb337219be609c640b31da196183991e |
| Legacy browser export | b9b4144acb43f552ab33141778b9ef2b2754af4d5705320171453502247f4c64 |

**BLOCKED** Live OIDC, SAML federation, MFA and SCIM interoperability require a configured sandbox provider. Measure revocation under concurrency and provider outages, verify claim mapping and credential rotation, establish retention and cleanup for sessions and directory replay records, and obtain independent security review. Native engine regression and managed identity fixtures ran separately. Managed signed shadow dispatch against native engines remains unqualified. Check CI and review against the PR head before merge. No deployment, production approval, Gate B, G7 or customer write authority.
