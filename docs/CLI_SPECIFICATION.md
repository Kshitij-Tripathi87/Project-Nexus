# Nexus CLI Specification v1.0
**Scope:** proposed canonical `nexus` command-line experience; source not yet implemented.

## Principles
Use one binary, one Nexus API, role parity with the web, machine-stable JSON, visible tenant/environment scope and explicit human decisions. Retain existing `workflo` and Handrail tools as internal upstream tooling; `nexus` coordinates but never bypasses them. CLI prints truthful statuses and evidence-level labels; safe dry-run is not a run.

## Command tree
```text
nexus
  version
  auth login | logout | whoami
  org list | use | mapping show
  project list | show | connect
  env list | show
  doctor --profile demo|shadow|strict
  mission create | list | show | events | cancel
  investigate start | status | diff | traces
  verify code | receipt | deployment
  deployment bind | show | verify
  repair plan | preview | show | apply | reconcile | refresh
  approvals inbox | show | approve | reject | history
  evidence list | verify | export
  agents runs | traces | budgets
  policies show
  config show | set
```

## Sample bounded workflow
```bash
nexus auth login
nexus org use demo-org
nexus mission create --project synthetic-saas --ticket INC-2841 --environment synthetic-demo --source-sha FULL_SOURCE_SHA --json
nexus investigate start mis_2841 --json
nexus verify code mis_2841 --json
nexus deployment verify mis_2841 --json
nexus repair plan mis_2841 --file repair-set.json --json
nexus approvals inbox --mission mis_2841 --json
nexus approvals show act_001 --with-preview --with-deployment-evidence
# Separate authenticated reviewer session required:
nexus approvals approve act_001 --preview-digest sha256:... --reason "Scoped synthetic correction"
# Repeat per action under valid reviewer authority.
nexus repair apply mis_2841 --set rs_001 --confirm-reviewed-plan-digest sha256:...
nexus repair reconcile mis_2841 --set rs_001 --json
nexus evidence export mis_2841 --output evidence-manifest.json
nexus evidence verify --manifest evidence-manifest.json --offline
```
All IDs/digests above illustrative; no real target writes are authorized by this command example. A CLI `--yes` flag may suppress a local yes/no prompt in safe operations but never count as Handrail human approval or identity step-up.

## Global flags
`--org`, `--project`, `--env`, `--profile`, `--api-url`, `--output table|json|yaml`, `--json`, `--timeout`, `--request-id`, `--idempotency-key`, `--no-color`, `--quiet`, `--verbose`. Avoid storing raw API tokens in shell history or plaintext config. Auth via OIDC device/PKCE flow with secure OS credential store where available.

## Exit codes (proposal)
| Code | Meaning | Automation behavior |
|---|---|---|
| 0 | Requested read or operation completed in intended state | continue |
| 2 | Invalid arguments/schema | fix request |
| 3 | Unauthorized/forbidden | do not retry without identity changes |
| 4 | Resource not found | inspect ID |
| 5 | State/precondition conflict (stale/version) | refresh and re-review |
| 6 | Policy denied or action outside grant | stop |
| 7 | Verified QA/test failure | report, no promotion |
| 8 | Trust/evidence incomplete or invalid | do not promote |
| 9 | Network/temporary service unavailable | bounded retry on read/idempotent operations |
| 10 | Effect unknown; reconciliation needed | do not repeat business write |
| 11 | Human decision required | surface action and halt |
| 12 | Explicit cancellation | terminal cancellation |
| 13 | Shadow mode prevents write | no retry into live mode |
| 14 | Unqualified strict isolation | fail closed |
| 20 | Unexpected internal error | capture request ID |

Exit 0 from `repair apply` means command processing succeeded **and** authoritative outcome checked for synchronous completion; if accepted asynchronously, CLI must return a distinct `PENDING` status in JSON and avoid representing entire mission as RESOLVED. A script can poll authoritative mission and action state.

## JSON output
```json
{
  "api_version":"nexus.cli.v1",
  "command":"repair reconcile",
  "mission_id":"mis_2841",
  "status":"NEEDS_HUMAN",
  "state_version":17,
  "effects":{"applied":2,"stale":1,"not_applied":2},
  "trust":{"source":"SIMULATED","deployment":"SIMULATED","target_readback":"SIMULATED"},
  "request_id":"req_123",
  "retryable":false,
  "next_action":"refresh_previews_and_reapprove"
}
```
Stable keys, ISO 8601 timestamps and explicit units. Errors share API error code and request ID. Treat unknown fields as additive; version incompatible response requires explicit error.

## Confirmation safety
`approvals approve` always re-fetches preview, current policy and deployment evidence, displays exact proposed value and expected version, then requires an authenticated reviewer and bound digest. `repair apply` requires explicit engineer permission and verifies approvals again server-side. `repair undo` is not a hidden inverse of apply: separate request and authorized approval. Local CLI cannot mint human claims on behalf of other identities.

## Tests
- CLI-01 same user and tenant sees same mission/read status as web.
- CLI-02 `--json` produces machine parseable output and no logging noise on stdout.
- CLI-03 expired/mismatched preview exits 5 with zero write.
- CLI-04 wrong tenant, revoked token and self approval exit 3 or 6.
- CLI-05 missing signed attestation exits 8, not 0.
- CLI-06 shadow write exits 13, regardless of `--yes`.
- CLI-07 effect unknown exits 10 and invokes read-only reconciliation guidance.
- CLI-08 Ctrl+C requests bounded cancellation but never claims effects are undone.
- CLI-09 terminal width 80 and screen-reader/plain-text output remain readable.
- CLI-10 offline evidence verifier rejects changed digest, wrong signer and missing file.
