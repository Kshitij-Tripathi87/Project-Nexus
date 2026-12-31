# NX-03 · Incident handoff measurement

**Open.** No teams recruited, consent recorded or historical incident reviewed in this run. Store completed scorecards outside Git in approved restricted storage. Never commit contact details, production identifiers, tickets, credentials or raw logs. Obtain read-only replay permission, approved redactions and a deletion date first.

**Pilot hypothesis.** For a SaaS incident engineer and an independent reviewer, a linked shadow assessment cuts active minutes to an accurate handoff by at least 30% compared with their normal manual reconstruction. A false claim of deployed fix, completed review or repaired data fails the trial regardless of time. This threshold is proposed, with no measured customer result yet.

1. Recruit three teams that experienced a defect affecting stored customer data. Ask who identified the affected release, who could verify the running version, who reviewed each proposed change and how the last unresolved record was handed off.
2. Select one consented closed incident. Freeze a pseudonymous evidence set and a reference answer checked by its incident owner. Include at least one missing or stale item. Start the clock at assignment. Stop when a reviewer can identify all outstanding decisions and their owners.
3. Record active reconstruction, review and waiting minutes separately. Replay the same scope in shadow with a second reviewer blind to the first result. Counterbalance order on later cases. Count unknown facts separately from mistakes. Record any tool unavailable to either participant.
4. Compare active minutes using (manual − shadow) / manual only when manual time is positive and both answers are correct. Report the sample size and exceptions. Collect a retention/deletion confirmation and a decision on continued pilot interest.

| Field | Manual | Shadow |
| --- | --- | --- |
| Consent reference, case alias and deletion date | Unknown | Unknown |
| Affected release, candidate, CI attempt, observed deployment | Unknown | Unknown |
| Expected records, current previews, stale items, readbacks | Unknown | Unknown |
| Decisions, remaining owner and unverified claims | Unknown | Unknown |
| Engineering / review / waiting minutes | Unknown | Unknown |
| Tools opened, handoffs and evidence gaps | Unknown | Unknown |
| Incorrect conclusions, adjudicator and decision | Unknown | Unknown |

## Calibration only

The disposable stale-C browser replay on 31 December 2026 recorded 11 events over 4.749428 seconds from plan proposal to stale result. Five individual approvals preceded two verified readbacks, C stale and D/E pending. The state was needs_review. That duration measures automated fixture execution only. It cannot be used to calculate time saved by a customer.

Local redacted fixture export SHA-256 was `607e9aa5e44cb8b3a3774929498c50693b6693d1e11499dc8c300f19ae3cc1db`. Repeated runs generate different IDs and times.
