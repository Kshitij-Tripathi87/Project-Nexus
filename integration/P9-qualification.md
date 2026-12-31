# P9 · Incident engineer workspace

31 December 2026 · Base 2d02f358112b370f9d58f1e13c816f96fed813aa5208aee24c4e2b5481d86f48 · Production NO-GO

## Operator walkthrough

1. Sign in to the managed organization. All missions opens newest first. The four filters show counts on the current page. Search, change the stage, sort by creation and page through results. Stage and order travel with the URL, page cursors with actor-bound browser history. Free text stays out of persistent storage and shared links.
2. Open the defect. Overview separates incident resolution from proof of a fix and pending review. Expand Plan controls to inspect the plan, limits and manual attestations. An accepted plan is a separate decision from record feedback.
3. Investigation shows the admission check and the observed source when available. A missing receipt stays missing. Delivery compares the candidate and runtime. A matching artifact does not prove that a regression passed.
4. In Record review the engineer links an operator-configured set of existing typed Handrail proposals. The reviewer opens the set in Approval inbox and inspects one record at a time. Previous, Next or a named slot selects that exact record. Compare the tier change, policy version, expiry, actor, candidate and deployment. Agree and Disagree write Nexus feedback only.
5. Change C at the fixture provider after A and B. Attempt feedback. C becomes stale, A and B retain their feedback and D and E stay pending. Export the signed set. The engineer refreshes C alone. The reviewer checks its new snapshot and decides again. Review D and E. The count can reach five while the plan is pending, QA is unproven and writes remain zero.
6. Open Evidence for the selected slot. Compare its lineage with the signed set. Timeline presents mission events and record state separately. The mission v1 archive is not the record journal. Preserve the journal before rotating a plan.

## Deployment and failure handling

Apply migration 018 after 017. Keep the normal schema owner separate from the runtime role. Restore bindings, missions and plans before the record journal. On a policy-enabled managed site, review_sources is an ordered list of up to five objects with proposal (UUID) and customer (synthetic cus_ identifier). Default empty disables linking. Provision distinct existing shadow proposals and targets using a trusted operator, never a browser-supplied target list. Keep the mapping private. No database discovery, agent grant, target credentials or provider write is involved. One configured set per binding is a pilot limit. Do not rotate while reviews are outstanding. A proposal cannot be attached to another plan in that binding.

- GET /nexus/v1/record-inbox lists up to 100 recently updated current sets in scope. Open a specific mission through All missions for older sets.
- POST /nexus/v1/missions/{id}/records requires an Idempotency-Key UUID, current facts_digest and action. Attach has no slot. Refresh, agree and disagree require one existing slot. The managed session and CSRF rules apply. Engineer and reviewer duties are distinct. Re-read the exact proposal before feedback, then recheck session, mission and evidence under locks. No distributed lock spans a provider read. Feedback only describes the snapshot checked at that time.
- On conflict reload the same mission and compare evidence before retrying. Reuse the same key only for the exact same request. Provider unavailability is not agreement. A genuinely expired native proposal needs a valid provider-side preview. Where IDs must change, preserve history and provision a new plan or mission.
- GET /nexus/v1/missions/{id}/records/export returns nexus.shadow-records.v1. Use an independently trusted Ed25519 public key and an independently obtained expected assessment identity. Run the command below. It checks signature, context, hashes, per-slot history and head counts. Integrity does not imply freshness or execution authority.

```sh
python -m nexus.audit packet.json --public-key "$PINNED_HEX" --tenant "$TENANT" --mission "$MISSION" --version "$VERSION" --assessment-identity expected.json
```

## Reproduction and boundaries

Use the project's pinned environments, disposable PostgreSQL, PG_BIN and CHROME_PATH. The managed run uses loopback HTTPS, fixture SSO, simulated GitHub, delivery and Handrail reads. It has no Workflo inspection receipt on that mission. Separate native runs use the local development engines on disposable data. Never combine those runs into a single production claim.

```sh
npm test
npm run build
python -m nexus.contracts --check
python -m pytest -q integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py
python integration/run_pg.py --nexus
python integration/run_pg.py --identity-browser
python integration/run_pg.py --review-browser
python integration/run_pg.py --browser
python integration/run_pg.py --engine-browser
python integration/run_pg.py "$PWD/integration/test_engines.py"
```

Rollback by disabling new review intake and reverting the console and API together. Retain migration 018, the append-only journal, exports, public keys and the corrected recovery order. Verify restore in a disposable database before reopening intake. No downgrade should delete or reinterpret reviewer feedback.

## Local results

- Frontend build and contract check passed. Node 2 passed, selected Python 50 passed, PostgreSQL 43 passed. Upgrade, migration replay and logical restore of 42 tables passed.
- Each of the four Chromium commands and the separate engine observation suite above passed. Managed checks include Back, reload, fresh SSO from a copied C link, missing mission, inbox navigation, mobile width, session revocation and stale C recovery. Offline verification accepted both signed sets and rejected a changed proposed value.
- Initial failures exposed a restore dependency, inactive row hit area and a concurrent claim conflict in usage_ledger. Restore now follows plan insertion, rows activate the existing mission action and claim locks both the mission and outbox. The two-claim test now returns one winner. No high-load certification implied.
- These are local tests with synthetic data. No real enterprise SSO, live provider qualification, KVM, independent QA or production approval is represented.
