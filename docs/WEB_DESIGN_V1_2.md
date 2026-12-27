# Project Nexus — Web Application Design v1.2
**Status:** implementation specification for approved standalone prototype; backend integration pending.
**Reference:** user-supplied “Deployment History Calendar” screenshot: restrained SaaS console, tight data density, bright canvas, fine borders, clear tables, narrow sidebar and subtle charts. Do not reproduce its brand or specific copyrighted art.

## North star
An engineer can see the entire code-fix-plus-data-repair chain in one mission; an authorized reviewer can make a safe decision without guessing what will be changed, who proposed it or whether the right code is live. The UI is not a generic chatbot and does not hide safety state in decorative graphics.

## Navigation and personas
- **Overview:** actionable operating pulse, last missions, approval backlog, blocked reasons, recovery needs.
- **Missions:** searchable incidents with severity, environment, last verification, owner, state and impact.
- **Mission detail (primary):** timeline, root-cause hypothesis, code diff/test, deployment proof, repair-set table, readback and evidence.
- **Approvals (reviewer home):** queue, action inspection, exact preview, source and deployment verification, one-step explicit decision dialog.
- **Agent Runs:** run graph, model/tool traces, granted vs attempted capabilities, budgets, QA result dimensions.
- **Deployments:** releases, environment state and proof quality, not merely a calendar of CI runs.
- **Evidence:** evidence tree, manifest, signatures, missing/invalid items and export.
- **Activity:** immutable filtered event history.
- **Settings:** organization mapping, members/roles, environments, policy view, agent settings, integration health and retention.

Engineer is default persona for mission view; reviewer defaults to inbox; auditor to evidence. Server RBAC governs everything, independently of role switcher in mock UI.

## Main layout
```text
+------------------+-------------------------------------------------------------+
| NEXUS            | Workspace / Missions / INC-2841       Search   Profile     |
| Overview         +-------------------------------------------------------------+
| Missions         | Incident title       [NEEDS HUMAN]  [Export evidence]      |
| Approvals  [5]   | Ticket  Env  Repository  Source  Deployment binding         |
| Agent Runs       +------------------------+------------------------------------+
| Deployments      | Code assurance         | Deployment & safety binding        |
| Evidence         | Workflo / QA / Trust   | image / rollout / health / source  |
| Activity         +------------------------+------------------------------------+
| Settings         | Repair set (five independent rows)                            |
|                  | A  Approved Applied     B  Approved Applied                   |
|                  | C  Approved Stale       D/E Approved Not Applied              |
|                  +-------------------------------------------------------------+
|                  | Timeline / readback / next safe action                        |
+------------------+-------------------------------------------------------------+
```
Use high-information cards with space for scanability: clear headings, compact metadata, fixed label width and legible badge contrast.

## Reviewer inbox screen
Structure: header with outstanding count and secondary explanation; filters `Pending`, `Approved`, `Rejected`, `Expired`, `Stale`; searchable queue on the left and an action inspector on the right. Inspector cannot assume success; it is read-only until a deliberate decision. On narrow screens, inspector becomes full-screen detail with back navigation and persistent safety summary.

### Minimum inspector content
1. **Identity:** action ID, record key, service, environment, tenant, proposer, policy, origin ticket, Handrail proposal ID.
2. **Actual change:** before/current/after in aligned split view; exact fields; schema version; row concurrency version; preview timestamp and expiry.
3. **Software fix:** source SHA, Workflo run ID, QA dimensions and independently verified receipt digest.
4. **Deployment:** image digest, environment, deployment ID, observed health, deployment signer and verification status; show mismatches prominently.
5. **Approval:** who can review, independent role check, current policy result, step-up requirement, approval expiry and previous decisions.
6. **Risk:** row limit, stale risk, potential downstream effect and what cannot be automatically rolled back.
7. **Decision controls:** Approve, Reject, and Review History. A note field is required on rejection; explicit approval dialog recaps exact binding. Neither action immediately implies execution.

## Primary design interactions
```mermaid
flowchart TD
 Open[Reviewer opens action] --> Check{Preview current and deployment verified?}
 Check -->|No| Disabled[Disable decision / show reason + refresh path]
 Check -->|Yes| Inspect[Inspect before/after, source, tests, health, history]
 Inspect --> Decide{Review decision}
 Decide -->|Approve| Confirm[Confirm bound digest, version, record and expiry]
 Decide -->|Reject| Reject[Require reason]
 Confirm --> Accepted[Handrail authoritative APPROVED state]
 Reject --> Blocked[Handrail authoritative REJECTED state]
 Accepted --> Engineer[Engineer initiates apply later]
```

## Five-record journey
Initial five rows `PENDING_REVIEW`; reviewer approves all five independently, without DB changes. Engineer initiates sequential application. A and B applied with readback; C stale due to v14→v15. State changes to `NEEDS_HUMAN`; D and E never applied. The record card shows **Approved / Stale** for C, **Approved / Not Applied** for D/E. No optimistic “Completed” heading. Refresh affected previews invalidates old approvals; manual re-review/re-apply can eventually resolve. All five original histories remain inspectable.

## Component specification
| Component | Variants | Semantics |
|---|---|---|
| `AppShell` | wide / compact | stable global nav, skip link, landmarks |
| `Breadcrumb` | desktop / condensed | current context and back navigation |
| `StatusBadge` | neutral, active, verified, caution, critical | always text + icon; not color alone |
| `MissionHeader` | in-progress, needs-human, resolved | ticket, environment, assurance |
| `EvidenceChain` | verified, partial, unavailable | source → tests → artifact → deployment → actions |
| `ApprovalQueue` | filtered, search, pagination | keyboard-selectable records |
| `ActionInspector` | current, stale, expired | read-only proofs and controls |
| `DiffPreview` | change / no-op / conflict | accessible before and after |
| `DeployProof` | verified, attested, mismatched | digest with copy affordance |
| `ConfirmationDialog` | approve / reject / undo | focus trap, irreversible consequence |
| `RepairSetTable` | pending, applying, partial, resolved | distinct approval vs apply state |
| `Timeline` | chronological | explicit issuer, timestamp, event and hash |
| `AgentTrace` | graph + tool list | grants, evidence, model usage |
| `EvidenceTree` | valid, incomplete, invalid | verification is primary |
| `InlineAlert` | info/warning/error | exact safe next action |
| `Toast` | ephemeral | never sole indicator of durable effect |

## Empty, loading and failure states
Each route has skeleton (no fake numeric values), a meaningful empty state, expired-session state, 403 access-denied state, API timeout state, stale projection indicator, verified-with-warning state and screen-reader announcements. If Handrail is offline, disable approvals/apply and show independent safety contact/action route. If Workflo is offline, preserve existing authoritative data-repair states. If a record is stale, never leave its prior approval apparently applicable.

## Motion and graphic direction
Subtle 120–220ms ease-out hover, small opacity/position transitions, optional progressive evidence-chain reveal and animated counts only for real state changes. No continuous spinning status or artificial 3D. Allow `prefers-reduced-motion`; avoid layout shifts and scrolling hijacks. Graphics represent *actual structures* (verification stages, step graph, event heatmaps) rather than random decorative patterns.

## Responsive & accessibility
Desktop ≥1280: 240px nav, flexible content, optional two-panel inspector. Tablet 768–1279: collapsible rail, queue inspector split if space. Mobile 360–767: bottom or compact nav, inspector separate screen, horizontal tables become stacked semantic records. Keyboard: skip to main, focus rings, ESC dialogs, focus restore, no hover-only details. WCAG 2.2 AA goal with contrast checks and screen-reader labels.

## Web performance and QA
Define budgets: first meaningful UI under 2.5 seconds on representative hardware/network, interaction under 150ms for local operations, no critical layout shift, route-level bundle splits, no huge charting dependency. Test synthetic browser flows with Playwright Chromium including reject, approve, stale, refresh, keyboard, screen reader spot-check and 390px mobile.

## Integration guardrails
The deployed standalone prototype's simulated approvals and “evidence” are **not authoritative** and must stay labelled until backend integration. On real API: remove hardcoded reviewer, route all actions through session-bound auth, use server-provided per-action digests, display pending async effects, revalidate before submit, and use authoritative readback and timestamped projections.
