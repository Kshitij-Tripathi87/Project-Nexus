import React, { useEffect, useState, useRef } from "react";
import {
  Bot,
  ShieldCheck,
  Workflow,
  RefreshCw,
  Plus,
  LockKeyhole,
  Search,
  ChevronRight,
  CheckCircle2,
  CircleDashed,
  ShieldX,
} from "lucide-react";
import "./governance.css";

const pages = {
  policies: [
    "Policies & guardrails",
    "Define which stored observations an agent can read.",
    "New policy",
    "Publish policy",
    ShieldCheck,
  ],
  agents: [
    "Agent registry",
    "Manage versioned observers and their permission boundaries.",
    "Register agent",
    "Save registration",
    Bot,
  ],
  "agent-runs": [
    "Agent runs",
    "Trace each inspection to its mission, agent revision and policy decision.",
    "New inspection",
    "Run inspection",
    Workflow,
  ],
};
const reads = ["mission.read", "workflo.read", "handrail.preview.read"];
const labels = {
  "mission.read": "Mission state",
  "workflo.read": "Workflo inspection",
  "handrail.preview.read": "Handrail preview",
};
const tests = [...reads, "customer.write", "external.infer", "agent.execute"];
const date = (x) =>
  new Date(x).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
const human = (x) => x.replaceAll("_", " ");
export function Badge({ value }) {
  return <span className={"gv-badge " + value}>{human(value)}</span>;
}
export function Field({ label, children }) {
  return (
    <div className="gv-field">
      <span>{label}</span>
      <strong>{children}</strong>
    </div>
  );
}
export function Modal({ close, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const d = ref.current;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      aria-labelledby="gv-title"
    >
      {children}
    </dialog>
  );
}
export default function Governance({ request, page, me, onNavigate }) {
  const [title, subtitle, action, submit, Icon] = pages[page],
    runs = page === "agent-runs",
    agents = page === "agents",
    policies = page === "policies";
  const [data, set] = useState(null),
    [selected, pick] = useState(""),
    [q, search] = useState(""),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [modal, show] = useState(""),
    [parent, bind] = useState(""),
    [probe, simulate] = useState(""),
    [history, versions] = useState([]);
  const permit = useRef(null),
    retry = useRef({}),
    canWrite = me.enabled && me.role === "engineer";
  async function load(id) {
    const [items, parents, missions] = await Promise.all([
      request(page),
      policies ? null : request(agents ? "policies" : "agents"),
      runs ? request("missions?limit=100&order=created_desc") : null,
    ]);
    set({
      items: items.data,
      parents: parents?.data,
      missions: missions?.data,
    });
    pick(id || "");
    simulate("");
    versions([]);
  }
  async function perform(fn) {
    if (busy) return;
    wait(true);
    fail("");
    try {
      await fn();
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    perform(() => load());
  }, []);
  const list = (data?.items || []).filter((x) =>
    [x.name, x.id, x.state, x.status, x.mission_id, x.capability, x.version]
      .join(" ")
      .toLowerCase()
      .includes(q.toLowerCase()),
  );
  const item = list.find((x) => x.id === selected) || list[0],
    state = (x) => x.state || x.status;
  const prereq =
    agents && !data?.parents.length
      ? "policies"
      : runs && !data?.parents.length
        ? "agents"
        : runs && !data?.missions.length
          ? "missions"
          : null;
  const source = data?.parents?.find((x) => x.id === parent);
  function open(mode) {
    bind(data.parents?.[0]?.id);
    fail("");
    show(mode);
  }
  function post(path, body) {
    const json = JSON.stringify(body);
    if (retry.current.query !== path + json)
      retry.current = { query: path + json, key: crypto.randomUUID() };
    return request(path, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Idempotency-Key": retry.current.key,
      },
      body: json,
    });
  }
  function send(e) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    perform(async () => {
      const create = modal === "create",
        path = create ? page : "agents/" + item.id + "/state";
      const body = create
        ? Object.fromEntries(f)
        : { expected_revision: item.revision, state: modal };
      if (create && !runs) body.capabilities = f.getAll("capabilities");
      if (create && !runs && !body.capabilities.length)
        throw Error("Select at least one read permission.");
      if (runs && source.state === "active") {
        const query = JSON.stringify(body);
        if (permit.current?.query !== query) {
          const issued = await post("execution-grants", body);
          permit.current = { query, id: issued.data.id };
        }
        body.grant_id = permit.current.id;
      }
      const saved = await post(path, body);
      if (runs) permit.current = null;
      retry.current = {};
      show("");
      search("");
      set(null);
      await load(saved.data.id);
    });
  }
  return (
    <div className="gv nx-module-page">
      <div className="nx-page-heading">
        <div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        <div className="gv-actions">
          <button
            disabled={busy}
            aria-label="Refresh governance"
            onClick={() => perform(() => load(item?.id))}
          >
            <RefreshCw size={14} />
          </button>
          {canWrite &&
            data &&
            (prereq ? (
              <button onClick={() => onNavigate(prereq)}>
                Open {prereq}
                <ChevronRight size={14} />
              </button>
            ) : (
              <button
                className="primary"
                disabled={busy}
                onClick={() => open("create")}
              >
                <Plus size={15} />
                {action}
              </button>
            ))}
        </div>
      </div>
      {!modal && error && <p role="alert">{error}</p>}
      {data ? (
        <>
          <div className="gv-strip">
            <LockKeyhole size={16} />
            <b>Shadow mode</b>
            <span>Stored observations only</span>
            <span>Customer writes off</span>
            <span>Inference off</span>
          </div>
          {prereq && (
            <p>
              First{" "}
              {agents
                ? "publish a policy"
                : prereq === "agents"
                  ? "register an agent"
                  : "create a mission"}{" "}
              in this environment.
            </p>
          )}
          <div className="gv-grid">
            <div className="gv-panel">
              <div className="gv-head">
                <h2>
                  {agents
                    ? "Registered agents"
                    : runs
                      ? "Inspection history"
                      : "Published versions"}{" "}
                  · {data.items.length}
                </h2>
                <small>Latest 100</small>
              </div>
              <label className="gv-search">
                <Search size={15} />
                <input
                  type="search"
                  aria-label="Search records"
                  placeholder={
                    runs
                      ? "Search by agent, mission ID or status"
                      : "Search by name, version or ID"
                  }
                  disabled={busy}
                  value={q}
                  onChange={(e) => {
                    search(e.target.value);
                    simulate("");
                    versions([]);
                  }}
                />
              </label>
              <div className="gv-list">
                {list.map((x) => (
                  <button
                    key={x.id}
                    className="gv-row"
                    aria-pressed={item.id === x.id}
                    disabled={busy}
                    onClick={() => {
                      pick(x.id);
                      simulate("");
                      versions([]);
                      fail("");
                    }}
                  >
                    <i>
                      <Icon size={17} />
                    </i>
                    <span>
                      <strong>
                        {x.name} <small>v{x.version}</small>
                      </strong>
                      <small>
                        {runs
                          ? labels[x.capability] || x.capability
                          : x.capabilities.length + " permissions"}{" "}
                        · {date(x.recorded_at)}
                      </small>
                    </span>
                    <Badge value={state(x)} />
                    <ChevronRight size={14} />
                  </button>
                ))}
              </div>
              {!list.length && (
                <div className="gv-empty">
                  <Icon size={24} />
                  <h2>{q ? "No matching records" : "No records yet"}</h2>
                  {q
                    ? "Try another name or ID."
                    : "Only records in this environment appear here."}
                </div>
              )}
            </div>
            <div className="gv-panel">
              {item ? (
                <React.Fragment key={item.id}>
                  <div className="gv-head">
                    <h2>
                      {runs
                        ? "Inspection trace"
                        : agents
                          ? "Registration details"
                          : "Policy details"}
                    </h2>
                    <Badge value={state(item)} />
                  </div>
                  <div className="gv-block">
                    <h3>
                      {item.name} <small>v{item.version}</small>
                    </h3>
                    <Field
                      label={
                        runs ? "Run ID" : agents ? "Agent ID" : "Policy ID"
                      }
                    >
                      {item.id}
                    </Field>
                    <Field label={runs ? "Requested by" : "Owner"}>
                      {(item.owner || item.actor) === me.actor
                        ? "You"
                        : item.owner || item.actor}
                    </Field>
                    <Field label="Recorded">{date(item.recorded_at)}</Field>
                    {agents && (
                      <Field label="Policy">
                        {data.parents.find((p) => p.id === item.policy_id)
                          ?.name || item.policy_id}
                      </Field>
                    )}
                  </div>
                  {runs ? (
                    <>
                      <div className="gv-block">
                        <div className="gv-head p3-inline">
                          <h2>Decision path</h2>
                          <button
                            onClick={() => onNavigate("agent-trace", item.id)}
                          >
                            Open trace
                          </button>
                        </div>
                        {[
                          [
                            item.name + " · revision " + item.agent_revision,
                            item.agent_id,
                          ],
                          [
                            item.policy_name + " v" + item.policy_version,
                            human(item.decision),
                          ],
                          [
                            item.capability,
                            item.status === "denied"
                              ? "Blocked before reading mission data"
                              : item.trace[0]?.value
                                ? human(item.trace[0].value)
                                : "No observation recorded",
                          ],
                        ].map(([a, b], i) => (
                          <div className="gv-step" key={i}>
                            {i === 2 && item.status === "unavailable" ? (
                              <CircleDashed size={16} />
                            ) : i > 0 && item.status === "denied" ? (
                              <ShieldX size={16} />
                            ) : (
                              <CheckCircle2 size={16} />
                            )}
                            <div>
                              {a}
                              <small>{b}</small>
                            </div>
                          </div>
                        ))}
                      </div>
                      <div className="gv-block">
                        <Field label="Mission ID">{item.mission_id}</Field>
                        <Field label="Policy ID">{item.policy_id}</Field>
                        {item.mission_version && (
                          <>
                            <Field label="Mission version">
                              {item.mission_version}
                            </Field>
                            <Field label="Plan digest">
                              {item.plan_digest}
                            </Field>
                          </>
                        )}
                      </div>
                    </>
                  ) : (
                    <>
                      <div className="gv-block">
                        <h2>Read permissions</h2>
                        {reads.map((r) => (
                          <Field key={r} label={labels[r]}>
                            <Badge
                              value={
                                item.capabilities.includes(r)
                                  ? "allowed"
                                  : "denied"
                              }
                            />
                          </Field>
                        ))}
                      </div>
                      <div className="gv-block">
                        {policies ? (
                          <>
                            <h2>Test a capability</h2>
                            <form
                              className="gv-actions"
                              onSubmit={(e) => {
                                e.preventDefault();
                                const capability = new FormData(
                                  e.currentTarget,
                                ).get("probe");
                                simulate("");
                                perform(async () =>
                                  simulate(
                                    (
                                      await post(
                                        "policies/" + item.id + "/simulate",
                                        { capability },
                                      )
                                    ).data.decision,
                                  ),
                                );
                              }}
                            >
                              <select
                                name="probe"
                                aria-label="Test capability"
                                disabled={busy}
                                onChange={() => simulate("")}
                              >
                                {tests.map((r) => (
                                  <option key={r}>{r}</option>
                                ))}
                              </select>
                              <button disabled={busy}>Simulate</button>
                            </form>
                            {probe && (
                              <p role="status">
                                {probe === "allowed"
                                  ? "Allowed by policy"
                                  : "Denied · " + human(probe)}
                              </p>
                            )}
                          </>
                        ) : (
                          <>
                            <h2>Lifecycle · revision {item.revision}</h2>
                            <div className="gv-actions">
                              <button
                                disabled={busy}
                                onClick={() =>
                                  perform(async () =>
                                    versions(
                                      (await request("agents/" + item.id)).data
                                        .history,
                                    ),
                                  )
                                }
                              >
                                View history
                              </button>
                              {canWrite &&
                                item.owner === me.actor &&
                                item.state !== "revoked" && (
                                  <>
                                    <button
                                      disabled={busy}
                                      onClick={() =>
                                        open(
                                          item.state === "active"
                                            ? "suspended"
                                            : "active",
                                        )
                                      }
                                    >
                                      {item.state === "active"
                                        ? "Suspend"
                                        : "Resume"}
                                    </button>
                                    <button
                                      disabled={busy}
                                      onClick={() => open("revoked")}
                                    >
                                      Revoke
                                    </button>
                                  </>
                                )}
                            </div>
                            {history.map((r) => (
                              <Field
                                key={r.revision}
                                label={"r" + r.revision + " · " + r.state}
                              >
                                {date(r.recorded_at)}
                              </Field>
                            ))}
                          </>
                        )}
                      </div>
                    </>
                  )}
                </React.Fragment>
              ) : (
                <div className="gv-empty">
                  Select a record to inspect its details.
                </div>
              )}
            </div>
          </div>
        </>
      ) : (
        busy && <p role="status">Loading {title}…</p>
      )}
      {modal && (
        <Modal close={() => !busy && show("")}>
          <form className="gv-form" onSubmit={send}>
            <h2 id="gv-title">
              {modal === "create" ? action : "Change agent state"}
            </h2>
            {modal === "create" ? (
              <>
                {!runs && (
                  <>
                    <label>
                      Name
                      <input
                        name="name"
                        required
                        maxLength={64}
                        pattern="[A-Za-z0-9][A-Za-z0-9 ._\-]*"
                      />
                    </label>
                    <label>
                      Version
                      <input
                        name="version"
                        required
                        defaultValue="1.0.0"
                        pattern="[0-9]+[.][0-9]+[.][0-9]+"
                      />
                    </label>
                  </>
                )}
                {!policies && (
                  <label>
                    {agents ? "Policy" : "Agent"}
                    <select
                      name={agents ? "policy_id" : "agent_id"}
                      value={parent}
                      onChange={(e) => bind(e.target.value)}
                    >
                      {data.parents.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name} v{p.version} · {p.state}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
                {runs ? (
                  <>
                    <label>
                      Mission
                      <select name="mission_id">
                        {data.missions.map((m) => (
                          <option key={m.mission_id} value={m.mission_id}>
                            {m.intent} · {m.mission_id.slice(0, 8)}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Observation
                      <select key={parent} name="capability">
                        {source.capabilities.map((c) => (
                          <option key={c} value={c}>
                            {labels[c]}
                          </option>
                        ))}
                      </select>
                    </label>
                  </>
                ) : (
                  <fieldset key={parent}>
                    <legend>Read permissions</legend>
                    {(source?.capabilities || reads).map((c) => (
                      <label key={c}>
                        <input
                          type="checkbox"
                          name="capabilities"
                          value={c}
                          defaultChecked={
                            c === (source?.capabilities || reads)[0]
                          }
                        />
                        {labels[c]}
                      </label>
                    ))}
                  </fieldset>
                )}
                <small>
                  {runs
                    ? "Issues and consumes one read grant for an active observer. Blocked requests are recorded."
                    : "This version is immutable. Changes require a new version."}
                </small>
              </>
            ) : (
              <p>
                {item.name} will become {modal}.{" "}
                {modal === "revoked" ? "Revocation is permanent." : ""}
              </p>
            )}
            {error && <p role="alert">{error}</p>}
            <div className="gv-actions">
              <button type="button" disabled={busy} onClick={() => show("")}>
                Cancel
              </button>
              <button disabled={busy} className="primary">
                {modal === "create" ? submit : "Confirm change"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
