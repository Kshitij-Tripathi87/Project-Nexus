# PROJECT NEXUS — WEB APPLICATION DESIGN & EXPERIENCE SPECIFICATION

**Document ID:** NX-DESIGN-001  
**Version:** 1.2  
**Date:** 27 December 2026  
**Status:** Founder design decisions frozen; complete application redesign specification  
**Reference inspiration:** [Deployment History Calendar — Dribbble](https://dribbble.com/shots/27892532-Deployment-History-Calendar)  
**Companion:** `PROJECT_NEXUS_PRD.md`, `PROJECT_NEXUS_TECH_STACK_AUTOMATION_PREAMBLE.md`, `PROJECT_NEXUS_CODING_AGENT_CONTEXT.md`

---

## 0. Design mission

Design one calm, high-trust engineering workspace for Project Nexus. It must make the full code-to-data-change journey understandable without making users learn two separate products. It must expose enough operational detail for engineers and reviewers while keeping irreversible or risky actions explicit, contextual and human-controlled.

The product should feel like a carefully designed engineering control plane, not a generic chatbot, a noisy observability dashboard or a thin wrapper around two admin consoles.

### 0.1 Core user promise

**One ticket. One mission. Code and data changes reviewed, verified and recorded together.**

The UI must make the following questions obvious at all times:

1. What is the requested change and why?
2. Which plan revision has been accepted?
3. What did Workflo actually execute, on which source commit and runtime?
4. Did independent QA verify the tests, or is the result merely runner-reported?
5. Which exact artifact is deployed to which environment?
6. What target data will Handrail change, and what is the before/after state?
7. Who approved each action and exactly what did they approve?
8. What has been applied, what remains, and what is unknown?
9. What evidence proves the target state?
10. What can safely be undone, and what would block compensation?

The UI cannot create evidence or turn unknown outcomes into positive statuses. It presents authoritative evidence supplied by engines and their verifiers.

## 1. Reference analysis and adaptation

The referenced Dribbble shot, “Deployment History Calendar”, is a visual reference for a light operations history experience: a 12-week calendar/heatmap, delivery metrics, a searchable and filterable history table grouped by day, and an export path. The shot's design language suggests compact cards, restrained color, clean spacing and data-forward hierarchy. Nexus should borrow the information architecture pattern, not copy assets, exact layout or branding.

### 1.1 What to retain

- A year/quarter-like calendar region that gives a fast sense of operational activity over time.
- Density/heatmap cues to identify active days and clusters.
- A concise metrics row below/above the history visual.
- A filterable, searchable history list grouped by day.
- Service/environment/author/status filtering, translated into repository/project/environment/mission owner/outcome for Nexus.
- Export of selected mission evidence/history.
- Clear date navigation and selected-day focus.

### 1.2 What must change for Nexus

A deployment calendar is insufficient because Nexus is not just tracking deployments. Every mission may have Workflo code execution and QA, an artifact deployment receipt, Handrail previews/approvals, per-row target operations, readback and Workflo postcheck. The calendar therefore represents **mission activity and verified outcomes**, not a simple green dot for a successful deploy.

Each daily cell may contain multiple mission indicators. Selection opens an activity drawer listing mission event clusters. A mission detail page reveals the full chronology and evidence lineage. Workflo and Handrail remain separate lanes/sections within one mission so users can see ownership without feeling they are in two products.

## 2. Founder-approved design decisions

The founder's first selection set established the overall platform direction. A second set of ten answers on 27 December 2026 freezes the detailed screen composition and interaction model. These selections are controlling for this redesign.

### 2.1 Foundational decisions

| Decision | Selected value | Design consequence |
|---|---|---|
| Primary persona | Platform engineering, DevOps and SRE | Prioritise runner/Edge health, environment integrity, mission state, leases, reconciliation and evidence. |
| Theme | Dual light/dark | Shared semantic tokens; Light, Dark and System modes. |
| Information density | Balanced | Compact operational information with readable grouping and whitespace. |
| Home page | Overview with needs-attention panel | Overview is a platform command centre; attention is prominent beside current work. |
| Calendar | Mission volume and outcome | Heatmap intensity represents mission count; selected day reveals outcome breakdown. |
| AI visibility | Full audit transparency | Show tasks, structured inputs/outputs, tools, permission checks, handoffs, retries, budgets, timings and evidence. Never expose hidden chain-of-thought or secrets. |
| Navigation | Persistent sidebar | Grouped navigation with workspace/project/environment context and global search. |
| Pilot device scope | Desktop-only | Qualify 1440, 1280 and 1024 px; mobile workflows deferred. |
| Visual direction | Clean engineering platform | Modern SaaS control plane, strong information hierarchy, restrained surfaces, precise tables and meaningful data visualisations. |

### 2.2 Detailed dashboard and module decisions

| Area | Selected value | Design consequence |
|---|---|---|
| Dashboard composition | Workspace overview + needs-attention panel | Show platform status and mission overview first; keep a dedicated attention column/card visible in the initial viewport. |
| KPI set | Active missions; needs attention; verified outcomes; reconciliation required; failed missions; usage; approval wait time | Display these seven as the overview's primary KPI set. Engine health remains a separate health strip and is not counted as a KPI substitute. |
| Mission history fields | Mission; repository; environment; engine status; final status; created; agent | Keep these columns in the primary table. Optional metadata belongs in row expansion/detail, not as mandatory hidden columns. |
| Mission detail layout | Workflow canvas | Make the workflow/dependency canvas the primary visual, with node details in a contextual inspector. Retain timeline and tab/anchor access as secondary representations. |
| Engine visualisation | Two connected engine lanes | Separate Workflo and Handrail ownership while displaying one mission flow and Nexus final adjudication. |
| Approval UX | Contextual + global attention | Surface pending approvals in Overview attention and global mission filters/notifications; approval itself happens on the exact Mission Detail proposal. No duplicate approval authority. |
| Agent Trace | Full audit | Full inspectable operational trace, redacted and structured; no model private reasoning. |
| Evidence Explorer | Mission evidence tree | Group evidence hierarchically by mission, engine, step and verification purpose; retain a chronological alternative. |
| First-class modules | Mission Detail; Evidence; Audit Export; Environments; Analytics; Billing & Usage; Agent Trace; Integrations; Projects & Repositories | All have defined pilot routes and honest empty/unconfigured states. |

### 2.3 Non-negotiable layout priorities

1. Overview opens with workspace/project/environment context, platform health, the seven selected KPIs, active missions and a visible needs-attention panel.
2. The mission-outcome heatmap explains *how many missions occurred and what happened to them*. It is not a generic event heatmap.
3. Mission Detail opens on a workflow canvas. Workflo and Handrail have their own lanes, connected by explicit evidence and deployment dependencies. Nexus computes the aggregate verdict.
4. The mission history table uses the seven founder-selected columns as its default field set.
5. Approval entry is global and contextual, but decision authority remains the exact Handrail proposal. No bulk approval.
6. Agent Trace is an auditable event viewer. It reveals capabilities, tools, typed outputs and verification, not private model thought.
7. Evidence is navigated as a mission-centred proof tree, with signature/digest validation visible on each evidence item.
8. The visual system should resemble a high-quality modern engineering product, not a literal copy of the Dribbble screenshot.

### 2.4 Retained earlier decisions and boundaries

- Platform engineering remains the primary audience; developers, reviewers and security operators are role-aware secondary personas.
- One customer-facing Nexus application and one mission history. Workflo and Handrail retain separate engine ownership, runtimes, data authorities and cryptographic identities.
- The first pilot is desktop-only; no mobile approval/compensation qualification is implied.
- A standalone Approval Centre is not part of the pilot navigation. A global attention/approval view is provided through Overview, mission filters and the notification/search surfaces.
- The exact canonical frontend repository and framework still require ADR-NX-001. Do not create a second dashboard or duplicate the Workflo engine in Handrail.
- Exact logo, font family, brand hue, billing processor, integration providers and commercial price remain decisions; use provisional semantic tokens and provider-neutral states.

## 3. Product UX principles

### 3.1 Evidence before decoration

Every success label has an underlying verifiable record. UI status uses explicit states: `verified`, `runner_reported`, `human_reported_demo`, `pending`, `failed`, `stale`, `unknown`, `reconciliation_required`, `not_applicable`. Avoid generic “success” unless the scope is clear.

### 3.2 One mission, two engine authorities

Users see one Nexus mission timeline. Each event is labelled as Nexus, Workflo, Handrail, human or external deployment source. Workflo and Handrail are not separate navigation silos, but their ownership and evidence origins remain visible.

### 3.3 Make risk visible before action

Before any approval, display action type, exact target, environment, before/after values, row count, resource version, policy result, expiry, rollback/compensation conditions and what will happen on partial failure. The primary action is specific (“Approve this repair”) rather than vague (“Continue”).

### 3.4 Human authority is explicit

The UI must not imply that agent reasoning equals human acceptance. Plan acceptance is a separate human action. Handrail approval is a separate human action for each repair proposal. The screen must show the authenticated reviewer identity and approval scope. No bulk approve all.

### 3.5 Unknown is a first-class state

If an Edge call times out, show “Outcome unknown — reconciling target state”, not failed or successful. Disable retry/apply controls until reconciliation resolves the outcome. Explain the next safe action.

### 3.6 Progressive disclosure

The default dashboard is high signal. Technical details are available in expandable sections: agent tasks, tool calls, test artifacts, runtime profile, event IDs, digests, raw structured evidence and policy evaluation. Do not show model chain-of-thought. Display concise decision summaries and tool/evidence traces only.

### 3.7 Accessible and keyboard-operable

All controls need labels, focus states, keyboard access, contrast checks, reduced-motion support and non-color status cues. Charts and heatmaps need text alternatives and tabular equivalent views.

## 4. Information architecture

```mermaid
flowchart TD
  APP[Nexus Web Application]
  APP --> HOME[Platform Overview]
  APP --> MISSIONS[Mission History]
  APP --> PROJECTS[Projects & Repositories]
  APP --> ENVS[Environments]
  APP --> EVIDENCE[Evidence & Audit Export]
  APP --> ANALYTICS[Platform Analytics]
  APP --> AGENTS[Agent Trace]
  APP --> INTEGRATIONS[Integrations]
  APP --> BILLING[Billing & Usage]
  APP --> SETTINGS[Workspace Settings]
  HOME --> HEALTH[Platform / Engine Health]
  HOME --> QUEUE[Active Missions & Needs Attention]
  HOME --> CAL[12-week Mission Heatmap]
  HOME --> RECENT[Recent Mission Activity]
  MISSIONS --> FILTER[Search + Filters]
  MISSIONS --> DETAIL[Mission Detail]
  DETAIL --> TIMELINE[Mission Timeline]
  DETAIL --> PLAN[Plan & Code Review]
  DETAIL --> DEPLOY[Deployment Proof]
  DETAIL --> REPAIRS[Handrail Repair Review]
  DETAIL --> TRACE[Agent Execution Trace]
  DETAIL --> POST[Postcheck & Verdict]
  DETAIL --> PROOF[Evidence Manifest]
  REPAIRS --> APPROVE[Per-proposal human approval]
  REPAIRS --> COMP[Conditional compensation request]
  EVIDENCE --> EXPORT[Signed / redacted audit export]
```

### 4.1 Navigation model

Founder-approved persistent left sidebar:

- Overview
- Missions
- Projects & Repositories
- Environments
- Evidence & Audit Export
- Analytics
- Agent Trace
- Integrations
- Billing & Usage
- Settings

Do not add a separate Approvals sidebar item in the pilot. Pending approvals appear as a high-priority count in the Overview `Needs attention` panel and as a filter in Missions; opening one navigates to the exact mission and item-specific review panel. Human authorization is unchanged.

Bottom utility area:
- Current workspace selector.
- Project/environment context indicator.
- Platform connection/health shortcut.
- Help/documentation.
- User/profile/security controls.

Global top bar:
- Global search / command palette.
- Current workspace, project and environment breadcrumb/context switcher.
- Notification/activity icon.
- Theme switch (light/dark/system) and user session identity/role.

The currently selected workspace, project and environment must be obvious. Changing workspace or environment clears stale page state and re-fetches scoped data server-side. Environment selection must never silently change the target of an approval or action already under review.

## 5. Design system foundations

These are provisional design tokens, not a final brand palette. Implement tokens in the selected frontend's existing design system rather than scattering literal colors.

### 5.1 Visual language

- Product mood: precise, dependable, quiet, technical, modern.
- Theme: dual light and dark; light is the initial default, user preference is persisted per user.
- Light background: near-white neutral rather than pure white where useful for depth; light surfaces use subtle borders and minimal elevation.
- Dark background: deep neutral/slate canvas with layered surfaces; avoid pure black and preserve readable contrast for long tables and traces.
- Primary accent: restrained indigo/blue used for interactive focus and selected state, not every badge. The exact hue remains a brand decision.
- Success: subdued green, only for proven outcomes.
- Warning: amber for pending, stale or expiring states.
- Danger: red for failed/denied/blocked states.
- Unknown: neutral slate with an explicit question/clock icon; not greyed out to invisibility.
- Typography: highly legible sans-serif for UI, tabular numerals for metrics and IDs where useful, mono font for hashes/commands.
- Radius: consistent moderate radius, avoid over-rounded consumer-app aesthetic.
- Shadows: minimal; use border/spacing to define structure.
- Both themes must define every semantic token; no component may assume a white background or hard-code a theme-specific hex value.
- Theme toggle supports Light, Dark and System. System follows the OS preference until the user explicitly selects Light or Dark.

### 5.2 Token roles

| Token | Intended use |
|---|---|
| `surface.canvas` | Main page background; resolves separately in light/dark theme |
| `surface.panel` | Cards and detail sections; resolves separately in light/dark theme |
| `surface.subtle` | Search/filter bars, secondary panels |
| `surface.elevated` | Menus, popovers and dialogs |
| `border.default` | Standard separators |
| `border.strong` | Selected/focused item boundaries |
| `text.primary` | Main content |
| `text.secondary` | Metadata |
| `text.muted` | Non-essential timestamps; not for essential state |
| `accent.primary` | Primary CTA, active navigation, selected date |
| `state.verified` | Independently verified positive outcome |
| `state.pending` | Awaiting human or system work |
| `state.failed` | Known failure |
| `state.blocked` | Policy/authority/guardrail stop |
| `state.unknown` | Outcome not established |
| `state.demo` | Weaker demo-only attestation/runner mode |

### 5.3 Component style

- Buttons use verb-specific labels and distinct primary/secondary/destructive hierarchy.
- Density is balanced: tables use compact row spacing but generous column clarity; sticky headers on long data tables. Avoid excessive whitespace, but keep readable section breaks and enough vertical space for risk/approval context.
- Cards avoid excessive nested card-in-card patterns.
- Badges are used only for meaningful status/risk, never for every metadata field.
- Hashes and UUIDs are truncated visually but copyable and expandable.
- Empty states explain how to add first project/mission rather than showing decorative illustrations alone.
- Loading states use skeletons with stable layout; mutation controls show progress and prevent duplicate submits.

## 6. Overview dashboard

### 6.1 Page purpose and hierarchy

The Overview is a **platform command centre with needs-attention prioritised**. It is not a marketing page, a wall of telemetry or a calendar-first deployment history page. At first glance, an on-call platform engineer must understand:

- Whether Workflo and Handrail are available and correctly bound to the selected environment.
- Which missions are currently running or waiting.
- Which items need human intervention and why.
- How many missions are verified, failed or unresolved.
- Whether approvals are ageing or expiring.
- How usage is tracking for the selected period.
- What changed over the last twelve weeks.

The dashboard hierarchy is fixed as follows:

1. Page title + workspace/project/environment context + time range.
2. Compact engine/platform health strip (Workflo, Handrail, coordinator/event freshness).
3. Seven selected KPI cards.
4. Current missions and Needs Attention in a two-column region, with Needs Attention always visible without scrolling at the primary viewport.
5. Mission-outcome heatmap for the last twelve weeks.
6. Recent mission history table using the selected fields.

### 6.2 1440 px desktop composition

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ Nexus / Workspace / Project / Environment      Search  Alerts  Theme  Profile│
├───────────────────────┬──────────────────────────────────────────────────────┤
│ Overview              │ Overview                         Last 12 weeks  ⌄   │
│ Missions              │ Workspace / project / environment scope             │
│                       │                                                      │
│ BUILD                 │ ┌─────────────┐ ┌─────────────┐ ┌──────────────────┐ │
│ Projects & Repositories│ │ Workflo     │ │ Handrail    │ │ Nexus coordinator│ │
│ Environments          │ │ runner / QA │ │ Edge/policy │ │ events / freshness│ │
│                       │ └─────────────┘ └─────────────┘ └──────────────────┘ │
│ GOVERN                 │ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
│ Evidence               │ │ Active   │ │ Needs    │ │ Verified │ │ Reconcile│ │
│ Audit Export           │ │ missions │ │ attention│ │ outcomes │ │ required │ │
│                       │ └──────────┘ └──────────┘ └──────────┘ └──────────┘ │
│ OPERATE                │ ┌──────────┐ ┌──────────┐ ┌──────────┐            │
│ Analytics              │ │ Failed   │ │ Usage    │ │ Approval │            │
│ Agent Trace            │ │ missions │ │ this period│ │ wait time│            │
│ Integrations           │ └──────────┘ └──────────┘ └──────────┘            │
│                       │                                                      │
│ ACCOUNT                │ ┌──────────────────────────────┐ ┌────────────────┐ │
│ Billing & Usage        │ │ Active missions / recent work│ │ NEEDS ATTENTION│ │
│ Settings               │ │ mission · repo · env · engine│ │ approvals      │ │
│                       │ │ final · created · agent       │ │ stale previews │ │
│                       │ │ ...                           │ │ unknown apply  │ │
│                       │ └──────────────────────────────┘ │ failed checks  │ │
│                       │                                  │ ...            │ │
│                       │                                  └────────────────┘ │
│                       │ ┌──────────────────────────────────────────────────┐│
│                       │ │ 12-week mission-outcome heatmap                  ││
│                       │ │ volume intensity + outcome legend                ││
│                       │ └──────────────────────────────────────────────────┘│
│                       │ ┌──────────────────────────────────────────────────┐│
│                       │ │ Recent mission history (selected columns)        ││
│                       │ └──────────────────────────────────────────────────┘│
└───────────────────────┴──────────────────────────────────────────────────────┘
```

At 1280 px, reduce card padding and allow the KPI cards to wrap to a 4+3 arrangement. At 1024 px, retain the sidebar in compact mode, move Needs Attention above the active mission list or use a 60/40 split, and allow the heatmap to span full width. Do not remove attention state or clip target/environment labels.

### 6.3 Engine health strip (not an outcome KPI)

The health strip contains three compact cards:

**Workflo**
- Current runtime/runner connectivity state.
- Healthy/eligible runner count if the source reports it.
- Last heartbeat and stale threshold.
- Qualified runtime class (for example, strict KVM vs demo-local); this is not inferred from mere connectivity.
- Active/expired leases and queue summary.
- Link to the relevant environment or health detail.

**Handrail**
- Edge connectivity state and last heartbeat.
- Target environment binding.
- Policy watermark freshness.
- Queue/lease health and active reconciliation count.
- Kill-switch state where the user has authority to view it.
- Link to the environment's Edge/target detail.

**Nexus coordinator**
- API/event ingestion health.
- Last successful event projection timestamp.
- Oldest pending outbox/inbox item if exposed by telemetry.
- Worker/reconciliation scheduler status.
- Compatibility/schema version status.

Health semantics: `healthy`, `degraded`, `stale`, `offline`, `unknown`, `not_configured`. A missing heartbeat is never green. A connected engine does not prove a mission outcome. Health strip cards are operational infrastructure facts, not an aggregate trust score.

### 6.4 Seven founder-selected KPI cards

The dashboard must show exactly these seven top-level KPI concepts. Implement responsive wrapping, not replacement with unselected metrics.

| KPI | Definition | Required display | Click-through |
|---|---|---|---|
| Active missions | Missions in non-terminal active states for the selected scope | Count + small breakdown by stage; as-of time | Missions filtered to active |
| Needs attention | Missions/action items requiring human intervention, including pending review, stale, failed, applied-unverified and unresolved cases | Count + category breakdown | Global needs-attention view with exact action required |
| Verified outcomes | Count and rate of missions meeting the deterministic completion predicate | Verified count / eligible completed missions; show numerator and denominator | Verified mission list; excludes incomplete/unknown items from denominator with explanation |
| Reconciliation required | Missions/proposals whose target outcome is not yet authoritatively determined | Count + oldest age | Reconciliation queue / affected missions |
| Failed missions | Missions with a known terminal failure verdict | Count + time range and top failure categories | Failed mission list |
| Usage | Server-derived usage for the selected billing period | Current consumption, unit, configured limit/budget if known, period | Billing & Usage ledger |
| Approval wait time | Pending human approvals' median age or completed approval turnaround, explicitly labelled | Median duration + pending count and oldest pending age | Mission list filtered to pending approvals |

Metric contracts:
- Every KPI has an explicit time range, workspace/project/environment scope, source timestamp and definition.
- A missing source or incomplete sample uses `No data`, `Stale` or `Unknown`; it does not display zero.
- A verified-outcome rate must not use all missions as denominator if only completed/eligible missions are in scope. Display both numerator and denominator.
- Approval wait time must distinguish current pending age from completed approval turnaround. Do not mix these into one unlabeled number.
- Usage is derived from server-side Workflo/Handrail usage events, not model assertions or frontend counters.
- KPI cards are links to the exact filtered detail view. They are not decorative/non-interactive.

### 6.5 Active missions and Needs Attention region

The left content panel shows active missions with:
- Mission/ticket title and stable mission ID.
- Repository and branch/commit shorthand.
- Environment.
- Workflo stage/status.
- Handrail stage/status (or `not started` when properly gated).
- Aggregate status and current next-step label.
- Created time and responsible agent/task identity.

The right **Needs Attention** panel is visually prominent and sorted by severity/expiry/age, not simply newest first. Categories:
1. Human plan acceptance required.
2. Repair approval required or expiring.
3. Stale target preview requiring a new preview.
4. Failed test/QA or failed mission requiring triage.
5. Apply outcome unknown / reconciliation required.
6. Applied but not verified / postcheck pending or failed.
7. Engine/platform degradation blocking a stage.

Each item shows mission ID/title, environment, reason, age/expiry and a direct action link. No one-click approval from the overview card; opening the item navigates to the exact review panel. A target action cannot be reissued merely by clicking a notification.

Empty state: “Nothing needs attention” plus the last successful reconciliation/event refresh time. Do not show a green “All safe” guarantee.

### 6.6 Twelve-week mission-outcome heatmap

The selected semantics are **mission volume and outcome**.

- A date cell's fill intensity maps to the number of missions created or closed on that date. The chosen event basis must be fixed in the API contract; default is `created_at` for mission volume. Do not mix created and updated events into one daily count.
- Each populated day has a count label available to assistive technology and on hover/focus.
- Outcome state markers for the day show the distribution of verified, failed, attention-required and unresolved/reconciliation-required missions. Markers are separate from intensity so volume is not mistaken for success.
- Selected day opens a drawer containing mission list, final verdict, Workflo state, Handrail state, environment and created/completed timestamps.
- Provide an accessible table/list equivalent with the same data. Keyboard arrows move between dates; Enter/Space selects; Escape closes the drawer.
- Date range selector: Last 12 weeks default; 30 days; 90 days; custom. Date boundaries and timezone are shown in the tooltip and follow workspace timezone setting.
- Tooltips must show exact counts by outcome, total missions and whether the selected day is fully loaded.
- A day with no missions is only zero once the server confirms that the time bucket is complete. Loading, unavailable and partial data are distinct.
- Color is not the only encoding. Use a combination of fill intensity, shape/pattern markers, counts and a visible legend.

### 6.7 Recent mission history table

The Overview's compact table follows the same core schema as Mission History. Default columns, in order:
1. Mission (title + ID).
2. Repository (repository name + branch or commit summary).
3. Environment.
4. Engine status (Workflo and Handrail shown as distinct sublabels/mini-states).
5. Final status (Nexus aggregate verdict).
6. Created (timestamp, timezone-aware on hover).
7. Agent (initiating agent/role or `Human initiated`).

Row click opens the Mission Detail workflow canvas. Row actions are secondary: open, copy mission ID, export mission evidence (only when authorised). Sorting and pagination are server-side. No destructive action in this table.

### 6.8 Overview filters and refresh

- Scope controls: workspace, project, environment and date range.
- Scope is reflected in the URL where safe and in a persistent scope crumb.
- Changing environment or workspace invalidates prior page projections and reloads server-authorised data.
- Show last updated timestamp and transport mode (live stream / polling) where meaningful.
- If stream/polling is delayed, show `Updates delayed` and make the age visible.
- Do not claim real-time if the server is using bounded polling.

## 7. Mission history page

Mission History is the durable operational index across the selected workspace/project/environment. It reuses the reference screenshot's day-grouped history pattern but shows Nexus missions rather than deployments.

### 7.1 Page header and controls

Header contains title `Missions`, a short description (“Code changes and governed actions, linked by evidence”), a date-range selector, `New mission` (if the current role may create one) and export menu. Search is server-backed and tenant-scoped.

Search fields may include mission ID, ticket ID/title, repository, branch, commit SHA, environment, agent ID, proposal ID and action ID. Results must not reveal cross-tenant existence or metadata.

### 7.2 Filters

- Workspace/project.
- Repository.
- Environment.
- Date range.
- Aggregate verdict.
- Workflo status.
- Handrail status.
- Agent role/identity.
- Pending approval.
- Stale preview.
- Reconciliation required.
- Failed mission.
- Evidence verification class (`verified`, `runner_reported`, `human_reported_demo`, `invalid`, `unknown`).

Filters are presented as a compact top toolbar with active filter chips and a clear-all action. The page remembers filter state in the URL/query string when safe. Filter counts and result counts are server-derived. Client filtering is never a security boundary.

### 7.3 Default table field set

The founder-selected table columns are the default and must not be replaced with deployment-centric fields:

| Column | Display | Rules |
|---|---|---|
| Mission | Title, ticket reference, mission ID | Title primary; ID copyable; truncation opens full value |
| Repository | Repo, branch and short commit | Link only if provider permission and scope allow |
| Environment | Environment name + trust tier | Production/demo distinct; never infer from color alone |
| Engine status | Workflo and Handrail separate sub-states | Two compact lane states; `not started` differs from `unknown` |
| Final status | Nexus aggregate status/verdict | Exact terminal/active state; link to verdict explanation |
| Created | Relative time + absolute timestamp on hover | Workspace timezone; UTC available in detail |
| Agent | Initiator and agent role when present | Human/system initiation explicitly labelled |

Additional fields such as duration, author, reviewer or finished time may appear in the row expansion or mission detail, but they are not required default columns.

### 7.4 Day grouping and row behaviour

- Group by date using workspace timezone, with sticky group labels where useful.
- Group header shows mission count and outcome summary (verified, failed, attention, unresolved).
- Row click opens `/missions/:missionId` and focuses the workflow canvas.
- Keyboard selection and open are supported; row action menu is reachable without pointer.
- Keep filters, sort, cursor and selected scope when navigating back from a mission.
- Use stable cursor pagination; no offset-based drift when new missions arrive.

### 7.5 Export behaviour

CSV export is for metadata and reporting. Signed evidence export is a separate asynchronous job, requested through the mission or Evidence/Audit Export surface. Before export, show tenant/workspace, filters, date range, item count, redaction profile, included evidence classes and retention. Exports are audited and cannot include secrets or unrestricted target data by default.

## 8. Mission detail experience — workflow canvas first

Mission Detail is the main working surface. The founder selected a **workflow canvas** as the primary layout and **two connected engine lanes** as the workflow representation. Do not make tabs or a long timeline the initial visual. Timeline remains an alternate representation for chronological audit.

### 8.1 Page header

Header remains visible above the canvas and contains:
- Mission title, ticket/source reference and mission ID.
- Project/repository/branch and exact source commit where known.
- Environment with trust tier.
- Aggregate Nexus verdict and current stage.
- Plan revision and digest short form.
- Initiator/agent and created timestamp.
- Action area containing only the currently permitted next action (for example accept plan, confirm deployment, review repair, open reconciliation). No generic `Run` button.
- `Stop mission`/`Cancel requested` semantics separately displayed from target compensation.

A compact status ribbon below the header shows Workflo and Handrail sub-status independently and the last event update timestamp.

### 8.2 Primary workflow canvas

The canvas is a dependency-aware visual representation of one mission. It contains a Nexus coordination header and two swimlanes:

**Workflo lane — software change and assurance**
1. Intake / repository snapshot.
2. Analysis and plan revision.
3. Human plan acceptance.
4. Regression test / implementation.
5. Test execution and independent QA.
6. Code review/merge reference.
7. Artifact/deployment proof.
8. Signed Workflo attestation.
9. Read-only post-action verification (after Handrail readback).

**Handrail lane — governed external action**
1. Action proposal generated from qualifying Workflo evidence.
2. Policy evaluation and preview.
3. Human approval per proposal.
4. Edge assignment / lease / fencing.
5. Typed action apply.
6. Target ledger and readback.
7. Reconciliation or conditional compensation when explicitly requested.

**Nexus coordination nodes**
- Mission admitted and identity mapping verified.
- Cross-engine dependency gate.
- Evidence index and signature validation.
- Final mission verdict.

The normal dependency is Workflo plan accepted → code/QA verified → artifact/deployment proof → qualifying signed attestation → Handrail proposal/preview → human approval → apply → target readback → Workflo postcheck → Nexus evidence adjudication. Handrail can run safety-critical reconciliation, expiry, kill switch, audit export and permitted compensation while Workflo is unavailable; the full mission cannot be marked complete without its required Workflo result.

### 8.3 Canvas visual grammar

- Each lane has a clear engine label and ownership note.
- Nodes are grouped by phase, not by arbitrary agent count.
- Directed connectors represent prerequisites; dotted connectors represent informational/evidence links; blocked connectors display the unmet dependency.
- Node shape is consistent; status is conveyed by text/icon plus color, never color alone.
- Every node shows: title, owner, state, concise result, timestamp or duration, and evidence count where available.
- A selected node opens the right-side inspector with detailed fields and actions. It does not navigate away from the canvas.
- Canvas supports fit-to-view, zoom in/out, pan, reset, minimap/overview and keyboard node traversal.
- At 1024 px, collapse the right inspector into a modal/drawer and keep the two lanes scrollable; do not merge Workflo and Handrail into one indistinguishable list.
- The canvas is read-only with respect to engine state. Buttons in inspectors submit explicit mission/engine commands through the correct API; dragging a node never changes execution order.

### 8.4 Node states and interaction contract

| Node state | Visual | Interaction |
|---|---|---|
| Not started | Neutral outlined node | Explain prerequisite and reason it has not started |
| Queued | Neutral with queue indicator | Show queue time and admission state |
| Running | Active accent + progress glyph | Open task/lease/heartbeat details; do not imply percentage if none exists |
| Awaiting human | Amber attention marker | Link to exact plan acceptance or repair approval |
| Passed / verified | Green only with explicit verified label | Open authoritative evidence and verifier details |
| Runner-reported | Neutral/demo marker | Explain weaker trust level; never style as verified |
| Failed | Red error marker | Show failure summary, logs/evidence permitted, next safe action |
| Blocked | Amber/red blocked marker | Show policy/dependency blocker and owner |
| Stale | Warning/clock marker | Show which preview/plan/lease is stale and what must be repeated |
| Unknown / reconciling | Neutral pulse/clock marker | Lock unsafe retry/apply and show reconciliation activity |
| Skipped / not applicable | Muted labelled node | Explain why policy or workflow made it unnecessary |

Node click opens an inspector with: source engine, source record ID, step ID, state, transition history, start/end times, input/output digests, capability/policy decisions, evidence links, retries, stop reason and allowed actions. Raw secret-bearing payloads are never rendered.

### 8.5 Canvas plus chronology

Provide a secondary `Timeline` toggle/anchor within Mission Detail. It presents the same immutable events ordered by server sequence and timestamp. Timeline is useful for investigations and audit export, but does not replace the canvas as the default landing view.

### 8.6 Plan review and acceptance

Plan review is shown as a node inspector and a structured section. Display problem statement, hypothesis, files/path scope, test strategy, execution profile, proposed action contracts, affected target count and risks. The user accepts the exact immutable revision/digest. A changed plan produces a new revision and invalidates dependent approvals/previews. Plan acceptance does not authorize a Handrail repair.

### 8.7 Workflo execution and QA inspector

Display source snapshot/base/head SHA; branch; changed files; test manifest; expected/actual tests, passed/failed/skipped; independent QA verifier; runner identity and runtime profile; egress/budget limits; teardown/residue result; evidence receipt and signature. Separate test correctness from sandbox trust. If the proof is only local/runner-reported, show the exact warning and prevent any production action whose policy requires stronger proof.

### 8.8 Deployment proof inspector

Display environment, artifact/image digest, deployment identity, rollout/deployment ID, source commit, timestamp, health/readiness result and receipt source. Explicitly label human-reported demo confirmation. Production repair is disabled unless the deployment proof satisfies the environment's policy.

### 8.9 Handrail repair inspector

Display action contract/version, target environment, target resource identifier (masked when required), before/after value, resource version, policy decision/version, preview digest, expiry, proposer, approval state, apply state, Edge/lease info, target ledger and readback. Repair sets are sequential and non-atomic; per-proposal approval is mandatory where policy requires. Partial apply is shown explicitly.

### 8.10 Final verdict panel

Nexus aggregate verdict is computed server-side from deterministic required evidence predicates. The UI displays the verdict, rule-set/version, checked inputs and missing requirements. It does not infer completion from node colours or a majority of successful nodes. An unknown or applied-but-unverified state is never shown as verified complete.

## 9. Repairs and approvals UX

### 9.1 Repair set overview

A repair set is a visual grouping of up to five individual proposals for the demo. It is not an atomic or bulk action.

Display:
- Target environment.
- Action contract and version.
- Number of proposals.
- Previewed, approved, applied, failed, stale and unknown counts.
- Execution order.
- Stop-on-first-non-APPLIED policy.
- Explicit statement: “Each row is approved and executed independently; this set is not atomic.”

### 9.2 Per-item review card/table

Columns/fields:
- Item ordinal.
- Target resource identifier (redacted/masked where appropriate, reveal with permission).
- Current value and expected resource version.
- Proposed value.
- Action contract/version.
- Policy decision and policy version.
- Preview digest.
- Expiry.
- Risk/impact label.
- Approval state and approver.
- Apply/readback state.

A reviewer must inspect each item and approve individually. There is no bulk “approve all”. A button may navigate between items, but it cannot approve multiple without a fresh explicit decision for each item.

### 9.3 Approval action design

Before enabling approval:
- Verify reviewer session and CSRF token server-side.
- Verify correct tenant/environment and role.
- Check proposal is pending and preview not expired.
- Check exact proposal digest, arguments, policy version and target resource version.
- Ensure approver satisfies separation-of-duties requirements.

Button: `Approve this repair`.
Secondary action: `Reject repair`.
Never use generic “Run” or “Continue” for approval.

### 9.4 Apply state panel

Show each item sequence:
`approved → queued → leased → applying → applied → readback verified`

Possible terminal/exception states:
`rejected`, `expired`, `stale`, `denied`, `failed`, `unknown`, `reconciliation_required`, `undo_blocked`, `compensated`.

After a failed/unknown row, stop subsequent rows and show:
- Which row reached what authoritative state.
- Which later rows were not attempted.
- Whether target effect is confirmed, absent or unknown.
- What operator or reviewer can do next.
- Why automatic replay/undo is disabled.

### 9.5 Conditional compensation UI

Compensation is a new controlled operation, not an “undo last thing” shortcut.

Show original receipt, current target state, expected restore value, resource version, reason, whether condition still holds, separate policy result and required approval. If target drifted, show `Compensation blocked — target changed after original action` and do not render an active confirm button.

## 10. Evidence Explorer — mission evidence tree

### 10.1 Primary navigation model

The founder selected a mission-centred evidence tree. The left side of the Evidence Explorer presents a searchable mission/evidence hierarchy; the right side presents the selected evidence item and verification report. A chronological stream is available as a secondary view.

```text
Mission NX-... — Final verdict: reconciliation_required
├── Nexus coordination
│   ├── Mission intake + identity mapping
│   ├── Accepted plan reference and mission state events
│   ├── Cross-engine correlation manifest
│   └── Final adjudication report (if available)
├── Workflo — code and assurance
│   ├── Repository/source snapshot
│   ├── Plan revision + human acceptance
│   ├── Execution attempt and runner identity
│   ├── Test manifest + raw test evidence (redacted)
│   ├── Independent QA verifier report
│   ├── Runtime isolation / teardown evidence
│   ├── Workflo signed attestation
│   └── Post-action verification evidence
└── Handrail — governed action
    ├── Action contract/version
    ├── Proposal + canonical argument digest
    ├── Policy evaluation
    ├── Preview + preview digest + expiry
    ├── Human approval event / reviewer session context
    ├── Edge assignment + lease/fencing evidence
    ├── Target operation ledger / action receipt
    ├── Target readback / reconciliation result
    └── Conditional compensation request / receipt (when applicable)
```

The tree is generated from actual evidence relationships. Do not render placeholder nodes as if evidence exists. Missing expected evidence is shown as `Required but missing` with the rule that expects it; it is not a clickable fabricated file.

### 10.2 Tree navigation and filters

- Search by mission, evidence ID, digest prefix, engine, evidence type, signer/key ID or verification result.
- Expand/collapse per mission, engine and step.
- Filter by `All`, `Required`, `Verified`, `Invalid`, `Expired`, `Unknown`, `Runner-reported`, `Human-reported demo`.
- Filter by Workflo, Handrail or Nexus origin.
- Tree items show evidence count and verification summary, not a misleading completeness percentage.
- Tree keyboard navigation: arrows move, Enter selects, Space expands/collapses, Home/End navigate visible roots, Escape clears selection/focuses search.
- Selected item state is encoded in URL only when permission-safe.

### 10.3 Evidence detail inspector

Each evidence item shows:
- Evidence ID, evidence type, schema version and issuing engine.
- Mission ID, step ID, native source ID and correlation IDs.
- Issuer/signing identity, key ID, signature status and trust-root status.
- Canonical content digest and linked artifact digests.
- Created timestamp, validity window, expiry/revocation status.
- Data classification, redaction/retention class and access reason if applicable.
- Verifier identity/version, verification time and precise pass/fail/inconclusive reasons.
- Related evidence items (predecessor, successor, parent manifest, target ledger, postcheck).
- Download/view actions only when the current principal is authorised.

Possible verification statuses: `verified`, `invalid_signature`, `digest_mismatch`, `unknown_key`, `revoked_key`, `expired`, `missing_dependency`, `inconclusive`, `runner_reported`, `human_reported_demo`, `not_yet_verified`. Use exact backend values where available; display labels map to canonical machine values.

### 10.4 Evidence integrity and export

- Evidence rows are append-only in the UI. A correction is a new superseding event/reference, not editing the old item.
- A tree parent may be cryptographically signed or merely an index; identify the difference clearly.
- Default export is redacted. Raw source archives, secrets, customer PII and target records require narrower permission and explicit purpose.
- An export creates an asynchronous job with selected missions, evidence classes, redaction profile, included payload policy, requester, time and signed manifest digest.
- Show progress states `queued`, `building`, `verifying`, `ready`, `failed`, `expired`.
- A download link is short-lived and scoped; every download is audited.

### 10.5 Chronological alternative

The `Timeline` view provides event ordering by server sequence and observed timestamp, with filters for engine, evidence type and verification status. It must not imply strict causal order based solely on client timestamps. Prefer engine event sequence/correlation and record clock uncertainty where relevant.

## 11. Contextual approval and attention surfaces

There is no separate first-class Approval Inbox navigation item in the founder-selected pilot design. Approval remains a core Handrail-controlled workflow and must be discoverable through three consistent surfaces:

1. **Overview `Needs attention`:** pending approvals, expiring previews, stale target rows and unresolved actions appear with count, risk, expiry and direct mission link.
2. **Mission History filters:** users can filter by `pending approval`, `approval expiring`, `stale`, `reconciliation required` or `applied unverified`.
3. **Mission Detail → Repairs & approvals:** the exact proposal is reviewed and approved/rejected here. The panel shows the ticket context, project/environment, target identity, action contract, arguments, before/after state, preview digest, expiry, policy, requester and separation-of-duties evaluation.

The contextual review flow must retain every original approval requirement:
- Only currently pending, unexpired proposals are actionable.
- The reviewer must have a valid human session, tenant membership, required role and CSRF protection.
- Approval binds to the exact proposal/action arguments, preview digest, policy version and target resource version.
- A proposer must not approve their own action when the configured separation-of-duties policy forbids it.
- Agent tokens never receive approve/reject/undo authority.
- Each proposal is decided individually. No bulk “approve all”.
- Expired proposals remain visible as read-only history and need a new preview/approval cycle.

A future dedicated Approval Center may be introduced only after usage evidence shows that contextual review is insufficient. It must reuse Handrail as authority; it must not become a second approval system.

## 12. Projects, repositories and environments

### 12.1 Projects page

- Project name and workspace.
- Linked repository/provider and default branch.
- Allowed path profiles.
- Workflo project binding and latest verified run.
- Connected Handrail environment mapping.
- Active missions and policy status.
- Setup health: identity mapping, webhook/connection state, credentials and permission scopes (never reveal secret material).

### 12.2 Environments page

Show dev/demo/staging/production as distinct environment cards with:
- Engine mapping IDs hidden by default but inspectable by authorized admin.
- Environment type and trust tier.
- Target connection status.
- Policy version/watermark.
- Last Edge heartbeat.
- Deployment proof source.
- Allowed actions and limits.
- Kill switch state and last change.

A demo environment must be visually distinct. Do not make production and synthetic demo cards appear interchangeable.


### 12.3 Integrations page

The Integrations page is a first-class module for connecting and observing the systems Nexus depends on. It is not a generic marketplace for arbitrary model plugins.

Integration categories:
- **Source control:** repository host, installation/account, selected repositories and granted scopes.
- **CI and build evidence:** provider identity, workflow/repository binding, callback/webhook status and the exact commit association.
- **Artifact/deployment:** registry and deployment provider, environment mapping, artifact digest and deployment-receipt source.
- **Customer execution:** Handrail Edge connection, environment identity, heartbeat, policy watermark and supported action contracts.
- **Notifications (later within the same module):** destination, event subscriptions and delivery status. Do not hard-code notification providers into mission state transitions.

Each integration detail page must show:
- Provider and connected account/installation identifier.
- Tenant/workspace/project scope.
- Granted permission scopes and requested-vs-granted comparison.
- Connection health, last successful verification and last error.
- Webhook delivery/inbox health and event deduplication status where applicable.
- Credential expiry/rotation metadata, but never secret values or reusable tokens.
- Reconnect, verify, restrict scope and revoke controls as allowed by role.

Connection status values: `connected`, `degraded`, `reauth_required`, `revoked`, `misconfigured`, `unknown`. An integration showing connected is not evidence that a particular mission event has been verified. Verify controls must be read-only unless their contract clearly describes a narrowly scoped handshake.

### 12.4 Billing & Usage page

Billing & Usage is a first-class visibility surface. It must not grant execution permissions or weaken any security/policy gate.

Pilot page areas:
- **Current plan / account state:** plan name or `unconfigured`, billing status, billing contact placeholder only when supplied by the account, renewal/period dates if returned by the billing system.
- **Usage summary:** Workflo compute/runtime usage, model/provider usage where metered, Handrail proposals/actions, evidence storage/export usage and any configured limits.
- **Usage ledger:** timestamp, engine, meter, quantity, source event ID, correlation/mission ID, period and reconciliation status.
- **Invoices and payment settings:** render only when a billing provider and verified account data are configured. Keep provider integration behind an adapter; do not invent payment details or fabricate invoices in the pilot.
- **Usage alerts:** approaching/exceeded budget, rejected metering event, unverified usage batch and provider reconciliation discrepancy.

Every usage row is derived from server-side engine usage events and deduplicated by engine + event ID. A model's claimed token count or an agent-supplied usage field is not a billing source of truth. Subscription status may affect commercial limits but never changes the user's action permissions, approvals or engine trust requirements. If billing is not yet connected, the page still shows usage telemetry and an explicit `Billing not configured` state.

### 12.5 Analytics page

Analytics is a first-class module, distinct from the operational Overview. Overview answers “what needs attention now”; Analytics answers “how has delivery and execution behaved over a measured period?”

Core panels:
- Mission volume and outcomes by day/week, project and environment.
- Verified-completion rate with numerator, denominator and excluded/incomplete missions.
- Median and percentile time from mission creation to verified completion.
- Workflo run/test outcomes and runner trust-class distribution.
- Handrail approval wait, preview expiry/staleness, apply result and compensation outcomes.
- Reconciliation rate and duration, including unknown/ambiguous outcomes.
- Integration health over time where historical heartbeat coverage exists.
- Usage trends by engine and meter (linked to Billing & Usage).

Every chart exposes date window, filter scope, sample count, definition and last data refresh. No DORA metric or benchmark is labelled as such without an explicit event dictionary and validated completeness. No data is not zero. Analytics are read-only projections and must never modify mission or approval state.



### 12.6 Agent Trace module — full audit mode

Agent Trace is a first-class navigation destination and is embedded in Mission Detail. The selected mode is **full audit**: an operator can reconstruct which bounded task ran, which tools were called, which permission checks passed, what structured result was produced and which evidence followed.

This is not a chain-of-thought viewer. Never display hidden reasoning, private system/developer prompts or unredacted sensitive payloads.

#### Global Trace layout

- Header: `Agent Trace`, date range, workspace/project/environment scope and live/refresh status.
- Filter rail: mission, agent role, agent identity, parent agent, tool/action, provider/model route, task contract version, status, retry, budget condition and permission decision.
- Main event table: timestamp/sequence, mission, agent role, task summary, tool count, permission outcome, status, duration and evidence count.
- Detail inspector: selected task or tool invocation, structured input/output references, capability check, digest, redaction status, execution timing, retries, trace links and next safe action.
- Correlation panel: parent task, child tasks, handoff events, predecessor evidence and downstream mission node.

#### Required event fields

| Field | Meaning | Exposure policy |
|---|---|---|
| `trace_event_id` | Immutable trace event identifier | Visible/copyable |
| `mission_id`, `step_id` | Nexus mission and step | Visible within tenant scope |
| `engine_run_id` | Native Workflo/Handrail run or proposal reference | Visible if authorised |
| `agent_id`, `agent_role`, `agent_version` | Executing agent identity | Visible; internal credentials never shown |
| `parent_task_id`, `handoff_id` | Delegation lineage | Visible |
| `task_contract_version` | Versioned task schema | Visible |
| `objective_summary` | Human-readable task objective | Sanitised/structured only |
| `input_refs`, `input_digest` | Context and artifact references | References/digests visible; payload access separately authorised |
| `tool_id`, `tool_version` | Exact tool/action contract | Visible |
| `argument_digest`, `argument_preview` | Tool arguments | Preview is field-allowlisted and redacted |
| `capability_decision` | Allowed/denied and matched capability | Visible with reason/rule ID |
| `policy_decision` | Deterministic policy result when relevant | Visible; policy source/version link |
| `started_at`, `finished_at`, `duration_ms` | Execution timing | Visible; distinguish missing clocks |
| `attempt`, `retry_of`, `stop_reason` | Retry and terminal context | Visible |
| `model_route`, `provider`, `model_version` | Model metadata | Visible where available; no API key material |
| `budget_limit`, `budget_used` | Token/time/cost/tool budgets | Visible if metered; label estimates vs final accounting |
| `output_schema`, `output_digest` | Structured output contract and digest | Visible |
| `evidence_refs` | Produced/consumed evidence | Links to Evidence Explorer |
| `redaction_manifest` | Which data was withheld and why | Visible; never show the redacted value |

#### Task and tool interaction

- Selecting an agent task expands its child tool events and delegated tasks.
- Selecting a tool event opens the exact schema version, safe argument preview, permission result, authoritative response summary and evidence produced.
- `Denied` events remain visible; they are important audit events and must not disappear from the trace.
- Retry attempts appear as linked sibling/child events, not overwritten prior rows.
- A task with no evidence output can still be valid, but the trace must not label it verified unless the required verifier says so.
- Copy trace ID, event ID, digest and correlation ID controls must not copy hidden sensitive fields.
- Raw request/response payload viewing requires a separately authorised debug role and audited purpose; the pilot may omit raw payload viewing entirely.
- Error stack traces are redacted for tokens, paths and customer data; a downloadable restricted diagnostic package requires explicit authorisation.

#### Trace statuses

`queued`, `running`, `waiting_for_tool`, `delegated`, `awaiting_human`, `succeeded`, `failed`, `denied`, `cancelled`, `timed_out`, `budget_exhausted`, `reconciliation_required`, `unknown`. UI labels map canonical state; do not introduce a local agent success state independent from mission state.

#### Safety copy and authority

The Trace view is read-only in the pilot. A future retry/re-run button must create a new task/attempt with a new task ID and fresh capability validation; it cannot replay an old tool call blindly. No agent trace row exposes approval/undo controls unless the action is routed to a separate authenticated human review workflow.

## 13. CLI and web parity

The web and `nexus` CLI are two interfaces to the same mission APIs and server-side state. Do not build a separate CLI-only state machine.

CLI journey:

```mermaid
flowchart TD
  I[nexus init] --> C[nexus fix ticket.md]
  C --> P[Plan generated]
  P --> A[nexus plan accept]
  A --> W[Workflo executes code + QA]
  W --> D[Engineer merges/deploys]
  D --> DC[nexus deployment confirm]
  DC --> R[Handrail proposals + previews]
  R --> H[Human reviews in web]
  H --> AP[nexus apply]
  AP --> ST[nexus status]
  ST --> V[Readback + postcheck]
  V --> E[Verified mission evidence]
```

Command intent and UI mapping:

| CLI | Web equivalent |
|---|---|
| `nexus init` | Create workspace/project/environment setup |
| `nexus fix <ticket>` | New mission intake |
| `nexus plan show` | Plan review |
| `nexus plan accept` | Accept exact plan revision |
| `nexus status [mission]` | Mission detail/timeline |
| `nexus review` | Opens the pending-review filtered mission list; reviewer opens the exact mission/item review surface |
| `nexus deployment confirm` | Deployment proof panel |
| `nexus apply` | Request approved Handrail proposals (never approve them) |
| `nexus stop` | Request cancellation/stop; display reconciliation status |
| `nexus undo` | Request conditional Handrail compensation via authorized human/session path |
| `nexus evidence export` | Evidence export UI/job |

No CLI flag such as `--yes`, `--approve-all` or agent token may bypass human approval. CLI outputs must say when an operation is pending human approval in the web session.

## 14. Notifications and real-time updates

- Notify on new plan awaiting acceptance, approval requested, approval expiry, stale target preview, apply failure/unknown, reconciliation required, postcheck failure and final mission verdict.
- Notification contains a link to the correct tenant-scoped mission/action and minimal sensitive data.
- Prefer server-sent events or existing transport if already supported; fall back to bounded polling and display update age.
- Duplicate events must not create duplicate notifications.
- Email/Slack integrations are later scope; do not hardcode provider notification logic into mission state machine.

## 15. Desktop-first pilot behaviour

Founder selection: **desktop-only pilot**. The pilot design and qualification target is a desktop browser experience. Do not allocate the 12-day build to mobile navigation, mobile approval layouts or a 390 px acceptance target.

Supported pilot viewport targets:
- **1440 px and wider:** primary reference viewport; full sidebar and multi-column overview.
- **1280 px:** supported desktop layout; tables and cards may tighten while retaining named fields and state semantics.
- **1024 px:** minimum qualified pilot viewport; sidebar may collapse to icon/label mode, lower-priority columns may move into detail drawers, and mission pages may stack into one column.

Below 1024 px, show a clear unsupported/narrow-viewport notice or a deliberately constrained read-only fallback; do not imply that approval, apply or compensation workflows are mobile-qualified. Do not hide status or silently clip target identity. The semantic DOM and component boundaries should make a later responsive phase possible, but responsive/mobile design is not a pilot acceptance requirement.

Desktop ergonomics remain important: keyboard navigation, high-DPI scaling, browser zoom, reduced motion, accessible focus and readable dense operational tables are required.

## 16. Content and interaction copy

Use precise, calm language. Examples:

| State | Recommended copy |
|---|---|
| Awaiting plan | “Review the proposed plan before Workflo starts editing.” |
| Tests verified | “Workflo QA verified this test profile against the recorded source revision.” |
| Local runner | “Demo-local execution. This is not proof of production isolation.” |
| Deployment human attestation | “Operator-reported deployment. Production repair remains disabled.” |
| Pending approval | “This repair is previewed and waiting for a human reviewer.” |
| Applying | “Handrail is applying this approved action.” |
| Unknown | “The target outcome is not yet known. Nexus is reconciling before any retry.” |
| Partial set | “Some items were applied. The remaining items were stopped after the first non-success.” |
| Target stale | “The target changed after preview. Review a new preview before approval.” |
| Compensation blocked | “The target no longer matches the state required for safe compensation.” |
| Complete | “Verified complete — required code, deployment, repair and postcheck evidence passed.” |

Avoid: “AI fixed everything”, “guaranteed”, “undo instantly”, “atomic batch” or “100% safe”.

## 17. Accessibility, privacy and security UX

- Support WCAG 2.2 AA target as a design goal; validate the actual selected stack with automated and manual checks.
- Keyboard navigation must reach calendar dates, filter controls, tables, modals and approval actions.
- Provide accessible labels for status icons and heatmap cells.
- Color contrast must meet the selected standard for body text, small text and controls.
- Do not expose sensitive record data in activity previews, notification payloads or analytics.
- Mask PII and resource identifiers when the user's role does not permit full view.
- Session expiry and re-authentication must not silently resubmit approvals.
- CSRF protection and human-session requirements are server-enforced; UI hiding alone is not security.
- Destructive/compensation confirmation must show the exact operation and target state.

## 18. Frontend architecture and component inventory

The canonical frontend repository/path is not final until ADR-NX-001. Workflo's maintained Next.js dashboard is the leading candidate based on prior repository review; confirm ownership, auth/session integration and branch state before coding. Handrail's React/Vite console remains an engine-owned surface unless an explicit consolidation ADR says otherwise. Do not create a third dashboard or move the Workflo Python engine into Handrail TypeScript packages.

### 18.1 Application structure

```mermaid
flowchart TB
  Browser[Desktop browser]
  Browser --> Shell[Workspace shell / auth boundary]
  Shell --> Router[Route tree + route guards]
  Router --> Pages[Page composition layer]
  Pages --> Features[Feature modules]
  Features --> Query[Server-state/query adapters]
  Features --> UI[Shared design system]
  Query --> API[Nexus BFF / public API]
  API --> Projection[Mission and evidence projections]
  Projection --> WF[Workflo API adapter]
  Projection --> HR[Handrail API adapter]
  Projection --> Events[Mission event stream / outbox projection]
```

Nexus UI is a presentation and command surface. It does not become the authority for policy, identity, engine state, approval, target writes or evidence verification.

### 18.2 Proposed route map

| Route | Screen | Primary responsibility |
|---|---|---|
| `/overview` | Overview | Platform health, selected KPIs, active missions, attention, heatmap |
| `/missions` | Mission history | Search/filter/group mission records |
| `/missions/:missionId` | Mission detail | Workflow canvas, node inspector, timeline, approvals and evidence links |
| `/projects` | Projects | Workspace projects and repository bindings |
| `/projects/:projectId` | Project detail | Repo profile, Workflo mapping, environments and active missions |
| `/environments` | Environments | Environment registry and health |
| `/environments/:environmentId` | Environment detail | Edge, policy watermark, deployment proof and target scope |
| `/evidence` | Evidence explorer | Mission/evidence tree and evidence detail inspector |
| `/evidence/exports` | Audit export | Export jobs, scope, manifests and downloads |
| `/analytics` | Analytics | Measured mission/engine/approval/usage performance |
| `/agent-trace` | Agent Trace | Full audit trace index and detail inspector |
| `/integrations` | Integrations | Connected providers and engine-side connections |
| `/integrations/:integrationId` | Integration detail | Scope, health, verification, reconnect and revoke |
| `/billing` | Billing & Usage | Usage summary and server-derived ledger; provider status where configured |
| `/settings` | Settings | Workspace/profile/security/preferences and bounded administration |

There is no `/approvals` product silo in the pilot. Approval-specific global discovery is a filtered Missions/attention view and the exact decision is made inside `/missions/:missionId`.

### 18.3 Navigation groups

- **Overview:** Overview.
- **Work:** Missions.
- **Build:** Projects & Repositories; Environments.
- **Govern:** Evidence; Audit Export.
- **Operate:** Analytics; Agent Trace; Integrations.
- **Account:** Billing & Usage; Settings.

Sidebar requirements: current route highlight; icon + text labels; collapsible group headings; workspace selector; selected project/environment context; unread/attention count only where meaningful; keyboard navigation; compact mode at 1024 px. Do not make colour-only active state.

### 18.4 Component hierarchy

```text
NexusApp
├── AuthBoundary
├── WorkspaceShell
│   ├── WorkspaceSidebar
│   │   ├── WorkspaceSwitcher
│   │   ├── NavigationGroups
│   │   ├── AttentionCountLink
│   │   └── AccountFooter
│   ├── GlobalHeader
│   │   ├── BreadcrumbContext
│   │   ├── GlobalSearchCommand
│   │   ├── EnvironmentContextSwitcher
│   │   ├── NotificationCenter
│   │   └── ThemeProfileMenu
│   └── RouteOutlet
│       ├── OverviewPage
│       │   ├── EngineHealthStrip
│       │   ├── SevenKpiGrid
│       │   ├── ActiveMissionsPanel
│       │   ├── NeedsAttentionPanel
│       │   ├── MissionOutcomeHeatmap
│       │   └── RecentMissionTable
│       ├── MissionHistoryPage
│       │   ├── MissionSearchFilterBar
│       │   ├── ActiveFilterChips
│       │   └── DayGroupedMissionTable
│       ├── MissionDetailPage
│       │   ├── MissionHeader
│       │   ├── EngineStatusRibbon
│       │   ├── MissionWorkflowCanvas
│       │   │   ├── NexusCoordinationLane
│       │   │   ├── WorkfloLane
│       │   │   ├── HandrailLane
│       │   │   ├── DependencyEdges
│       │   │   └── CanvasControls
│       │   ├── NodeInspector
│       │   ├── PlanAcceptancePanel
│       │   ├── PerProposalApprovalPanel
│       │   ├── MissionTimelineView
│       │   └── MissionEvidenceSummary
│       ├── ProjectsPage / ProjectDetailPage
│       ├── EnvironmentsPage / EnvironmentDetailPage
│       ├── EvidenceExplorerPage
│       │   ├── MissionEvidenceTree
│       │   ├── EvidenceFilters
│       │   └── EvidenceInspector
│       ├── AuditExportPage
│       ├── AnalyticsPage
│       ├── AgentTracePage
│       │   ├── TraceFilterBar
│       │   ├── AgentEventTable
│       │   └── TraceEventInspector
│       ├── IntegrationsPage / IntegrationDetailPage
│       ├── BillingUsagePage
│       └── SettingsPage
└── GlobalOverlayHost
    ├── ConfirmDialog
    ├── ScopePicker
    ├── ExportDialog
    ├── KeyboardHelp
    └── ToastRegion
```

### 18.5 Feature module boundaries

Each page module owns display composition, client-side selection state, query keys, local view preferences and input validation. The API adapter owns transport, schema validation and error normalisation. The server owns authorization, transitions, filtering scope, policy and truth. Shared UI components cannot call engine APIs directly.

Suggested conceptual feature directories (adapt to existing canonical repository; do not force these paths if its conventions differ):

```text
src/
  app/                 # route tree, auth boundaries, global error/loading boundaries
  shell/               # sidebar, header, context, command palette
  design-system/       # tokens, primitives, status semantics, data display
  features/
    overview/
    missions/
    mission-detail/
    workflow-canvas/
    approvals/          # contextual human review; not an independent authority
    projects/
    environments/
    evidence/
    audit-exports/
    analytics/
    agent-trace/
    integrations/
    billing/
    settings/
  api/                  # typed Nexus public API adapters only
  schemas/              # runtime-validated response contracts
  state/                # query cache and non-authoritative UI preferences
  test-fixtures/        # sanitised synthetic fixtures
```

### 18.6 Server-state and mutation rules

- API responses are authoritative projections. The UI may cache them but cannot mutate engine state locally.
- Tenant/workspace identity derives from the authenticated server session, never from an arbitrary client-supplied tenant ID.
- Project/environment IDs in routes are resolved and authorised server-side on every request.
- Cursor pagination for histories and event streams.
- Mutations use idempotency keys where the underlying operation supports them.
- Approval/apply/undo/compensation/final verdict do not use optimistic updates.
- A command accepted by API is shown as `requested`/`pending` until authoritative engine events confirm transition.
- Cache keys include safe tenant/workspace/project/environment scope; clear scoped cache on logout, tenant switch, role change and 401/403.
- Use runtime schema validation for server responses; unknown safety-critical enum values fail closed and show compatibility warning.
- Use event stream or bounded polling; show last refresh and stale state.

### 18.7 Proposed frontend view-model contracts

These are UI projection shapes, not new engine authority. Generate/validate them from the public Nexus API contract in the implementation repository; don't duplicate independent lifecycle state.

```ts
export type DisplayTrust =
  | "verified" | "runner_reported" | "human_reported_demo"
  | "inconclusive" | "invalid" | "unknown";

export interface MissionListRow {
  missionId: string;
  ticketRef?: string;
  title: string;
  repository: { name: string; url?: string; branch?: string; commitShort?: string };
  environment: { id: string; name: string; trustTier: string };
  engineStatus: {
    workflo: { state: string; trust?: DisplayTrust; updatedAt?: string };
    handrail: { state: string; updatedAt?: string };
  };
  finalStatus: { state: string; verdict?: string; explanationRef?: string };
  createdAt: string;
  initiatingAgent?: { id?: string; role?: string; displayName?: string };
}

export interface MissionKpi {
  key: "active" | "attention" | "verified" | "reconciliation" | "failed" | "usage" | "approval_wait";
  value: number | string | null;
  unit?: string;
  numerator?: number;
  denominator?: number;
  sampleCount?: number;
  asOf: string;
  freshness: "fresh" | "stale" | "unknown" | "not_configured";
  definitionVersion: string;
  scope: { workspaceId: string; projectId?: string; environmentId?: string };
}

export interface WorkflowNodeView {
  nodeId: string;
  missionId: string;
  engine: "nexus" | "workflo" | "handrail";
  phase: string;
  title: string;
  state: string;
  ownerRef?: string;
  sourceRecordRef?: string;
  startedAt?: string;
  finishedAt?: string;
  summary?: string;
  evidenceCount: number;
  allowedCommands: string[];
  blockedReason?: string;
}

export interface WorkflowEdgeView {
  edgeId: string;
  fromNodeId: string;
  toNodeId: string;
  relation: "prerequisite" | "evidence" | "informational";
  state: "satisfied" | "pending" | "blocked" | "unknown";
}

export interface AgentTraceEventView {
  eventId: string;
  missionId: string;
  stepId: string;
  agentId: string;
  agentRole: string;
  toolId?: string;
  capabilityDecision: "allowed" | "denied" | "not_applicable";
  status: string;
  startedAt: string;
  finishedAt?: string;
  argumentDigest?: string;
  outputDigest?: string;
  evidenceRefs: string[];
  redactionReasons: string[];
}
```

### 18.8 Error, loading and empty states

- Network unavailable: preserve last-known data with a visible stale timestamp; disable risky commands when freshness is required.
- API 401/403: clear scoped cached data, re-authenticate or display permission explanation; never leak prior tenant state.
- Unsupported schema version/unknown safety-critical state: show compatibility error and disable related action.
- No missions: guide to project/repository setup and a synthetic first mission.
- No evidence: state which workflow stage has not produced evidence; do not show a blank folder with implied success.
- Integration missing: show `Not connected` / `Not configured` with requirements, not a fake connected green state.
- Billing provider not configured: show server-derived usage and an explicit billing-unconfigured message.
- Empty analytics window: show sample size zero only when data completeness proves it; otherwise `No data available`.

## 19. Screen-by-screen acceptance checklist

### Application shell and navigation
- Correct workspace/project/environment scope is always visible.
- Persistent grouped sidebar has exactly the approved pilot destinations.
- No duplicate dashboard or standalone Approval Centre navigation route.
- Workspace/environment switching clears prior scoped data and refetches server-authorised projections.
- Theme Light/Dark/System is applied consistently and persisted.

### Overview
- Engine health is visibly separate from mission outcome.
- Seven selected KPI cards appear with definitions, numerator/denominator where relevant, source timestamp and freshness.
- Needs Attention is visible beside active missions in the first desktop viewport.
- Heatmap intensity maps to mission volume; outcome markers/counts are separate.
- A selected day reveals mission-level outcomes and engine states.
- Recent mission table uses exactly the selected default field set.

### Mission history
- Default columns are Mission, Repository, Environment, Engine Status, Final Status, Created and Agent.
- Search and filters are server-authorised and tenant-scoped.
- Date grouping uses workspace timezone; absolute timestamps are available.
- Filter and pagination state survive navigating into and back from a mission.

### Mission detail workflow canvas
- Canvas is the default detail view; the two engine lanes remain visually distinct.
- All Workflo/Handrail/Nexus nodes and dependencies come from server projections.
- Node selection opens exact inspector and evidence links.
- Canvas state does not become an execution authority; dragging/layout changes cannot trigger commands.
- Unknown/reconciling nodes disable unsafe retry/apply actions.
- Timeline is available as secondary view.
- Aggregate verdict displays deterministic predicate/rule-set and missing proof.

### Approval UX
- Pending approvals appear in global Needs Attention and mission filters/notifications.
- Decision occurs on exact Mission Detail proposal with before/after, digest, policy and expiry.
- Human session, CSRF, role, tenant and separation-of-duties enforced server-side.
- No agent token approve/reject/undo; no bulk approval.

### Agent Trace
- Full audit fields (task, tool, capability, handoff, retry, budget, timing, output and evidence) are inspectable.
- Denied/failed events remain visible.
- Redaction reasons are visible without exposing redacted values.
- Hidden chain-of-thought/system prompts/secrets never render.
- Trace is read-only; retry creates a new authorised attempt only through explicit future workflow.

### Evidence tree and audit export
- Tree groups Nexus, Workflo and Handrail evidence by mission/step.
- Missing required evidence is explicit and not fabricated.
- Signature, key, digest, expiry, revocation and verifier statuses are distinct.
- Export scope, redaction profile, requester, manifest and download are audited.

### Platform modules
- Projects/repositories show accurate engine identity mapping and repo permission scope.
- Environments show environment trust tier, Edge/policy status and kill switch visibility.
- Analytics show event definitions, denominators, sample counts and freshness.
- Integrations show scopes and connection verification; secrets never shown.
- Billing shows server-derived usage and honest unconfigured provider state.

### Desktop qualification and accessibility
- 1440, 1280 and 1024 px layouts tested in both themes.
- No unsafe clipping of mission ID, target, environment, digest, approval conditions or final verdict.
- Keyboard/screen reader can reach the workflow canvas, node inspector, table, tree and decision controls.
- Below 1024 px is explicitly unsupported or constrained; no mobile workflow is implied.

## 20. Visual QA and implementation tasks

The following implementation order translates the founder's selections into build tasks. Each ticket must be tied to the chosen canonical frontend repo by ADR-NX-001; paths below describe feature ownership, not an instruction to create a new repository.

| Task ID | Area | Implementation | Acceptance evidence | Priority |
|---|---|---|---|---|
| UI-001 | Design tokens | Semantic light/dark tokens, typography, spacing, radii and status semantics | Token parity test + screenshots both themes | P0 |
| UI-002 | App shell | Auth boundary, persistent grouped sidebar, context header, notifications, command palette | Route and scope navigation tests | P0 |
| UI-003 | Overview health strip | Workflo, Handrail and Nexus freshness/health cards | Missing/stale signals never green; click-through | P0 |
| UI-004 | Seven KPI cards | Active, attention, verified, reconciliation, failed, usage, approval wait | Numerator/denominator/freshness definitions + API fixture tests | P0 |
| UI-005 | Needs Attention panel | Global attention projection, severity/expiry/age ordering, direct mission routing | No direct approval from card; exact target route test | P0 |
| UI-006 | Active missions panel | Compact active mission list | Correct Workflo/Handrail/aggregate status separation | P0 |
| UI-007 | Mission-outcome heatmap | 12-week volume intensity + separate outcome state counts | Day count/outcome reconciliation and keyboard tests | P1 |
| UI-008 | Recent mission table | Seven selected columns and date grouping | Column contract, server sort/cursor and URL filters | P0 |
| UI-009 | Mission history | Search/filter/grouped table | Tenant-safe server filtering and deep links | P0 |
| UI-010 | Mission header | Ticket/project/repo/env/plan revision/verdict | Current scoped state and action gate | P0 |
| UI-011 | Workflow canvas | Nexus header, Workflo lane, Handrail lane, dependency edges | Fixture graph matches state machine and prerequisites | P0 |
| UI-012 | Canvas node inspector | Details, evidence, history and allowed action controls | No local state transition; permission revalidation | P0 |
| UI-013 | Timeline alternate | Ordered immutable event view | Server sequence/correlation preserved | P1 |
| UI-014 | Plan review | Revision/digest and human accept | Exact digest bound; new plan invalidates dependent decisions | P0 |
| UI-015 | Workflo/QA panel | Source SHA, tests, verifier, runtime and teardown | Runner-reported distinguished from verified | P0 |
| UI-016 | Deployment proof | Artifact/env/deploy receipt | Demo attestation cannot satisfy production gate | P0 |
| UI-017 | Repair set | Individual proposal list and partial state | Explicit non-atomic sequence/stop-on-first-non-APPLIED | P0 |
| UI-018 | Contextual approval | Exact proposal review from mission + overview attention | Human session, CSRF, SoD and digest tests | P0 |
| UI-019 | Apply/reconcile | Progress and unknown lockout | Unknown locks retry until authoritative reconciliation | P0 |
| UI-020 | Compensation | Conditional compensation request | Disabled after target drift; new approval binding | P1 |
| UI-021 | Evidence tree | Mission/engine/step grouping and inspector | Required/missing/invalid evidence states correctly rendered | P0 |
| UI-022 | Audit export | CSV and signed/redacted export jobs | Scope/digest/permission/audit test | P1 |
| UI-023 | Agent Trace | Full audit index + event inspector | Tool/capability/handoff/budget/evidence event contract tests | P0 |
| UI-024 | Projects/repos | Repository/project and engine identity binding | Mapping validation and scope tests | P1 |
| UI-025 | Environments | Target, Edge, policy watermark, trust tier and kill switch | Health freshness and access checks | P1 |
| UI-026 | Analytics | Mission outcome, reliability, approval, reconciliation, usage metrics | Metric definitions, denominator and refresh metadata | P2 |
| UI-027 | Integrations | Connection/scope/health/verify/revoke surfaces | Provider scope and secret redaction tests | P1 |
| UI-028 | Billing & Usage | Usage cards/ledger and provider-neutral billing state | Server-derived, deduplicated usage; no fabricated invoice | P1 |
| UI-029 | Responsive desktop | 1440/1280/1024 layouts, compact sidebar at 1024 | Viewport screenshots and overflow audit | P0 |
| UI-030 | Accessibility | Keyboard, screen reader, contrast, reduced motion | Automated and manual audit record | P0 |
| UI-031 | Error/loading/empty states | Standard route and feature states | No blank page or misleading stale/zero values | P0 |
| UI-032 | Notifications/search | Global attention/search and deep links | Tenant scope, duplicate event and permission tests | P1 |
| UI-033 | Analytics/billing trust | Definitions and source-of-truth labels | Unknown data not shown as zero; provider state honest | P2 |
| UI-034 | UX content | Exact state-specific copy and risk explanation | Content review against state machine | P0 |
| UI-035 | Visual regression | Storybook or existing screenshot harness for core components | Theme/viewport regression suite | P1 |

P0 is needed for the safe integrated pilot; P1 completes the selected core experience; P2 follows after actual event telemetry and billing/provider data are available. Do not pretend P1/P2 are backed by a provider or production service before integration exists.

## 21. Design validation plan

1. Prototype overview and mission detail with synthetic data.
2. Run five scenario walkthroughs: golden path, test failure, stale target preview, Edge lost acknowledgement, and conditional compensation blocked.
3. Test with at least three platform engineering/DevOps/SRE reviewers from the proposed 12-day pilot.
4. Ask each reviewer to identify engine health, current mission state, next action, target data change and evidence proving the outcome.
5. Measure time to locate a failing runner/Edge signal, pending approval, unresolved reconciliation, agent tool invocation and audit export.
6. Collect comprehension errors, not only aesthetic preference.
7. Iterate copy and information hierarchy before implementing motion/polish.
8. Capture light- and dark-theme screenshots at 1440, 1280 and 1024 px and attach to implementation issue/PR.

## 22. Design non-goals

- Do not copy the Dribbble artwork, exact metrics or proprietary assets.
- Do not make a generic AI chat page the primary app.
- Do not create separate Workflo and Handrail customer dashboards.
- Do not expose model chain-of-thought.
- Do not let UI state authorize actions.
- Do not represent a repair set as atomic or all-or-nothing.
- Do not promise instant/automatic rollback.
- Do not introduce DORA metrics unless their event semantics and sample completeness are documented.
- Do not build speculative enterprise analytics, complex subscription administration or a broad connector marketplace in the pilot; implement the selected first-class modules as bounded MVP surfaces with honest unconfigured/limited states.
- Do not implement mobile workflows in the desktop-only pilot.
- Do not expose chain-of-thought under the label of transparent agent trace.


## 23. Founder selection application record

**Initial selection set:** 27 December 2026  
**Detailed redesign selections:** received 27 December 2026  
**Specification version:** 1.2  
**Status:** selections applied to page hierarchy and screen interaction model.

### 23.1 Final selected answers

| Question | Selection |
|---|---|
| Primary user | Platform engineering / DevOps / SRE |
| Theme | Dual light/dark |
| Information density | Balanced |
| Dashboard composition | Workspace overview + needs-attention panel |
| Calendar semantics | Mission volume and outcome |
| KPI set | Active, attention, verified, reconciliation, failed, usage, approval wait time |
| History table fields | Mission, repository, environment, engine status, final status, created, agent |
| Mission detail layout | Workflow canvas |
| Workflow visualisation | Two connected engine lanes |
| Approval UX | Contextual + global attention |
| Agent trace | Full audit |
| Evidence explorer | Mission evidence tree |
| Visual direction | Clean engineering platform |
| Navigation | Persistent sidebar |
| Mobile approach | Desktop-only pilot |
| Must-have modules | Mission detail, evidence, audit export, environments, analytics, billing, agent trace, integrations, projects/repositories |

### 23.2 Selection-to-screen traceability

| Selection | Implemented design consequence |
|---|---|
| Overview + attention | Active mission panel and Needs Attention panel share the main dashboard area; attention is visible on first viewport. |
| Mission-outcome calendar | Cell intensity encodes mission volume; outcome distribution is a separate marker/count layer. |
| Seven KPI cards | Fixed seven-card set; engine health remains a separate strip. |
| Seven history fields | Mission, Repository, Environment, Engine Status, Final Status, Created, Agent are the primary table fields. |
| Workflow canvas | Mission Detail lands on a dependency-aware canvas; timeline is secondary. |
| Two engine lanes | Workflo and Handrail ownership stays distinct; Nexus owns coordination and final verdict. |
| Contextual + global approvals | Global discovery from Overview/filters/notifications; exact item decision in Mission Detail under Handrail authority. |
| Full audit trace | Agent tasks/tools/capabilities/handoffs/retries/budgets/timing/outputs/evidence are inspectable; private reasoning is not shown. |
| Mission evidence tree | Evidence is grouped by Nexus, Workflo and Handrail under each mission with verification details. |
| Clean engineering visual | Modern restrained SaaS layout, balanced density, precise tables and meaningful data visuals. |
| Dual theme + desktop | Both themes at 1440/1280/1024; no mobile qualification. |

### 23.3 Explicitly retained safety requirements

The global attention surface is not an approval authority. Approval must still be performed by an authenticated human principal through the exact Handrail proposal, bound to canonical arguments, preview digest, target version, policy version and expiry. No bulk approve. Agent tokens never gain approve/reject/undo authority. The workflow canvas, trace and evidence tree are display/query surfaces; they cannot determine policy, execute target writes or override engine verifiers.

### 23.4 Version history

- **v1.0:** provisional product-design structure and initial reference adaptation.
- **v1.1:** applied platform persona, dual theme, balanced density, overview home, heatmap, transparent trace, sidebar and desktop-only pilot.
- **v1.2:** applied detailed ten-question selections; changed dashboard to attention-first overview composition, defined seven KPIs and seven table fields, made workflow canvas the primary Mission Detail surface, formalised two engine lanes, full audit trace and mission evidence tree.

## 24. Complete screen blueprint and visual composition

**Visual concept asset:** `PROJECT_NEXUS_OVERVIEW_VISUAL_CONCEPT.png` is included in the document pack as a visual direction reference for the Overview. It is a generated, static concept—not an implemented frontend, a functional prototype or evidence of live product state. All sample organisation names, metrics, timestamps, mission IDs, service names and statuses shown in the concept are illustrative synthetic content. Use the screen contracts below, not the pixels alone, as the implementation source of truth.

This section is the implementation reference for the complete pilot application. The screenshot supplied by the founder is used as structural inspiration: a persistent sidebar, high-signal header, activity calendar, concise KPI area, search/filter controls and grouped data table. Nexus adapts those patterns to engineering mission orchestration. Avoid cloning the exact product, branding or pixels.

### 24.1 Global shell dimensions and layout rules

| Element | Desktop baseline | Behaviour |
|---|---:|---|
| Sidebar expanded | 232–248 px | Persistent; group headings; labels and icons |
| Sidebar compact | 68–76 px | At 1024 px; tooltips and accessible labels |
| Global header | 56–64 px | Sticky within app shell |
| Main content max width | 1600 px | Fluid between sidebar and viewport |
| Main horizontal padding | 24 px at 1440+; 20 px at 1280; 16 px at 1024 | Tokenised, not per-page arbitrary |
| Panel radius | 10–14 px | Consistent across cards, tables and inspectors |
| Standard card padding | 18–22 px | Dense table surfaces can use 12–16 px |
| Table row | 48–56 px | Metadata may wrap to a second line |
| Form control | 36–40 px | Keyboard focus and label visible |
| Inspector width | 360–440 px | Drawer/right pane; never cover critical canvas context |

The main page uses a 12-column grid at 1440 px with a 24 px gutter. At 1280 px use a 12-column grid with narrower gutter. At 1024 px use a compact sidebar and content grid; avoid multi-column layouts that make action previews unreadable.

### 24.2 Visual direction: clean engineering platform

The interface should feel composed, precise and calm. Use a mostly neutral canvas, high-contrast typography, thin separators, restrained indigo/blue interaction colour and sparing state colours. Avoid neon gradients, excessive glass effects, decorative 3D, heavy shadows and glowing AI motifs. Data visualisations should be the primary colour-bearing elements.

The Dribbble reference's background illustration is not appropriate for the engineering workspace itself. Nexus should use a clean application canvas and reserve visual emphasis for mission status, dependency, risk, evidence and action context.

### 24.3 Page header pattern

Every first-level page follows the same rhythm:
- Breadcrumb/context line.
- H1 title and one-sentence purpose.
- Scope controls aligned on the right if relevant.
- Primary page action at most one, with explicit permission gating.
- Optional secondary action menu.
- Page-level freshness timestamp for projected/live data.

Do not create page headers with many equally weighted CTAs. Keep `Create mission`, `Add project`, `Connect integration` or `Request export` as the one primary action where allowed.

## 25. Overview page — component-level specification

### 25.1 Header and scope

Title: `Overview`.
Subtitle: `Platform health and verified engineering work across your workspace.`
Right-hand controls: workspace/project selector, environment filter, date window (Last 12 weeks default), refresh state. Environment scope defaults to `All configured environments` only when this is an explicit server-supported scope. Never silently select production.

### 25.2 Health strip card content

Each card displays engine/service name, state, last heartbeat, one operational indicator and link. The state label must be textual. The card is not a click-to-enable switch. For example:
- Workflo: `Connected · 2 eligible runners · heartbeat 18s ago · Strict runtime: not qualified`.
- Handrail: `Connected · Edge online · policy watermark current · 1 action awaiting reconcile`.
- Nexus: `Operational · event projection current 12s ago · outbox backlog 0`.
These are example fixture strings, not production claims. Empty or unknown data uses honest labels.

### 25.3 KPI visual hierarchy

At 1440 px, use four cards in the first KPI row and three in the second, or a 7-card responsive grid that maintains consistent card widths. Do not compress the seven into tiny dashboard tiles. Each card has small label, large value, one contextual secondary line, freshness/source indicator and click-through affordance. The `Needs attention` KPI can use a subdued warning accent because it identifies intervention, but no colourful recommendation/summary box is needed.

### 25.4 Active missions vs attention panel

Use a 7/5 or 8/4 width split depending on available space. Active missions occupy the larger panel. Needs Attention remains sticky/visible within the first content region and is sorted with this precedence:
1. Potentially unsafe ambiguous target outcome.
2. Failed/blocked action requiring operator intervention.
3. Expiring or stale approval/preview.
4. Plan acceptance and other human decisions.
5. Degraded platform dependency that blocks a mission.

Within severity, sort by expiry then age. A user can filter by category. Do not allow snoozing to mutate mission state; notification dismissal can only affect the user's local read marker.

### 25.5 Selected-day drawer

When a heatmap cell is selected, show a drawer or anchored panel with:
- Date + timezone.
- Total mission count.
- Verified / failed / needs attention / reconciliation counts.
- Mission rows with title, environment, engine status and final status.
- Link `Open mission history for this day`.
- No direct action or approval button from the calendar drawer.

### 25.6 Overview interactions

| Interaction | Result |
|---|---|
| Click Active missions KPI | Opens Missions with active filter and existing scope |
| Click Needs attention KPI | Opens Missions/attention view grouped by action type and severity |
| Click Verified KPI | Opens verified mission list; denominator definition shown |
| Click Reconciliation KPI | Opens missions whose target outcome is unresolved |
| Click Failed KPI | Opens failed mission history |
| Click Usage KPI | Opens Billing & Usage period matching dashboard |
| Click Approval wait KPI | Opens pending approval filter sorted by age |
| Click engine health card | Opens corresponding Environment/Integration detail |
| Click heatmap cell | Opens selected-day drawer; no state mutation |
| Click mission row | Opens Mission Detail workflow canvas |

## 26. Mission history — detailed interaction specification

### 26.1 Table layout

The history page has a single filter/search row above a grouped table. At 1440 px, the table should show all seven selected columns without horizontal scrolling. Column widths are responsive but have minimums so status labels are not truncated. On 1024 px, keep Mission, Environment, Engine Status and Final Status visible; Repository, Created and Agent may display compactly in a row detail region only if viewport constraints require it. This must not silently drop data from export or accessibility tree.

### 26.2 Search/filter behaviour

- Search uses a debounced server query with clear search and query-state URL support.
- Filter popovers show available values only within the user's authorised scope.
- Active filters appear as removable chips.
- Clear all restores current workspace default and last 12 weeks, not global cross-tenant data.
- Server returns result count only when count is permitted and efficient; otherwise use `More results` cursor behaviour.
- New missions arriving while user is on a page show a `New missions available` banner rather than reordering rows unexpectedly.

### 26.3 Table states

- Loading: skeleton header/rows with stable widths.
- Empty filtered state: “No missions match these filters” with Clear filters.
- No missions in workspace: onboarding steps to connect repository/project and start first mission.
- Partial data: show source freshness and incomplete event projection warning.
- API failure: retry control and cached-data timestamp; risky actions are not available from cached list.

## 27. Mission workflow canvas — specification

### 27.1 Canvas structure

The canvas is not a free-form whiteboard. It is a deterministic server-projected state graph with a fixed, readable layout. Use a top-to-bottom or left-to-right progression; selected recommendation is left-to-right across phases, with two horizontal swimlanes below a Nexus coordination band.

```mermaid
flowchart LR
  subgraph N[Nexus coordination]
    IN[Mission admitted] --> MAP[Identity and scope mapped]
    MAP --> GATE[Evidence/dependency gates]
    GATE --> VERDICT[Final adjudication]
  end
  subgraph W[Workflo lane — code and assurance]
    W1[Source snapshot] --> W2[Plan + human acceptance]
    W2 --> W3[Regression test + code change]
    W3 --> W4[Tests + independent QA]
    W4 --> W5[Merge / artifact / deployment proof]
    W5 --> W6[Signed Workflo attestation]
    W6 --> W7[Read-only postcheck]
  end
  subgraph H[Handrail lane — governed action]
    H1[Typed proposal] --> H2[Policy + preview]
    H2 --> H3[Human approval per item]
    H3 --> H4[Leased Edge apply]
    H4 --> H5[Target ledger + readback]
  end
  W6 --> H1
  H5 --> W7
  W7 --> GATE
  GATE --> VERDICT
```

This is the reference flow. Actual workflows may contain additional/repeated nodes for revisions, retries, repair items and reconciliation. The UI must render actual nodes and dependencies rather than hardcoding only the happy path.

### 27.2 Canvas phase grouping

Group nodes into the following phase containers:
- `Intake & scope` (Nexus).
- `Plan & implement` (Workflo).
- `Deploy & attest` (Workflo + external deployment receipt).
- `Preview & approve` (Handrail + human reviewer).
- `Apply & reconcile` (Handrail).
- `Postcheck & adjudicate` (Workflo + Nexus).

### 27.3 Cross-lane dependencies

Required cross-lane edges must be visible and named:
- Workflo attestation → Handrail proposal admission.
- Exact deployed artifact proof → repair environment binding.
- Handrail approval → Edge action assignment.
- Target readback → Workflo read-only postcheck.
- Engine receipts → Nexus final evidence adjudication.

If any dependency is unavailable, dependent nodes show blocked/waiting state and the canvas edge communicates the blocker. An edge cannot be manually marked satisfied by a UI user.

### 27.4 Node detail inspector tabs

When a node is selected, show these internal tabs/sections as relevant:
- Summary: what happened, state, owner, time.
- Inputs: safe structured references and digests.
- Output: typed result and outcome reason.
- Authority: capability/policy/approval decision if applicable.
- Evidence: links, digest and verification.
- History: state changes, retries, cancellation, fencing and reconciliation.
- Actions: only commands currently allowed for the human principal.

### 27.5 Canvas controls and accessibility

- Fit to view.
- Zoom in/out with keyboard alternatives.
- Pan via drag and keyboard navigation.
- Minimap/overview for complex missions.
- Focus selected node with visible focus ring.
- Move between nodes in reading order.
- Screen reader announcement includes node label, engine, state, prerequisite state and evidence count.
- Offer `Switch to timeline` and `View as accessible list`.
- Keep node state represented in text and icon; colour is supplemental.

### 27.6 Canvas safety requirements

- Layout changes are UI-only and cannot mutate plan DAG or order.
- Retry, cancel, approve, apply and compensate are not generic node drag/drop actions.
- A disabled action explains the exact precondition or permission failure.
- A stale browser view must refresh/revalidate before any action.
- The canvas never derives final `verified_complete`; it displays the server verdict and inputs.

## 28. Global and contextual approval UX

### 28.1 Global attention entry points

Global approval discovery is available from:
- Overview Needs Attention.
- Header notification indicator and notification drawer.
- Mission History filters: `Pending approval`, `Expiring`, `Stale`.
- Global search/command result for an exact mission or proposal, subject to permission.

The global surface shows requester, mission, environment, proposal count, oldest pending age, expiry and whether the reviewer is eligible. It is not a bulk action queue.

### 28.2 Contextual review page state

The exact proposal review is a contextual panel in Mission Detail's Handrail lane/node inspector. It contains:
1. Mission/ticket reason and linked code fix/plan digest.
2. Environment, action contract/version and target resource identity.
3. Before and after values, row/resource version and max affected count.
4. Policy decision/rule version and risk explanation.
5. Preview digest and expiration.
6. Approval separation-of-duties status and authenticated reviewer identity.
7. Apply order and non-atomic/stop-on-first-non-APPLIED warning.
8. Compensation conditions and possible blocked state.

Buttons: `Approve this repair`, `Reject repair`. No `Approve all`, no approval from agent trace, no approval from the global attention card.

### 28.3 Approval interaction safeguards

- Clicking Approve opens a final summary panel bound to a server-provided exact digest.
- If proposal or target version changes before submit, server returns stale/expired and UI refreshes preview; old approval cannot be reused.
- Session expiry requires re-authentication and a new explicit submission; do not auto-submit after login.
- The UI shows successful decision only after authoritative Handrail approval event is received.
- Reject requires reason where configured and creates an immutable decision event.
- If user is ineligible due to role, SoD or same proposer, explain the reason without leaking restricted policy internals.

## 29. Agent Trace — full-audit screen composition

### 29.1 Main screen split

At 1440 px:
- Top: title, scope/date filters, export (if authorised).
- Left/filter rail: roles, tools, providers, statuses, permission outcomes, retries, budget conditions.
- Centre: event table or tree grouped by mission → agent task → tool invocations.
- Right inspector: selected event metadata, structured input/output preview, permission check, evidence and related mission node.

The detail inspector may be hidden until selection, preserving table width. Persist only local UI selection, not sensitive query context across tenant changes.

### 29.2 Event grouping

Recommended hierarchy:
```text
Mission
└── Supervisor task
    ├── Repository analyst task
    │   ├── read_repository_metadata
    │   └── inspect_test_manifest
    ├── Test planner task
    │   └── propose_test_profile
    ├── Workflo execution task
    │   ├── create_branch
    │   ├── write_regression_test
    │   ├── apply_patch
    │   └── run_test_profile
    ├── Action planner task
    │   └── propose_registered_action
    └── Evidence explanation task
        └── render_verified_summary
```

The list above is an illustrative fixture tree, not a statement that each mission must run those exact agents/tools. Only actually recorded events appear.

### 29.3 Full audit export

Trace export includes trace event IDs, mission correlation, agent/task identity, tool names/versions, permission outcomes, structured digests, timestamps, retry lineage and evidence refs. Raw prompts or raw response bodies are excluded by default. A restricted diagnostic export, if later introduced, needs a separate redaction profile and explicit approval.

## 30. Evidence Explorer — tree/inspector visual behaviour

### 30.1 Main composition

At 1440 px:
- Header: Evidence, scope, search, `Request export`.
- Left 32%: mission tree with expandable evidence branches.
- Centre 68%: selected evidence summary, signature/verifier banner and typed metadata.
- Optional bottom section: related chain/parent/child evidence.

A selected mission tree root shows aggregate evidence checks but does not claim completeness from item count. Required evidence rules are versioned and shown.

### 30.2 Evidence badges and states

Use small status labels only for meaningful integrity states. Distinguish verified, invalid, untrusted, expired, revoked, missing, not yet verified, runner-reported and human-reported demo. `Verified` must always include the verifier and checked timestamp somewhere in the inspector.

### 30.3 Mission evidence completeness matrix

Alongside the tree, a compact matrix may show required evidence classes by workflow stage:
- Workflo source/plan/execution/QA/runtime/attestation.
- Deployment artifact/environment receipt.
- Handrail proposal/policy/preview/approval/action/target ledger/readback.
- Workflo postcheck.
- Nexus final adjudication.

Each cell links to the tree item or displays `Required but missing`. Do not use an overall percentage as a proxy for trust.

## 31. Other first-class pages — complete pilot design

### 31.1 Projects & Repositories

**Purpose:** bind one Nexus project to source repositories, Workflo project/workspace and supported target environments without conflating engine identifiers.

Page list columns: project name, repository, default branch, linked environments, active missions, Workflo binding, setup status, last source-control verification.

Project detail sections:
- Overview: owner, created date, tags, health, active missions.
- Repository: provider/account/install, repo URL, default branch, allowed path profile, permissions granted, webhook status.
- Workflo mapping: Nexus project ID → Workflo org/workspace/project IDs; verification timestamp and state.
- Environment mappings: Nexus environment ID → Handrail tenant/environment and Workflo runtime profile.
- Policies: reference/link to authoritative Handrail policy and allowed action catalog; never edit policy here unless the owning API supports it.
- Mission history: scoped list.

Setup wizard stages: choose repo → validate source permissions → map Workflo project → map target environment → run read-only connectivity test → save mapping. No credentials or secret value shown. Ambiguous/deleted/disabled identity mapping blocks mission creation.

### 31.2 Environments

**Purpose:** make targets, trust tier, deployment proof and Edge state legible.

Environment list cards/rows display: name, type, trust tier, Workflo runtime profile, Handrail Edge connection, policy watermark, deployment source, kill-switch state and last verified check.

Environment detail page:
- Identity mapping and owning organization IDs (privileged view).
- Environment classification: local/demo/development/staging/production.
- Target system name and adapter/action contract versions.
- Edge heartbeat/last seen and connectivity freshness.
- Policy watermark and stale policy warning.
- Allowed action contracts and bounds, read-only by default.
- Current kill-switch state and last change event (authority-gated).
- Deployment proof sources and last artifact identity.
- Recent mission history and current reconciliation items.

Do not offer an arbitrary target connection test that performs a write. Test actions must be explicit read-only probes or registered synthetic actions.

### 31.3 Analytics

**Purpose:** explain measured platform and mission performance over time; not drive actions.

Layout:
- Header with time range and workspace/project/environment filters.
- Outcome trend: created, verified, failed, needs attention, reconciliation-required.
- Mission lead-time distribution with median/p95 and sample size.
- Workflo QA outcomes: verified vs runner-reported vs inconclusive; include runtime class.
- Handrail: approval turnaround, stale preview, apply outcome, reconciliation age, conditional compensation.
- Reliability: engine/Edge freshness history where historic coverage exists.
- Cost/usage: per engine, model route and project; link to ledger.
- Definitions drawer: formula, source event types, window, exclusions, freshness and completeness.

Charts must include no-data states and sample counts. No benchmark comparison unless data and methodology are established. Chart selections filter a detail table below; they do not mutate missions.

### 31.4 Integrations

**Purpose:** connect and inspect providers and execution boundaries.

Integrations index groups: source control, CI/build, artifact/deployment, Handrail Edge/target connection, model providers and notifications (later). Each tile shows provider name, account/installation, scoped projects, granted permissions, health, last verification and status. Avoid a speculative connector marketplace in the pilot.

Integration detail includes connected identity, granted vs requested scopes, webhook health, last event, event delivery failures, credential expiry metadata, reconnect, restrict scope, verify read-only handshake and revoke. Secret material is never fetched into UI.

### 31.5 Billing & Usage

**Purpose:** transparent usage accounting without making billing a permission or trust authority.

Page panels: billing configuration state; current usage period; Workflo compute/runtime meters; model/provider meters; Handrail proposal/action meters; evidence storage/export meters; usage ledger; budget alerts; invoice/payment panel only if real provider data exists.

Every ledger row exposes event source, meter, quantity/unit, period, mission correlation, source event ID and reconciliation state. Duplicate events are deduplicated server-side. If no payment provider configured, display `Billing not configured` and retain the usage ledger.

### 31.6 Audit Export

**Purpose:** produce scoped, integrity-checkable records for review.

Export request flow:
1. Choose mission set or filter/date scope.
2. Choose artifact classes (mission metadata, event journal, Workflo evidence, Handrail receipts, agent trace metadata).
3. Choose available redaction profile.
4. Review estimated item count and restricted data exclusions.
5. Submit export job.
6. Poll/subscribe for queued/building/verifying/ready/failed/expired.
7. Download manifest and bundle with digest, signer/verifier details.

Default export excludes secrets, raw prompt bodies, unrestricted source code and sensitive target row data. The requester and download event are audited.

### 31.7 Settings

Pilot Settings should be bounded and avoid duplicating provider-specific or engine-native administration. Groups:
- Profile and theme (Light/Dark/System).
- Workspace details and timezone.
- Membership/roles summary and invitations only if existing identity APIs support them.
- Security sessions and connected login identity.
- Notifications preferences.
- Data retention/export policy view.
- API/CLI device/session management only if supported by existing auth architecture.
- Audit and administrative activity.

Handrail policy configuration stays in Handrail's owning domain until a reviewed shared policy-management surface is designed. Workflo runner/sandbox settings remain Workflo-owned. Nexus shows and links their status but does not duplicate engine controls.

## 32. Interaction, status and component standards

### 32.1 Status presentation

A shared `StatusPill` is used for canonical states with label + icon + semantic color. State-to-color mapping is centralised. Unknown, stale, demo-reported and invalid are not green. Components must not create ad hoc labels that imply stronger truth than the canonical state.

### 32.2 Button hierarchy

- Primary: one major next step for the page, such as `Create mission` or `Request export`.
- Secondary: inspect, filter, copy, refresh, open timeline.
- Destructive: stop/cancel/compensate/revoke, with explicit confirm details.
- Human decision: Approve/Reject controls are prominent only in the exact contextual review panel after preconditions pass.
- Disabled: accompanied by a concise reason and accessible description.

### 32.3 Tables

All tables support readable headers, sort indicators, empty/loading states, keyboard row navigation, column semantics and consistent alignment. Identifiers use monospaced styling where useful. Status columns keep enough width for complete status text. Long descriptions wrap or expand; avoid hiding critical information in hover-only tooltips.

### 32.4 Drawers, dialogs and inspectors

- Use right-side inspector for workflow node, trace event and evidence details.
- Use modal dialogs only for high-consequence confirmation or short focused forms.
- Preserve parent page scroll/selection after close.
- Focus moves into dialog and returns to trigger on close.
- Dialog title describes the specific decision; body identifies exact resource/environment and consequences.

### 32.5 Toasts and notifications

Toasts communicate that a request was accepted or failed to enqueue; they do not claim asynchronous target completion. Final results are reflected in mission events. Persistent notifications deep-link to exact mission/node and do not carry sensitive target payloads.

## 33. Frontend data orchestration and event projection

### 33.1 Read models

Overview, Mission History, Workflow Canvas, Agent Trace and Evidence Tree should be read models assembled by Nexus API/projection services. The UI should not make N+1 calls to both engines for every card and row. Detail views can fetch engine-specific authoritative records through Nexus adapters with explicit ownership metadata.

### 33.2 Event freshness

Every projection response should expose `as_of`, `source_event_sequence` or equivalent cursor, `freshness`, and partial-source indicators. The app shows a visible stale banner if event projection has fallen behind its configured threshold. A stale read model must not authorize a write.

### 33.3 Optimistic updates

Permitted optimistic changes are limited to low-risk UI preferences (theme, collapsed navigation, filter chips). Never optimistically mark plan accepted, approval granted, action applied, target read back, compensation complete or mission verified.

### 33.4 API adapter error model

Normalise errors into:
- `authentication_required`.
- `permission_denied`.
- `scope_mismatch`.
- `validation_failed`.
- `conflict_stale`.
- `expired`.
- `rate_limited`.
- `dependency_unavailable`.
- `reconciliation_required`.
- `schema_incompatible`.
- `server_error`.

Show safe human text, stable error code and correlation ID. Do not leak stack traces or cross-tenant existence. A conflict/stale error should refresh the canonical state before presenting another action.

## 34. Frontend test strategy

### 34.1 Component tests

- StatusPill maps all canonical statuses and unknown values to safe labels.
- KPI card handles null, zero, stale, partial, sample size and denominator.
- Heatmap maps data count and outcomes separately and provides aria text.
- Mission table renders selected columns and preserves route/filter state.
- Canvas displays two lanes, edges, blockers, retries and real graph fixture order.
- Node inspector gates action controls from server-provided allowed commands; server still rechecks.
- Evidence tree distinguishes missing, invalid, unknown-key, revoked and verified items.
- Agent trace redaction is applied before rendering and never leaks hidden values.

### 34.2 Integration tests

- Overview aggregates reconcile with mission history API for the same scope/window.
- Selecting a heatmap day yields matching filtered mission count.
- KPI click-through preserves filters, date range and environment.
- Mission canvas node click opens the correct engine record/evidence.
- Pending approval from overview leads to exact proposal, not a stale/other proposal.
- Approval success is shown only after Handrail authoritative event.
- Target unknown outcome locks apply/retry until reconciliation.
- Evidence export job scope and manifest match selected filters.
- Tenant switch clears cached overview, mission, trace and evidence state.

### 34.3 Visual regression

Capture full-page and component screenshots for both themes at 1440/1280/1024 px with:
- Healthy platform + active missions.
- Needs-attention-heavy dashboard.
- No missions / no data.
- Stale Workflo or Handrail status.
- Mission canvas golden path.
- Mission canvas partial apply/reconciliation.
- Expired approval and stale preview.
- Full Agent Trace with long task tree.
- Evidence tree with valid/invalid/missing evidence.
- Empty/unconfigured billing and integration pages.

### 34.4 Security/UI adversarial cases

- Open a mission URL from another tenant; no data leakage.
- Switch environment while approval panel open; action target cannot silently change.
- Expire human session after preview; no automatic re-submit.
- Agent principal opens mission; no human approval/compensation controls.
- Modify client-side `allowedCommands`; server still rejects unauthorised command.
- Inject HTML/script-like ticket or tool text; safely render as text.
- Trace payload contains canary secret; redaction prevents it appearing in UI/export.
- Unknown backend status version; show safe compatibility state and disable action.
- Cached old mission state during API outage; no apply/approval action from stale data.

## 35. Design implementation sequence

This sequence is the frontend work order, not a replacement for the master 12-day system programme.

1. **D1 — Source and UI baseline:** select canonical frontend via ADR-NX-001; inspect routing, auth, theme, components, API clients, current app entry points and tests. Do not start a new dashboard.
2. **D2 — Design tokens and app shell:** dual theme, grouped sidebar, workspace context, global search/header, status semantics.
3. **D3 — Overview read model:** engine health strip, seven KPI cards, Needs Attention panel, active mission list.
4. **D4 — Mission history and heatmap:** server-backed filters, selected table fields, date-grouped mission rows and mission-outcome heatmap.
5. **D5 — Mission detail header and workflow canvas:** two engine lanes, node state/edge projection, node inspector and timeline fallback.
6. **D6 — Plan/code/deployment panels:** immutable plan revision, Workflo QA trust distinctions, deployment proof and gate explanation.
7. **D7 — Handrail repair and contextual approval:** per-proposal review, before/after, digest, expiry, human session and approval result.
8. **D8 — Evidence tree and Agent Trace:** full audit metadata, redacted inspectors, signature/verifier context and mission evidence tree.
9. **D9 — Projects/environments/integrations:** identity mapping and connection health surfaces.
10. **D10 — Analytics, Billing & Usage, Audit Export:** truthful empty/unconfigured states; event-backed metrics and exports.
11. **D11 — Security, accessibility and visual QA:** tenant isolation checks, stale-state lockout, role/session tests, keyboard, contrast and screenshots.
12. **D12 — Golden-path rehearsal and usability review:** run at least three clean synthetic mission walkthroughs and test with platform/DevOps reviewers; record blockers and deferred items.

If time slips, preserve all P0 safety and truthfulness requirements. Reduce visual embellishment, advanced analytics and provider-specific billing polish before cutting tenant isolation, approval binding, unknown-state handling, evidence verification or full mission traceability.

## 36. Final design decision register

| ID | Decision | State |
|---|---|---|
| NX-UI-001 | Overview is default home with needs-attention panel | Founder-selected |
| NX-UI-002 | Calendar intensity is mission volume; outcomes shown separately | Founder-selected |
| NX-UI-003 | Seven fixed KPI concepts appear on Overview | Founder-selected |
| NX-UI-004 | Mission history default fields are Mission, Repository, Environment, Engine Status, Final Status, Created, Agent | Founder-selected |
| NX-UI-005 | Mission Detail opens on workflow canvas | Founder-selected |
| NX-UI-006 | Workflo and Handrail are distinct connected lanes | Founder-selected |
| NX-UI-007 | Approvals are globally discoverable and contextually decided in Mission Detail | Founder-selected; Handrail remains authority |
| NX-UI-008 | Agent Trace is full audit, not chain-of-thought | Founder-selected + safety boundary |
| NX-UI-009 | Evidence Explorer is mission-centred tree with item inspector | Founder-selected |
| NX-UI-010 | Clean engineering visual direction | Founder-selected |
| NX-UI-011 | Dual light/dark themes, balanced density, persistent sidebar, desktop-only pilot | Founder-selected |
| NX-UI-012 | No canonical frontend repo consolidation until ADR-NX-001 | Pending engineering ADR |
| NX-UI-013 | Exact token palette/font/brand identity | Provisional; final brand system pending |
| NX-UI-014 | Mobile responsive qualification | Deferred beyond pilot |

## 37. Completion definition for the web redesign

The redesign is ready for implementation handoff when all of the following are true:
- The canonical frontend app and owning repository are named in ADR-NX-001.
- Page/route ownership is mapped onto existing auth and API conventions.
- Overview, Mission History and Mission Detail canvas have reviewed desktop compositions in both themes.
- The seven KPI definitions and selected table fields match the API read model.
- Workflow canvas nodes/edges come from a versioned server projection; no client-side state authority.
- Approval contextual/global flows preserve Handrail identity, digest, policy, expiry and separation-of-duties controls.
- Full audit Agent Trace and mission evidence tree have redaction/verifier contracts.
- Every selected module has defined loading, empty, error, unconfigured and access-denied states.
- Design has passed desktop viewport, keyboard, contrast, tenant-scope and stale-data review.
- All screen-specific P0 tickets have acceptance tests and owner/path mapping.

This is a design and implementation specification. It is not evidence that the redesigned frontend has already been implemented or deployed.
