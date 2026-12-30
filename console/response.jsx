import React, { useEffect, useState } from "react";
import {
  Bell,
  TriangleAlert,
  Clock3,
  ArrowUpRight,
  RefreshCw,
  ShieldCheck,
  Download,
  GitBranch,
  ArrowLeft,
  UserRound,
  CheckCircle2,
  Radio,
  ShieldAlert,
} from "lucide-react";
import { Badge, Field } from "./governance";
import "./response.css";

const stamp = (x) =>
  new Date(x).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
const name = (x) =>
  ({
    revision_changed: "Deployment revision changed",
    provider_unconfirmed: "Provider unavailable",
    deployment_identity_changed: "Deployment identity changed",
    artifact_mismatch: "Artifact digest mismatch",
    deadline_escalated: "Acknowledgment overdue",
    assign: "Assigned",
    acknowledge: "Acknowledged",
    escalate: "Escalated",
    resolve: "Resolved",
  })[x] || x.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
function exportFile(doc) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(doc, null, 2)], { type: "application/json" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "incident-" + doc.record.incident + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
function Rules({ data, send, busy }) {
  const r = data.rules;
  return (
    <div className="gv-grid">
      <form
        className="gv-panel"
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          send("incident-rules", {
            version: r.version,
            critical_minutes: Number(f.get("critical")),
            warning_minutes: Number(f.get("warning")),
            provider_critical: f.has("provider"),
          });
        }}
      >
        <div className="gv-head">
          <h2>Escalation rules</h2>
          <Badge value={"revision_" + r.version} />
        </div>
        <div className="gv-block">
          <p>
            Set the time an engineer has to acknowledge an incident. Unanswered
            alerts move to the escalated queue.
          </p>
          {["critical", "warning"].map((x) => (
            <label key={x} className="ir-setting">
              <span>{name(x)} deadline</span>
              <input
                type="number"
                aria-label={name(x) + " deadline"}
                name={x}
                defaultValue={r[x + "_minutes"]}
                min={1}
                max={x === "critical" ? 60 : 240}
                required
                disabled={!data.can_edit}
              />
              min
            </label>
          ))}
          <label className="ir-setting">
            <input
              type="checkbox"
              name="provider"
              defaultChecked={r.provider_critical}
              disabled={!data.can_edit}
            />
            Treat an unavailable provider as critical
          </label>
        </div>
        <div className="gv-block">
          {data.can_edit ? (
            <button className="primary" disabled={busy}>
              Save rules
            </button>
          ) : (
            <p>Changes require an organization administrator with fresh MFA.</p>
          )}
        </div>
      </form>
      <section className="gv-panel">
        <div className="gv-head">
          <h2>Detection policy</h2>
          <ShieldCheck size={16} />
        </div>
        <div className="gv-block">
          <Badge value="critical" />
          <p>
            Changed revisions, deployment identity or artifact digests, failed
            deployments, unconfirmed health and changed source configuration.
          </p>
          <Badge value="warning" />
          <p>
            Other findings include missing proof, stale observations and
            incomplete CI.
          </p>
        </div>
        <div className="gv-block">
          <h3>Applies to new incidents</h3>
          <p>
            Open incidents retain their original rule revision. Escalation stays
            in Nexus and cannot authorize a change.
          </p>
        </div>
      </section>
    </div>
  );
}

export default function Response({ request, me, navigate, setPending }) {
  const [data, set] = useState(),
    [doc, show] = useState(),
    [selected, pick] = useState(""),
    [tab, filter] = useState("Open"),
    [rules, edit] = useState(false),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [tick, refresh] = useState(0);
  const reload = () => refresh((v) => v + 1);
  useEffect(() => {
    let alive = true,
      t;
    async function load() {
      try {
        const res = await request("incidents");
        if (alive) {
          set(res.data);
          if (res.data.items.length < 200)
            setPending(
              res.data.items.filter((x) => !x.resolved && !x.acknowledged)
                .length,
            );
        }
      } catch (e) {
        if (alive) {
          set(null);
          fail(e.message);
        }
      } finally {
        if (alive) t = setTimeout(load, 15000);
      }
    }
    load();
    return () => {
      alive = false;
      clearTimeout(t);
    };
  }, [tick]);
  const items = data?.items || [],
    open = items.filter((x) => !x.resolved);
  const groups = {
    Open: open,
    Critical: open.filter((x) => x.severity === "critical"),
    Escalated: open.filter((x) => x.escalated),
    Resolved: items.filter((x) => x.resolved),
  };
  const rows = groups[tab],
    item = rows.find((x) => x.id === selected) || rows[0];
  useEffect(() => {
    let alive = true;
    show(null);
    if (item && !rules)
      request("incidents/" + item.id + "/evidence")
        .then((r) => {
          if (alive) {
            if (r.data.record.events[0].version === item.version) show(r.data);
            else reload();
          }
        })
        .catch((e) => {
          if (alive) fail(e.message);
        });
    return () => {
      alive = false;
    };
  }, [item?.id, item?.version, rules, tick]);
  async function send(path, payload) {
    if (busy) return;
    wait(true);
    fail("");
    try {
      await request(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } catch (e) {
      fail(e.message);
    } finally {
      reload();
      wait(false);
    }
  }
  const act = (action, assignee) =>
    send("incidents/" + item.id, { version: item.version, action, assignee });
  const events =
    doc &&
    doc.record.incident === item?.id &&
    doc.record.events[0].version === item.version
      ? doc?.record.events
      : undefined;
  const proof = events?.find((e) => e.body.evidence)?.body.evidence;
  const obs = proof?.observation;
  const owner = (id) =>
    id
      ? me.actor === id
        ? "You"
        : data.engineers[id] || id.slice(0, 8)
      : "Unassigned";
  return (
    <div className="gv dl ir nx-module-page">
      <div className="nx-page-heading">
        <div>
          <h1>{rules ? "Incident rules" : "Alerts & incidents"}</h1>
          <p>
            {rules
              ? "Manage the response policy for this environment."
              : "Review deployment drift, assign responders and inspect captured evidence."}
          </p>
        </div>
        <div className="gv-actions">
          <button
            aria-label="Refresh incidents"
            onClick={() => {
              fail("");
              reload();
            }}
          >
            <RefreshCw size={15} />
          </button>
          <button
            onClick={() => {
              edit(!rules);
              fail("");
            }}
          >
            {rules ? <ArrowLeft size={15} /> : <ShieldCheck size={15} />}
            {rules ? "Back to alerts" : "Incident rules"}
          </button>
        </div>
      </div>
      {error && <p role="alert">{error}</p>}
      {data &&
        (rules ? (
          <Rules key={data.rules.version} {...{ data, send, busy }} />
        ) : (
          <>
            <div className="ir-summary gv-panel">
              {Object.entries(groups).map(([k, v], i) => {
                const Icon = [Bell, TriangleAlert, ArrowUpRight, CheckCircle2][
                  i
                ];
                return (
                  <button
                    key={k}
                    aria-pressed={tab === k}
                    onClick={() => {
                      filter(k);
                      pick("");
                    }}
                  >
                    <Icon size={18} />
                    <span>
                      {k}
                      <strong>{v.length}</strong>
                    </span>
                  </button>
                );
              })}
            </div>
            <div className="gv-grid">
              <section className="gv-panel">
                <div className="gv-head">
                  <h2>{tab} incidents</h2>
                  <small>Latest 200 · In-app only</small>
                </div>
                {!rows.length && (
                  <div className="gv-block">
                    <p>No incidents in this queue.</p>
                    <button onClick={() => navigate("health")}>
                      Integration health <ArrowUpRight size={14} />
                    </button>
                  </div>
                )}
                {rows.map((x) => (
                  <button
                    className="gv-row"
                    key={x.id}
                    aria-pressed={item === x}
                    onClick={() => pick(x.id)}
                  >
                    <i className={x.severity}>
                      <ShieldAlert size={16} />
                    </i>
                    <span>
                      <strong>{name(x.reason)}</strong>
                      <small>
                        INC-{x.id.slice(0, 6)} · {owner(x.assignee)}
                      </small>
                      <small>
                        {stamp(x.opened)} · {x.count}{" "}
                        {x.count === 1 ? "alert" : "alerts"}
                      </small>
                    </span>
                    <Badge
                      value={
                        x.resolved
                          ? "resolved"
                          : x.escalated
                            ? "escalated"
                            : x.severity
                      }
                    />
                  </button>
                ))}
                {item && (
                  <>
                    <div className="gv-head">
                      <h2>Response timeline</h2>
                      <small>{events?.length || 0} events</small>
                    </div>
                    <div className="ir-history">
                      {events?.map((e) => (
                        <div key={e.version}>
                          <Radio size={14} />
                          <span>
                            <strong>{name(e.kind)}</strong>
                            <small>
                              {e.actor ? owner(e.actor) : "Nexus monitor"}
                            </small>
                          </span>
                          <small>{stamp(e.recorded_at)}</small>
                        </div>
                      ))}
                    </div>
                    {doc?.record.truncated && (
                      <p>Showing the latest 100 events.</p>
                    )}
                  </>
                )}
              </section>
              {item && (
                <section className="gv-panel">
                  <div className="gv-head">
                    <h2>INC-{item.id.slice(0, 6)}</h2>
                    <Badge
                      value={
                        item.resolved
                          ? "resolved"
                          : item.clear
                            ? "recovery_observed"
                            : item.acknowledged
                              ? "acknowledged"
                              : "needs_acknowledgment"
                      }
                    />
                  </div>
                  <div className="gv-block">
                    <h3>{name(item.reason)}</h3>
                    <Field label="Responder">{owner(item.assignee)}</Field>
                    <Field label="Rule revision">{item.rule.version}</Field>
                    {!item.acknowledged && (
                      <Field label="Acknowledge by">{stamp(item.due)}</Field>
                    )}
                    {me.role === "engineer" && !item.resolved && (
                      <>
                        <form
                          key={item.id + item.version}
                          className="ir-assign"
                          onSubmit={(e) => {
                            e.preventDefault();
                            act(
                              "assign",
                              e.currentTarget.elements.member.value,
                            );
                          }}
                        >
                          <select
                            aria-label="Responder"
                            name="member"
                            required
                            defaultValue=""
                          >
                            <option value="" disabled>
                              Select engineer
                            </option>
                            {Object.entries(data.engineers).map(
                              ([id, user]) => (
                                <option
                                  value={id}
                                  disabled={id === item.assignee}
                                  key={id}
                                >
                                  {user}
                                </option>
                              ),
                            )}
                          </select>
                          <button disabled={busy}>
                            <UserRound size={14} />
                            Assign
                          </button>
                        </form>
                        <div className="gv-actions">
                          {item.assignee === me.actor && !item.acknowledged && (
                            <button
                              className="primary"
                              disabled={busy}
                              onClick={() => act("acknowledge")}
                            >
                              Acknowledge
                            </button>
                          )}
                          {!item.escalated && (
                            <button
                              disabled={busy}
                              onClick={() => act("escalate")}
                            >
                              Escalate <ArrowUpRight size={14} />
                            </button>
                          )}
                          {item.assignee === me.actor &&
                            item.acknowledged &&
                            item.clear && (
                              <button
                                disabled={busy}
                                onClick={() => act("resolve")}
                              >
                                Resolve incident
                              </button>
                            )}
                        </div>
                      </>
                    )}
                  </div>
                  <div className="gv-block">
                    <h3>Captured evidence</h3>
                    {proof && (
                      <>
                        <Field label="Source commit">
                          {obs.source?.slice(0, 12) || "Unavailable"}
                        </Field>
                        <Field label="Deployment">
                          {obs.provider?.sha?.slice(0, 12) || "Unavailable"}
                        </Field>
                        {proof.delivery && (
                          <Field label="Workflow run">
                            #{proof.delivery.run_id} · {obs.ci || "unconfirmed"}
                          </Field>
                        )}
                        {proof.engines && (
                          <Field label="Workflo / Handrail">
                            {proof.engines.workflo || "Missing"} /{" "}
                            {proof.engines.handrail || "Missing"}
                          </Field>
                        )}
                        <Field label="Collected">
                          {stamp(proof.collected)}
                        </Field>
                      </>
                    )}
                    <Field label="Evidence digest">
                      {item.evidence_digest.slice(0, 23)}…
                    </Field>
                    <p>
                      {item.resolved
                        ? "Recovery confirmed and incident closed by the responder."
                        : item.clear
                          ? "Recovery observed. Review the evidence before closure."
                          : item.findings.map(name).join(" · ")}
                    </p>
                    <div className="gv-actions">
                      <button
                        disabled={!events}
                        onClick={() => exportFile(doc)}
                      >
                        <Download size={14} />
                        Export evidence
                      </button>
                      {item.subject !== "integration" && (
                        <button onClick={() => navigate("graph", item.subject)}>
                          <GitBranch size={14} />
                          Incident graph
                        </button>
                      )}
                    </div>
                  </div>
                  <div className="ir-note">
                    <Clock3 size={14} />
                    Shadow mode · No repair or deployment authority
                  </div>
                </section>
              )}
            </div>
          </>
        ))}
    </div>
  );
}
