import React, { useState, useEffect } from "react";
import {
  RefreshCw,
  Layers,
  FileCheck2,
  ShieldCheck,
  Search,
  ChevronRight,
  ArrowRight,
  Download,
  LockKeyhole,
  ArrowLeft,
  History,
  CheckCircle2,
  CircleDashed,
  ShieldX,
  GitBranch,
  KeyRound,
} from "lucide-react";
import { Badge, Field, Modal } from "./governance";
import "./assurance.css";

const headings = {
  approvals: [
    "Approval inbox",
    "Inspect proposed changes and observer runs. Feedback never authorizes execution.",
  ],
  evidence: [
    "Evidence intelligence",
    "Trace a recorded observation to its policy, registration and grant.",
  ],
  activity: [
    "Governance audit",
    "Inspect mission events, access decisions, grants and reviewer feedback.",
  ],
};
const date = (x) =>
  new Date(x).toLocaleString("en-GB", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
const words = (x) => x.replaceAll("_", " ");
const names = {
  linked: "Linked observation",
  missing: "Status unavailable",
  blocked: "Read denied",
  historical: "Historical run",
};
const save = (doc, id) => {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(doc, null, 2)], { type: "application/json" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "nexus-evidence-" + id + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
};
function Evidence({ item, navigate }) {
  const {
    record: { run: r, policy: p, grant: g, registration: a },
    finding,
  } = item;
  const rows = [
    [GitBranch, a.name + " · r" + a.revision, "Registration · v" + a.version],
    [
      ShieldCheck,
      p.name + " · v" + p.version,
      "Policy · " + p.capabilities.length + " permitted reads",
    ],
  ];
  if (g)
    rows.push([
      KeyRound,
      "Grant consumed",
      date(g.closed_at) + " · " + g.id.slice(0, 8),
    ]);
  rows.push([
    finding === "linked"
      ? CheckCircle2
      : finding === "blocked"
        ? ShieldX
        : CircleDashed,
    names[finding],
    words(r.trace[0]?.value || r.decision),
  ]);
  return (
    <>
      <div className="gv-block">
        <h3>{r.capability}</h3>
        <ol className="p3-path">
          {rows.map(([Icon, label, text]) => (
            <li key={label}>
              <i>
                <Icon size={16} />
              </i>
              <div>
                <strong>{label}</strong>
                <small>{text}</small>
              </div>
            </li>
          ))}
        </ol>
      </div>
      <div className="gv-block">
        <h2>Evidence lineage</h2>
        <Field label="Mission">{r.mission_id}</Field>
        <Field label="Run">{r.id}</Field>
        <Field label="Requested by">{r.actor}</Field>
        {r.plan_digest && <Field label="Plan digest">{r.plan_digest}</Field>}
        <Field label="Record digest">{item.record_digest}</Field>
        <div className="gv-actions">
          {g && <button onClick={()=>navigate("graph",r.mission_id)}>Incident graph <ArrowRight size={14}/></button>}
          <button onClick={() => navigate("agent-trace", r.id)}>
            Agent trace <ArrowRight size={14} />
          </button>
          {g && (
            <button onClick={() => navigate("execution-grants", g.id)}>
              Inspect grant
            </button>
          )}
        </div>
      </div>
    </>
  );
}
function Preview({ item }) {
  const p = item.engines.handrail,
    c = p.change,
    i = item.investigation;
  return (
    <>
      <div className="gv-block">
        <h3>
          {p.action_name} · v{p.action_version}
        </h3>
        <Field label="Proposal">
          {p.id} · r{p.revision}
        </Field>
        <Field label="Customer">{item.review_target || "Restricted"}</Field>
        {c && (
          <>
            <div className="p4-change">
              <div>
                <small>Before</small>
                {c.before}
              </div>
              <ArrowRight size={16} />
              <div>
                <small>Proposed</small>
                {c.after}
              </div>
            </div>
            <Field label="Expires">{date(c.expires_at)}</Field>
          </>
        )}
        <Field label="Preview digest">{p.preview_digest || "Missing"}</Field>
      </div>
      <div className="gv-block">
        <h2>Source and deployment</h2>
        <Field label="Workflo">{item.engines.workflo.status}</Field>
        {i ? (
          <>
            <Field label="Source SHA">{i.source_sha}</Field>
            <Field label="CI">{i.ci_result}</Field>
            <Field label="Build">{i.artifact_digest || "Missing"}</Field>
            <Field label="Runtime">{i.runtime_digest || "Missing"}</Field>
            <Field label="Health">{i.health}</Field>
            <small>Human attestation only</small>
          </>
        ) : (
          <small>No source or deployment evidence linked.</small>
        )}
        <Field label="Deployment">
          <Badge value="unverified" />
        </Field>
      </div>
    </>
  );
}
export default function Assurance({ request, page, me, anchor, navigate }) {
  const inbox = page === "approvals",
    audit = page === "activity";
  const [title, subtitle] = headings[page];
  const [kind, tab] = useState(inbox && !anchor ? "previews" : "runs"),
    [data, set] = useState(null),
    [selected, pick] = useState(anchor),
    [q, search] = useState(""),
    [filter, scope] = useState(""),
    [detail, show] = useState(null),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [choice, confirm] = useState(""),
    [notice, say] = useState(""),
    [refresh, reload] = useState(0),
    [now, tick] = useState(Date.now);
  const preview = inbox && kind === "previews";
  useEffect(() => {
    if (!preview) return;
    const t = setInterval(() => tick(Date.now()), 1000);
    return () => clearInterval(t);
  }, [preview]);
  useEffect(() => {
    let live = true;
    async function load() {
      const get = async (p) => (await request(p)).data;
      const [runs, previews, events, sets] = await Promise.all([
        audit ? [] : get("evidence"),
        inbox ? get("approval-inbox") : [],
        audit ? get("governance-audit") : [],
        inbox ? get("record-inbox") : [],
      ]);
      if (anchor && !audit && !inbox && !runs.some((x) => x.id === anchor)) {
        const item = await get("evidence/" + anchor);
        runs.unshift({ ...item.record.run, review: item.review?.decision });
      }
      if (live) set({ runs, previews, events, sets });
    }
    set(null);
    show(null);
    fail("");
    load().catch((e) => {
      if (live) fail(e.message);
    });
    return () => {
      live = false;
    };
  }, [refresh]);
  const rows = (data?.[audit ? "events" : kind] || []).filter(
    (x) =>
      (!filter ||
        (audit
          ? x.kind === filter
          : filter === "reviewed"
            ? !!x.review
            : !x.review)) &&
      [
        x.id,
        x.subject,
        x.kind,
        x.capability,
        x.name,
        x.mission_id,
        x.action,
        x.intent,
        x.actor,
        x.outcome,
        x.review,
        x.status,
      ]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
  const index = Math.max(
      0,
      rows.findIndex((x) => x.id === selected),
    ),
    row = rows[index];
  useEffect(() => {
    if (audit || !row) return;
    let live = true;
    show(null);
    fail("");
    say("");
    request((preview ? "missions/" : "evidence/") + row.id)
      .then((r) => {
        if (live) show(r.data);
      })
      .catch((e) => {
        if (live) fail(e.message);
      });
    return () => {
      live = false;
    };
  }, [row, preview]);
  const item =
    detail &&
    row &&
    (preview ? detail.mission_id : detail.record?.run.id) === row.id
      ? detail
      : null;
  const proposal = item?.engines?.handrail,
    review = preview ? item?.shadow_review : item?.review;
  const expired =
    preview &&
    proposal?.change &&
    Date.parse(proposal.change.expires_at) <= now;
  const eligible =
    item &&
    !review &&
    (preview
      ? me.enabled &&
        me.role === "reviewer" &&
        item.owner_id !== me.actor &&
        item.review_target &&
        proposal?.change &&
        !expired &&
        proposal.status === "PROPOSED" &&
        !proposal.reconciliation_required
      : item.can_review);
  async function act(action) {
    wait(true);
    fail("");
    say("");
    try {
      if (action === "download") {
        const doc = (await request("evidence/" + row.id + "/export")).data;
        if (
          doc.record_digest !== item.record_digest ||
          doc.review?.decision !== review?.decision
        )
          throw Error("Review changed. Refresh before exporting.");
        save(doc, row.id);
        say(
          "Signed snapshot downloaded. Verify it offline with the pinned key.",
        );
      } else {
        const route = preview
          ? "missions/" + row.id + "/shadow-review"
          : "evidence/" + row.id + "/review";
        const body = preview
          ? { decision: action, preview_digest: proposal.preview_digest }
          : { decision: action, record_digest: item.record_digest };
        await request(route, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(preview ? { "If-Match": '"' + item.version + '"' } : {}),
            "Idempotency-Key": "feedback-" + row.id + "-" + action,
          },
          body: JSON.stringify(body),
        });
        pick(row.id);
        scope("");
        reload((v) => v + 1);
      }
    } catch (e) {
      fail(e.message);
    } finally {
      confirm("");
      wait(false);
    }
  }
  function change(k) {
    tab(k);
    search("");
    scope("");
    pick("");
    show(null);
  }
  function status(x) {
    return (
      x.review ||
      (preview
        ? Date.parse(x.expires_at) <= now
          ? "expired"
          : "pending"
        : inbox
          ? "pending"
          : x.status)
    );
  }
  return (
    <div className="gv p3 p4 nx-module-page">
      <div className="nx-page-heading">
        <div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        <div className="gv-actions">
          <button
            disabled={busy}
            aria-label="Refresh records"
            onClick={() => reload((v) => v + 1)}
          >
            <RefreshCw size={14} />
          </button>
          {page === "evidence" && item && (
            <button
              className="primary"
              disabled={busy}
              onClick={() => act("download")}
            >
              <Download size={14} />
              Export signed record
            </button>
          )}
        </div>
      </div>
      <div className="gv-strip">
        <LockKeyhole size={16} />
        <b>Shadow mode</b>
        <span>Feedback only</span>
        <span>No customer writes</span>
        <span>External inference off</span>
      </div>
      {error && <p role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}
      {!data ? (
        !error && <p>Loading records…</p>
      ) : (
        <>
          {inbox && data.sets.length>0 && <section className="panel ix-selector">
          <h2>Shadow review sets</h2>
          {data.sets.map(s=><button className="gv-row" key={s.id} onClick={()=>navigate("review-set",s.id)}>
          <Layers size={16}/><span><strong>{s.intent}</strong><small>{s.counts.pending} pending · {s.counts.stale} stale · {s.counts.agree+s.counts.disagree} reviewed</small></span><ArrowRight size={16}/></button>)}</section>}
          {inbox && (
            <div className="gv-actions p4-tabs">
              {["previews", "runs"].map((k) => (
                <button
                  key={k}
                  disabled={busy}
                  aria-pressed={kind === k}
                  onClick={() => change(k)}
                >
                  {k === "previews" ? "Handrail previews" : "Observer runs"} ·{" "}
                  {data[k].length}
                </button>
              ))}
            </div>
          )}
          <div className={audit ? "" : "gv-grid"}>
            <div className="gv-panel">
              <div className="gv-head">
                <h2>
                  {audit
                    ? "Recorded events"
                    : preview
                      ? "Handrail previews"
                      : inbox
                        ? "Observer runs"
                        : "Observation records"}{" "}
                  · {rows.length}
                </h2>
                <small>Latest {audit ? 200 : 100}</small>
              </div>
              <div className="gv-search">
                <Search size={15} />
                <input
                  type="search"
                  disabled={busy}
                  aria-label="Search records"
                  placeholder="Search by name or ID"
                  value={q}
                  onChange={(e) => search(e.target.value)}
                />
                <select
                  aria-label="Filter records"
                  disabled={busy}
                  value={filter}
                  onChange={(e) => scope(e.target.value)}
                >
                  <option value="">All {audit ? "events" : "reviews"}</option>
                  {(audit
                    ? [...new Set(data.events.map((x) => x.kind))]
                    : ["pending", "reviewed"]
                  ).map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </div>
              {audit ? (
                <div className="p4-log">
                  {rows.map((x) => (
                    <div key={[x.kind, x.id, x.revision].join("-")}>
                      <History size={16} />
                      <div>
                        <strong>{words(x.subject)}</strong>
                        <small>
                          {x.kind} · {x.id}
                        </small>
                      </div>
                      <div>
                        {date(x.at)}
                        <small title={x.actor}>
                          {me.actor === x.actor ? "You" : x.actor || "Integration service"}
                        </small>
                      </div>
                      <Badge value={x.outcome} />
                      {["trace review", "agent-runs", "grant"].includes(
                        x.kind,
                      ) && (
                        <button
                          aria-label={"Inspect " + x.id}
                          onClick={() =>
                            navigate(
                              x.kind === "grant"
                                ? "execution-grants"
                                : "evidence",
                              x.id,
                            )
                          }
                        >
                          <ChevronRight size={14} />
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="gv-list">
                  {rows.map((x) => (
                    <button
                      className="gv-row"
                      key={x.id}
                      disabled={busy}
                      aria-pressed={row.id === x.id}
                      onClick={() => pick(x.id)}
                    >
                      <i>
                        {inbox ? (
                          <ShieldCheck size={17} />
                        ) : (
                          <FileCheck2 size={17} />
                        )}
                      </i>
                      <span>
                        <strong>{x.intent || x.capability}</strong>
                        <small>
                          {preview ? x.action : x.name} · {x.id.slice(0, 8)}
                        </small>
                      </span>
                      <Badge value={status(x)} />
                      <ChevronRight size={14} />
                    </button>
                  ))}
                </div>
              )}
              {!rows.length && (
                <div className="gv-empty">
                  <h2>No matching records</h2>
                  {inbox && preview
                    ? "Only observed shadow proposals appear here."
                    : "Check your filters and environment."}
                </div>
              )}
            </div>
            {!audit && (
              <div className="gv-panel">
                {item ? (
                  <>
                    <div className="gv-head">
                      <h2>
                        {preview ? "Action inspector" : "Observation proof"}
                      </h2>
                      {inbox ? (
                        <div className="gv-actions">
                          <button
                            aria-label="Previous record"
                            disabled={busy || !index}
                            onClick={() => pick(rows[index - 1].id)}
                          >
                            <ArrowLeft size={13} />
                          </button>
                          <small>
                            {index + 1} of {rows.length}
                          </small>
                          <button
                            aria-label="Next record"
                            disabled={busy || index === rows.length - 1}
                            onClick={() => pick(rows[index + 1].id)}
                          >
                            <ArrowRight size={13} />
                          </button>
                        </div>
                      ) : (
                        <Badge value={item.finding} />
                      )}
                    </div>
                    {preview ? (
                      <Preview item={item} />
                    ) : (
                      <Evidence item={item} navigate={navigate} />
                    )}
                    <div className="gv-block">
                      <h2>Independent feedback</h2>
                      {review ? (
                        <>
                          <Field label="Decision">
                            <Badge value={review.decision} />
                          </Field>
                          <Field label="Reviewer">
                            {review.reviewer || review.reviewer_id}
                          </Field>
                          <Field label="Recorded">
                            {date(review.reviewed_at)}
                          </Field>
                        </>
                      ) : !inbox ? (
                        <button onClick={() => navigate("approvals", row.id)}>
                          Review in inbox <ArrowRight size={14} />
                        </button>
                      ) : eligible ? (
                        <div className="gv-actions">
                          <button
                            disabled={busy}
                            onClick={() => confirm("disagree")}
                          >
                            Disagree
                          </button>
                          <button
                            className="primary"
                            disabled={busy}
                            onClick={() => confirm("agree")}
                          >
                            Agree
                          </button>
                        </div>
                      ) : (
                        <small>
                          {expired
                            ? "Preview expired. Obtain a fresh preview."
                            : "Feedback requires an eligible independent reviewer and current evidence."}
                        </small>
                      )}
                    </div>
                  </>
                ) : (
                  <div className="gv-empty">
                    {row ? "Loading record…" : "Choose a record to inspect."}
                  </div>
                )}
              </div>
            )}
          </div>
        </>
      )}
      {choice && (
        <Modal close={() => !busy && confirm("")}>
          <div className="gv-form">
            <h2 id="gv-title">
              Record {choice === "agree" ? "agreement" : "disagreement"}?
            </h2>
            <small>{row.id}</small>
            <p>
              This records your opinion only. No change will be authorized or
              applied.
            </p>
            <div className="gv-actions">
              <button disabled={busy} onClick={() => confirm("")}>
                Cancel
              </button>
              <button
                disabled={busy || !eligible}
                className="primary"
                onClick={() => act(choice)}
              >
                Record feedback
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
