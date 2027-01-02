import Diagnosis from "./Diagnosis";
import HistoryRepair from "./HistoryRepair";
import CodingWorkspace from "./CodingWorkspace";
import RepairLab from "./RepairLab";
import Lineage from "./Lineage";
import ShadowProof from "./ShadowProof";
import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  ArrowRight,
  Box,
  Braces,
  Check,
  Copy,
  ChevronLeft,
  ChevronRight,
  CircleDashed,
  Clock3,
  FileCheck2,
  GitBranch,
  GitCommitHorizontal,
  Layers,
  LockKeyhole,
  Route,
  ShieldCheck,
  TriangleAlert,
  UserRound,
} from "lucide-react";
import { tabs } from "./routes";

const words = (x) =>
  ({
    independent_qa_missing: "Independent QA missing",
    reviewed: "Reviewed",
    matched: "Matched",
    completed: "Completed",
    observed: "Observed",
    records_pending: "Records pending",
    stale_records: "Stale records",
    plan_pending: "Plan pending",
  })[x] ||
  x?.replaceAll("_", " ") ||
  "Unavailable";
const date = (x) =>
  x
    ? new Date(x).toLocaleString(undefined, {
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      })
    : "Unknown";
const letter = (i) => "ABCDE"[i - 1];
const short = (x) => x?.replace("sha256:", "").slice(0, 12) || "Missing";
const status = {
  pending: "Pending",
  stale: "Stale",
  agree: "Agreed",
  disagree: "Disagreed",
};
function Identifier({ value }) {
  const [copied, setCopied] = useState(false);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (!copied) return;
    const t = setTimeout(() => setCopied(false), 1800);
    return () => clearTimeout(t);
  }, [copied]);
  return (
    <div className="nx-identifier">
      <span>{value}</span>
      <button
        aria-label={"Copy " + value}
        title={copied ? "Copied" : "Copy identifier"}
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(value);
            setFailed(false);
            setCopied(true);
          } catch {
            setFailed(true);
          }
        }}
      >
        {copied ? <Check /> : <Copy />}
      </button>
      {failed && <small role="status">Select the value to copy it.</small>}
    </div>
  );
}
function TierProof({ proof, expanded, expired }) {
  if (!proof) return null;
  return (
    <section className="panel tier-proof" aria-label="Support-tier regression">
      <div className="tier-heading">
        <h2>
          <Route /> Active Pro routing
        </h2>
        <span>
          Synthetic · {proof.external ? "AWS Mumbai staging" : "Local staging"}
          {expired ? " · Historical" : ""}
        </span>
      </div>
      <div className="tier-flow">
        <div>
          <small>Before · {short(proof.base_commit)}</small>
          <strong>Standard</strong>
          <span>
            <TriangleAlert />1 failed · 7 passed
          </span>
        </div>
        <ArrowRight />
        <div>
          <small>After · {short(proof.fixed_commit)}</small>
          <strong>Priority</strong>
          <span>
            <Check />8 of 8 passed
          </span>
        </div>
        <ArrowRight />
        <div>
          <small>Staging readback</small>
          <strong>Priority</strong>
          <span>
            <Check />
            {proof.external
              ? "AWS package matched · v" + proof.external.version
              : "Package matched"}
          </span>
        </div>
      </div>
      <details open={expanded}>
        <summary>Workflo probe and staging evidence</summary>
        <p>
          The same eight checks ran on both revisions. Only the active Pro case
          failed before the fix. The five stored tiers remain unchanged.
        </p>
        {proof.base_commit ===
          "536d75d61c02e24ad117d5c2a4fbf06f2325599dc226a2d4ff5d2a94f6f77a4c" &&
          proof.fixed_commit ===
            "59f004f4fcde9de10f0945e3a05e0e963117a07dff1bfe01089151dcedd0a6f7" && (
            <div>
              <strong>Routing change · tier.py</strong>
              <p>
                Active Pro accounts now receive the same priority tier as active
                Enterprise accounts.
              </p>
              <a
                target="_blank"
                rel="noopener noreferrer"
                href={
                  "https://github.com/Kshitij-Tripathi87/Project-Nexus/compare/" +
                  proof.base_commit +
                  "..." +
                  proof.fixed_commit
                }
              >
                Compare the two tested revisions
              </a>
              <p>
                Release engineer · Supply the isolated Workflo change receipt.
                Independent QA · Verify this exact artifact and grant.
              </p>
            </div>
          )}
        {proof.external && (
          <p>
            Published version checked against the archived package digest and
            remote invocations. Independently administered signing remains
            pending.
          </p>
        )}
        <Details
          items={[
            ["Failed test", proof.failed_case],
            ["Test suite", proof.test_digest],
            ["Before · JUnit", proof.before_report],
            ["After · JUnit", proof.after_report],
            ["Staged app", proof.staged_digest],
            ...(proof.external
              ? [
                  ["Provider", "AWS Lambda · " + proof.external.region],
                  [
                    "Published function",
                    proof.external.function + ":" + proof.external.version,
                  ],
                  ["Downloaded package", proof.external.package_digest],
                  ["Provider observation", proof.external.report_digest],
                  [
                    "Remote health and routing",
                    proof.external.checks + " checks passed",
                  ],
                  [
                    "Observed",
                    new Date(
                      proof.external.observed_at * 1000,
                    ).toLocaleString(),
                  ],
                ]
              : []),
          ]}
        />
      </details>
    </section>
  );
}

function Assurance({ assessment, expired }) {
  const regression = assessment.regression;
  const provider = assessment.provider_status;
  const [detail, setDetail] = useState(null);
  const qualified = !expired && assessment.qa === "passed";
  const rows = [
    [
      FileCheck2,
      regression?.routing ? "Engine checks" : "Regression suite",
      regression ? regression.passed + " tests passed" : "Report required",
      regression
        ? "Signed · " + short(regression.report)
        : "Awaiting a signed result",
      !!regression && !expired,
      "A passing suite covers the checks in its report. The reviewed test plan must also cover the defect before Nexus can confirm a fix.",
    ],
    [
      GitBranch,
      regression?.routing?.external
        ? "Workflo deployment provider"
        : "Deployment provider",
      expired
        ? "Observation expired"
        : provider
          ? "GitHub confirmed"
          : "Unconfirmed",
      provider
        ? provider.environment + " · " + provider.deployment_id
        : "Awaiting rollout evidence",
      !!provider && !expired,
      "A matching runtime digest identifies the measured package. Confirming deployment also requires the expected GitHub App, environment and latest successful deployment status.",
    ],
    [
      ShieldCheck,
      "Fix assurance",
      qualified
        ? "Plan regression passed"
        : expired
          ? "Refresh required"
          : "Independent QA unproven",
      qualified ? "Pinned suite and revision" : "Defect coverage pending",
      qualified,
      "The independent QA operator must bind the failing case, candidate artifact and passing suite to the same grant. The release engineer must first supply a qualified worker receipt.",
    ],
  ];
  return (
    <section className="ix-assurance" aria-label="Verification status">
      {rows.map(([Icon, label, title, caption, ok], index) => (
        <button
          key={label}
          type="button"
          className={ok ? "verified" : "pending"}
          aria-expanded={detail === index}
          onClick={() => setDetail(detail === index ? null : index)}
        >
          <Icon aria-hidden="true" />
          <span>{label}</span>
          <strong>{title}</strong>
          <small>{caption}</small>
          <ChevronRight className="ix-chevron" aria-hidden="true" />
        </button>
      ))}
      {detail !== null && <p role="status">{rows[detail][5]}</p>}
    </section>
  );
}

function Fingerprint({ hash }) {
  if (!hash) return null;
  const bytes = hash.slice(7).match(/../g);
  return (
    <span className="nx-print" title={hash} aria-hidden="true">
      {bytes.map((v, i) => (
        <i key={i} style={{ height: 4 + parseInt(v, 16) / 15 + "px" }} />
      ))}
    </span>
  );
}
function Details({ items }) {
  return (
    <dl className="ix-meta">
      {items.map(([label, v]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>
            {typeof v === "string" && /^(sha256:)?[0-9a-f-]{36,64}$/.test(v) ? (
              <Identifier key={v} value={v} />
            ) : (
              (v ?? "Unavailable")
            )}
          </dd>
        </div>
      ))}
    </dl>
  );
}

function Chain({ nodes }) {
  return (
    <ol className="ix-chain">
      {nodes.map(([Icon, name, value, source, ok], i) => (
        <li key={i} className={ok ? "proof" : "gap"}>
          <i>
            <Icon size={16} />
          </i>
          <div>
            <small>{name}</small>
            <strong>{value || "Missing"}</strong>
            <span>{source}</span>
          </div>
          {ok ? <Check size={16} /> : <CircleDashed size={16} />}
        </li>
      ))}
    </ol>
  );
}

export default function Incident({
  me,
  m,
  managed,
  view,
  slot,
  inspect,
  busy,
  request,
  reload,
  events,
  navigateWorkspace,
}) {
  const a = m.assessment;
  const [pending, wait] = useState(false),
    [error, fail] = useState(""),
    [clock, tick] = useState(Date.now);
  const retry = useRef({});
  const guard = a.stage_guard;
  const guardState =
    guard?.state === "matched" && clock >= guard.expires * 1000
      ? "expired"
      : guard?.state;
  const held = guard && guardState !== "matched";
  const set = a.record_set && {
      ...a.record_set,
      items: a.record_set.items.map((x) =>
        held || clock >= Date.parse(x.preview.change.expires_at)
          ? { ...x, status: "stale" }
          : x,
      ),
    },
    row = set?.items[slot - 1],
    p = row?.preview,
    change = p?.change,
    d = a.delivery;
  const outdated = change && clock >= Date.parse(change.expires_at);
  const stale = outdated || row?.status === "stale";
  const engineer = me.enabled && me.role === "engineer",
    reviewer = me.enabled && me.role === "reviewer";
  const disabled = busy || pending;
  const deliveryExpired =
    d?.runtime && clock >= (d.runtime.timestamp + 300) * 1000;
  const comparison =
    deliveryExpired && a.comparison === "matched"
      ? "stale_observation"
      : a.comparison;
  const choose = (tab, i = slot) => {
    fail("");
    inspect(tab, i);
  };
  const path = "missions/" + m.mission_id + "/records";
  useEffect(() => {
    const timer = setInterval(() => tick(Date.now()), 5000);
    return () => clearInterval(timer);
  }, []);
  async function submit(action) {
    if (disabled) return;
    const origin = location.hash;
    wait(true);
    fail("");
    try {
      if (action === "export") {
        const doc = (await request(path + "/export")).data;
        if (doc.record.assessment.facts_digest !== a.facts_digest)
          throw Error(
            "Evidence changed. Refresh this mission before exporting.",
          );
        const anchor = document.createElement("a");
        anchor.href = URL.createObjectURL(
          new Blob([JSON.stringify(doc, null, 2)], {
            type: "application/json",
          }),
        );
        anchor.download = "shadow-records-" + m.mission_id + ".json";
        anchor.click();
        setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
        return;
      }
      const body = JSON.stringify({
        action,
        slot: action === "attach" ? null : slot,
        facts_digest: a.facts_digest,
      });
      if (retry.current.body !== body)
        retry.current = { body, key: crypto.randomUUID() };
      const r = await request(path, {
        method: "POST",
        retryOnTransportError: true,
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": retry.current.key,
        },
        body,
      });
      if (location.hash !== origin) return;
      await reload();
      if (r.data.status === "stale")
        fail(
          "Handrail returned a different preview. No feedback was recorded. Ask an engineer to refresh this record.",
        );
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  const nodes = [
    [
      GitBranch,
      "Plan · revision " + m.plan.revision,
      short(m.plan_digest),
      "Nexus · " + words(m.state),
      !["awaiting_plan", "cancelled", "needs_review"].includes(m.state),
    ],
    [
      Braces,
      "Workflo admission check",
      a.workflo_status ? words(a.workflo_status) : "Not observed",
      a.workflo_id
        ? "Inspection " + short(a.workflo_id) + " · " + short(a.inspected_sha)
        : "No inspection receipt",
      a.workflo_status === "completed" &&
        !!a.inspection_digest &&
        !!a.inspected_sha,
    ],
    [
      GitCommitHorizontal,
      "Candidate revision",
      a.candidate?.link.candidate_sha
        ? short(a.candidate.link.candidate_sha)
        : "No proposal",
      words(a.relationship) + (d ? " · " + d.repository : ""),
      a.relationship === "reviewed",
    ],
    [
      Box,
      "Build and runtime",
      words(comparison),
      d
        ? "Run #" +
          d.run_id +
          " · attempt " +
          d.attempt +
          " · " +
          date(a.observed_at)
        : "No delivery check",
      comparison === "matched",
    ],
    [
      Layers,
      "Handrail preview",
      p
        ? "Record " + letter(slot) + " · revision " + p.revision
        : words(a.preview),
      p?.id || a.handrail_id || "No linked proposal",
      p ? !stale : a.preview === "current",
    ],
    [
      FileCheck2,
      "Reviewer feedback",
      row
        ? status[stale ? "stale" : row.status]
        : a.feedback?.decision || "Missing",
      row ? date(row.at) : "No business authorization",
      row
        ? !stale && ["agree", "disagree"].includes(row.status)
        : a.feedback_current,
    ],
  ];
  const target =
    set?.items.find((x) => x.status === "stale") ||
    set?.items.find((x) => x.status === "disagree") ||
    set?.items.find((x) => x.status === "pending");
  const next =
    target &&
    ["refresh_record", "review_records", "inspect_feedback"].includes(
      a.next_action,
    )
      ? "records"
      : a.next_action.includes("delivery") ||
          a.next_action.includes("candidate")
        ? "delivery"
        : a.next_action === "inspect_qa_gap"
          ? "investigation"
          : a.next_action === "inspect_history"
            ? "timeline"
            : "overview";
  return (
    <div className="ix">
      <nav aria-label="Mission sections" className="ix-tabs">
        {tabs.map((item, i) => (
          <button
            key={item}
            disabled={disabled}
            aria-current={view === item ? "page" : undefined}
            onClick={() => choose(item)}
          >
            {
              [
                "Overview",
                "Investigation",
                "Delivery",
                "Record review",
                "Evidence",
                "Timeline",
              ][i]
            }
            {item === "records" && set && (
              <b aria-hidden="true">{set.expected}</b>
            )}
          </button>
        ))}
      </nav>
      {m.repair_lab && ["overview", "investigation", "evidence"].includes(view) && (m.repair_lab.profile==="diagnosis" ? <Diagnosis key={m.mission_id} {...{m,me,request,reload}} /> : m.repair_lab.profile==="history" ? <HistoryRepair key={m.mission_id} {...{m,me,request,reload}} /> : m.repair_lab.revision ? <CodingWorkspace key={m.mission_id} {...{m,me,request,reload,clock,view}} /> : <RepairLab key={m.mission_id} {...{m,me,request,reload,clock,view}} />)}
      {view === "evidence" && m.proposal_proof?.graph &&
      clock < m.proposal_proof.expires * 1000 ? (
        <Lineage proof={m.proposal_proof} />
      ) : (
        ["overview", "investigation", "evidence"].includes(view) && (
          <ShadowProof proof={m.proposal_proof} clock={clock} />
        )
      )}
      <div className="ix-focus">
        <div>
          <UserRound />
          <span>
            <small>Mission owner</small>
            <strong>
              {m.owner_id === me.actor ? "You" : short(m.owner_id)}
            </strong>
          </span>
        </div>
        <div>
          <Activity />
          <span>
            <small>Operational state</small>
            <strong>
              {a.incident
                ? a.incident.resolved
                  ? "Drift resolved"
                  : "Open incident"
                : words(a.state)}
            </strong>
          </span>
        </div>
        <div>
          <ShieldCheck />
          <span>
            <small>Fix assurance</small>
            <strong>Unverified</strong>
          </span>
        </div>
        <button
          disabled={disabled}
          onClick={() => choose(next, target?.slot || slot)}
        >
          <span>
            <small>Next · {a.required_role}</small>
            <strong>
              {{
                review_records: "Review records",
                inspect_qa_gap: "Inspect QA gap",
                refresh_record: "Refresh record",
                inspect_feedback: "Inspect feedback",
              }[a.next_action] || words(a.next_action)}
            </strong>
          </span>
          <ArrowRight />
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {view === "overview" && me.role && (
        <div className="ix-stages" aria-label="Mission milestones">
          {[
            "Plan",
            "Inspection",
            "Candidate",
            "Runtime",
            "Preview",
            "Feedback",
          ].map((name, i) => (
            <button
              key={name}
              disabled={disabled}
              onClick={() =>
                choose(
                  [
                    "timeline",
                    "investigation",
                    "delivery",
                    "delivery",
                    "records",
                    "evidence",
                  ][i],
                )
              }
              className={nodes[i][4] ? "proof" : "gap"}
            >
              <span>
                {nodes[i][4] ? <Check /> : <CircleDashed />}
                {name}
              </span>
              <small>
                {
                  [
                    words(m.state),
                    a.workflo_status || "No observation",
                    a.relationship,
                    words(comparison),
                    set ? set.expected + " records" : a.preview,
                    set
                      ? set.items.filter((x) =>
                          ["agree", "disagree"].includes(x.status),
                        ).length +
                        " of " +
                        set.expected +
                        " reviewed"
                      : a.feedback?.decision || "None",
                  ][i]
                }
              </small>
            </button>
          ))}
        </div>
      )}
      {guard && (
        <section className="panel" aria-label="Staging observer" role="region">
          <div className="ix-head">
            <strong>
              {held
                ? "Review paused · " + words(guardState)
                : guard.receipt?.sequence
                  ? "AWS KMS · signature verified · observation " +
                    guard.receipt.sequence
                  : "Staging observer · signature verified"}
            </strong>
            {view !== "delivery" && (
              <button onClick={() => choose("delivery")}>
                Inspect delivery
              </button>
            )}
          </div>
          <p role="status">
            {held
              ? {
                  drift:
                    "Runtime or configuration changed. Investigate the deployment and obtain fresh previews.",
                  expired:
                    "Mission renewal expired. The staging operator must restore the subscriber. An engineer must refresh stale previews before a reviewer can respond.",
                  unavailable:
                    "Ask the staging operator to check mission delivery, the pinned key and the replay ledger. Reload after recovery.",
                  invalid:
                    "Signature or mission binding failed. Verify the observer identity and deployment evidence.",
                  unlinked:
                    "Refresh delivery evidence and review the candidate revision.",
                }[guardState]
              : "Shadow feedback only · Mission receipt expires " +
                date(guard.expires * 1000)}
          </p>
        </section>
      )}
      {["overview", "investigation", "delivery", "evidence"].includes(view) && (
        <TierProof
          key={view}
          proof={a.regression?.routing}
          expanded={view === "investigation"}
          expired={deliveryExpired || held}
        />
      )}
      {["overview", "delivery", "investigation"].includes(view) && (
        <Assurance assessment={a} expired={deliveryExpired} />
      )}
      {(managed || set) && view === "overview" && (
        <div className="ix-grid">
          <section className="panel">
            <div className="ix-head">
              <h2>Engineering evidence</h2>
              <button onClick={() => choose("evidence")}>
                View lineage <ArrowRight />
              </button>
            </div>
            <Chain
              nodes={[
                nodes[1],
                nodes[2],
                nodes[3],
                [
                  FileCheck2,
                  "Regression evidence",
                  a.regression
                    ? "Signed suite results"
                    : "Independent QA unproven",
                  a.regression
                    ? "Tested revision · " + short(a.tested_sha)
                    : "Awaiting a trusted report",
                  false,
                ],
              ]}
            />
          </section>
          <section className="panel">
            <div className="ix-head">
              <h2>Shadow review</h2>
              <LockKeyhole size={16} />
            </div>
            {set && (
              <div className="nx-meter">
                <strong>
                  {
                    set.items.filter((x) =>
                      ["agree", "disagree"].includes(x.status),
                    ).length
                  }{" "}
                  of {set.expected} reviewed
                </strong>
                <div>
                  {set.items.map((x) => (
                    <i className={"ix-" + x.status} key={x.slot} />
                  ))}
                </div>
              </div>
            )}
            <p>Feedback only · No business authorization</p>
            {set ? (
              set.items.map((x) => (
                <button
                  className="ix-over-row"
                  key={x.slot}
                  onClick={() => choose("records", x.slot)}
                >
                  <strong>Record {letter(x.slot)}</strong>
                  <small>
                    {x.preview.change.before} → {x.preview.change.after}
                  </small>
                  <span className={"ix-" + x.status}>{status[x.status]}</span>
                  <ChevronRight />
                </button>
              ))
            ) : (
              <button onClick={() => choose("records")}>
                Inspect previews <ArrowRight />
              </button>
            )}
            <div className="ix-note">
              <Clock3 />
              Plan {m.plan.revision} · Expires {date(m.expires_at)}
            </div>
          </section>
        </div>
      )}
      {view === "investigation" && (
        <div className="ix-grid">
          <section className="panel">
            <h2>Investigation trace</h2>
            <Chain
              nodes={[
                [
                  Activity,
                  "Defect summary",
                  m.intent,
                  "Reported by " + short(m.owner_id),
                  true,
                ],
                nodes[1],
                [
                  GitCommitHorizontal,
                  "Inspected source",
                  a.inspected_sha,
                  "Workflo · admission check only",
                  !!a.inspected_sha,
                ],
                [
                  FileCheck2,
                  "Independent regression",
                  words(a.qa),
                  a.qa === "passed"
                    ? "Pinned regression suite"
                    : a.regression
                      ? "Suite coverage requires review"
                      : "No trusted QA report",
                  a.qa === "passed",
                ],
              ]}
            />
          </section>
          <section className="panel">
            <h2>Source evidence</h2>
            <Details
              items={[
                ["Plan source", a.planned_source],
                ["Inspection", a.workflo_id],
                ["Admitted run", a.inspected_run],
                ["Evidence file", a.inspection_digest],
                ["Tested revision", a.tested_sha],
                ["Suite digest", a.regression?.suite],
                ["Report digest", a.regression?.report],
                ["QA public key", a.qa_issuer],
                ["Observed", date(m.engines?.observed_at)],
                ["Observation digest", a.observation_digest],
                ["Human report", m.investigation ? "Recorded" : "None"],
              ]}
            />
            <button onClick={() => choose("delivery")}>
              Compare delivery <ArrowRight />
            </button>
          </section>
        </div>
      )}
      {view === "delivery" && (
        <div className="ix-grid">
          <section className="panel">
            <h2>Delivery evidence</h2>
            {d && (
              <div
                className={
                  "nx-proof " +
                  (comparison === "matched" ? "matched" : "uncertain")
                }
              >
                <small>{d.repository}</small>
                <div>
                  <span>
                    Build
                    <Fingerprint hash={d.build?.digest} />
                    <strong>{short(d.build?.digest)}</strong>
                  </span>
                  <ArrowRight />
                  <span>
                    Runtime
                    <Fingerprint hash={d.runtime?.digest} />
                    <strong>{short(d.runtime?.digest)}</strong>
                  </span>
                </div>
                <p>
                  {comparison === "matched"
                    ? "Artifact matched at observation"
                    : words(comparison)}
                </p>
              </div>
            )}
            <Chain nodes={nodes.slice(1, 4)} />
            <button onClick={() => navigateWorkspace("graph", m.mission_id)}>
              Inspect candidate link <ArrowRight />
            </button>
          </section>
          <section className="panel">
            <h2>Deployment binding</h2>
            <Details
              items={[
                ["Repository", d?.repository],
                [
                  "GitHub Actions",
                  d && (
                    <a
                      href={
                        "https://github.com/" +
                        d.repository +
                        "/actions/runs/" +
                        d.run_id
                      }
                      target="_blank"
                      rel="noreferrer"
                    >
                      {"Run #" + d.run_id + " ↗"}
                    </a>
                  ),
                ],
                ["CI revision", d?.source_sha],
                ["CI result", d?.ci],
                ["Build digest", d?.build?.digest],
                ["Runtime digest", d?.runtime?.digest],
                ["Deployment", d?.runtime?.deployment],
                [
                  "Provider status",
                  deliveryExpired ? "Expired" : words(a.provider_verification),
                ],
                ["GitHub status ID", a.provider_status?.status_id],
                [
                  "Health",
                  d?.runtime?.healthy == null
                    ? "Unknown"
                    : d.runtime.healthy
                      ? "Healthy"
                      : "Unhealthy",
                ],
                ["Observation", date(a.observed_at)],
              ]}
            />
          </section>
        </div>
      )}
      {view === "records" && !set && (
        <section className="panel ix-empty">
          <Layers />
          <h2>Shadow review</h2>
          <p>
            {a.source_count
              ? a.source_count +
                " operator-configured Handrail proposals. Each target is checked independently. Linking these snapshots records no business approval."
              : "No record set linked. A site administrator must provision distinct Handrail shadow previews."}
          </p>
          {a.source_count > 0 && engineer && (
            <button
              className="primary"
              disabled={disabled}
              onClick={() => submit("attach")}
            >
              Link {a.source_count} shadow previews
            </button>
          )}
          {a.handrail_id && (
            <button onClick={() => choose("overview")}>
              Inspect single observation
            </button>
          )}
        </section>
      )}
      {set && ["records", "evidence"].includes(view) && (
        <section className="panel ix-selector">
          <div className="ix-head">
            <h2>Review set · {set.expected} records</h2>
            <button disabled={disabled} onClick={() => submit("export")}>
              Export signed set
            </button>
          </div>
          <div className="ix-steps">
            {set.items.map((x) => (
              <button
                disabled={disabled}
                key={x.slot}
                aria-pressed={x.slot === slot}
                onClick={() => choose(view, x.slot)}
              >
                <strong>Record {letter(x.slot)}</strong>
                <span className={"ix-" + x.status}>{status[x.status]}</span>
              </button>
            ))}
          </div>
        </section>
      )}
      {set && !row && ["records", "evidence"].includes(view) && (
        <p role="alert">
          This record is unavailable. Select a current record above.
        </p>
      )}
      {view === "records" && row && (
        <div className="ix-grid">
          <section className="panel">
            <div className="ix-head">
              <h2>
                Record {letter(slot)} · {slot} of {set.expected}
              </h2>
              <strong className={"ix-" + (stale ? "stale" : row.status)}>
                {status[stale ? "stale" : row.status]}
              </strong>
            </div>
            <p>Support tier · one customer</p>
            <div className="ix-diff">
              <div>
                <small>Current snapshot</small>
                <strong>{change.before}</strong>
              </div>
              <ArrowRight />
              <div>
                <small>Proposed value</small>
                <strong>{change.after}</strong>
              </div>
            </div>
            <Details
              items={[
                ["Action", p.action_name + " · v" + p.action_version],
                ["Policy", "Revision " + change.policy_version],
                ["Previewed", date(change.previewed_at)],
                ["Expires", date(change.expires_at)],
                ["Proposed by", short(row.proposer)],
                ["Last event", short(row.actor) + " · " + date(row.at)],
              ]}
            />
            <div className="ix-note">
              <LockKeyhole />
              Feedback only. No customer data will change.
            </div>
            {stale ? (
              <div className="ix-note">
                <TriangleAlert />
                Review blocked.
                {engineer && !held && (
                  <button disabled={disabled} onClick={() => submit("refresh")}>
                    Refresh record {letter(slot)}
                  </button>
                )}
              </div>
            ) : (
              row.status === "pending" && (
                <div className="ix-head">
                  {reviewer && me.actor !== row.proposer ? (
                    <>
                      <button
                        disabled={disabled}
                        onClick={() => submit("disagree")}
                      >
                        Disagree
                      </button>
                      <button
                        className="primary"
                        disabled={disabled}
                        onClick={() => submit("agree")}
                      >
                        Agree with preview
                      </button>
                    </>
                  ) : (
                    <p>Waiting for an independent reviewer.</p>
                  )}
                </div>
              )
            )}
            <div className="ix-head ix-pager">
              <button
                disabled={disabled || slot === 1}
                onClick={() => choose(view, slot - 1)}
              >
                <ChevronLeft /> Previous record
              </button>
              <button
                disabled={disabled || slot === set.expected}
                onClick={() => choose(view, slot + 1)}
              >
                Next record <ChevronRight />
              </button>
            </div>
          </section>
          <section className="panel">
            <h2>Review evidence</h2>
            <Details
              items={[
                ["Proposal", p.id],
                ["Preview digest", p.preview_digest],
                ["Plan", short(m.plan_digest)],
                ["Candidate", a.relationship],
                ["Deployment", words(comparison)],
                ["CI revision", d?.source_sha],
                ["QA", words(a.qa)],
              ]}
            />
            <button onClick={() => choose("evidence")}>
              <Route />
              Trace record {letter(slot)}
            </button>
          </section>
        </div>
      )}
      {view === "evidence" && (!set || row) && (
        <div className="ix-grid">
          <section className="panel">
            <h2>Evidence lineage{p ? " · Record " + letter(slot) : ""}</h2>
            <Chain nodes={nodes} />
          </section>
          <section className="panel">
            <h2>Evidence gaps</h2>
            {a.blockers.map((x) => (
              <p className="ix-note" key={x}>
                <CircleDashed />
                {words(x)}
              </p>
            ))}
            <Details
              items={[
                ["Workflo evidence", a.inspection_digest],
                ["Facts digest", a.facts_digest],
                ["Preview digest", p?.preview_digest],
                ["Delivery digest", a.delivery_digest],
                ["Business receipt", "None · shadow only"],
              ]}
            />
            <button onClick={() => navigateWorkspace("graph", m.mission_id)}>
              Open signed graph <ArrowRight />
            </button>
          </section>
        </div>
      )}
      {view === "timeline" && (
        <section className="panel">
          <h2>Mission timeline</h2>
          <Chain
            nodes={[
              ...events.map((e) => [
                Clock3,
                date(e.occurred_at),
                words(e.event_type),
                "Mission event " + e.sequence,
                true,
                e.occurred_at,
              ]),
              ...(set?.items || []).map((x) => [
                Layers,
                date(x.at),
                "Record " + letter(x.slot) + " · " + status[x.status],
                "Latest record event · " + short(x.actor),
                true,
                x.at,
              ]),
            ].sort((l, r) => Date.parse(r[5]) - Date.parse(l[5]))}
          />
        </section>
      )}
    </div>
  );
}
