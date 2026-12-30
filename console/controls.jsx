import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  ArrowRight,
  Bot,
  CheckCircle2,
  ChevronRight,
  CircleDashed,
  Database,
  FileSearch,
  KeyRound,
  LockKeyhole,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  ShieldX,
} from "lucide-react";
import { Badge, Field, Modal } from "./governance";
import "./controls.css";

const config = {
  capabilities: [
    "Capability registry",
    "Inspect the exact data each observer can request.",
    "Registered reads",
    Database,
  ],
  "execution-grants": [
    "Execution grants",
    "Authorize one observation of a specific mission revision.",
    "Grant history",
    KeyRound,
  ],
  "agent-trace": [
    "Agent trace",
    "Follow an inspection from the policy decision to the recorded result.",
    "Inspection history",
    Activity,
  ],
};
const time = (t) =>
  new Date(t).toLocaleString("en-GB", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
const words = (s) => s.replaceAll("_", " ");
const grantBody = (g) => ({
  agent_id: g.agent_id,
  mission_id: g.mission_id,
  capability: g.capability,
  grant_id: g.id,
});
function Path({ steps }) {
  return (
    <ol className="p3-path">
      {steps.map(([Icon, title, text], i) => (
        <li key={i}>
          <i>
            <Icon size={16} />
          </i>
          <div>
            <strong>{title}</strong>
            <small>{text}</small>
          </div>
        </li>
      ))}
    </ol>
  );
}
function Trace({ details, navigate }) {
  const { run: r, grant: g, record_digest: hash } = details;
  const denied = r.status === "denied",
    read = r.trace[0]?.value;
  const steps = [
    [
      Bot,
      r.name + " · v" + r.version,
      "Agent revision " + r.agent_revision + " · " + r.agent_id,
    ],
    [ShieldCheck, r.policy_name + " · v" + r.policy_version, r.policy_id],
    ...(g
      ? [
          [
            KeyRound,
            "One read authorized",
            time(g.issued_at) + " · grant " + g.id.slice(0, 8),
          ],
          [
            LockKeyhole,
            "Grant consumed",
            time(g.closed_at) + " · " + r.capability,
          ],
        ]
      : []),
    [
      denied ? ShieldX : read ? CheckCircle2 : CircleDashed,
      denied
        ? "Denied · " + words(r.decision)
        : read
          ? "Observed · " + words(read)
          : "No observation recorded",
      denied
        ? "No capability output returned"
        : r.capability + " · " + time(r.recorded_at),
    ],
  ];
  return (
    <>
      <div className="gv-block">
        <Path steps={steps} />
        {!g && !denied && <p>Historical run without a linked grant.</p>}
        {g && (
          <button onClick={() => navigate("execution-grants", g.id)}>
            Inspect grant <ArrowRight size={14} />
          </button>
        )}
      </div>
      <div className="gv-block">
        <h2>Evidence references</h2>
        <button onClick={()=>navigate("evidence",r.id)}>Inspect evidence <ArrowRight size={14}/></button>
        <Field label="Run">{r.id}</Field>
        <Field label="Mission">{r.mission_id}</Field>
        {r.plan_digest && (
          <Field label={"Plan · mission v" + r.mission_version}>
            {r.plan_digest}
          </Field>
        )}
        <Field label="Run digest">{hash}</Field>
        <small>
          Digest of the stored run. No signature or deployment verification.
        </small>
      </div>
    </>
  );
}
export default function Controls({ request, page, me, navigate, anchor }) {
  const caps = page === "capabilities",
    grants = page === "execution-grants",
    trace = page === "agent-trace";
  const [title, desc, listTitle, Icon] = config[page],
    can = me.enabled && me.role === "engineer";
  const [data, set] = useState(null),
    [id, pick] = useState(anchor),
    [busy, wait] = useState(false),
    [err, fail] = useState(""),
    [q, search] = useState(""),
    [modal, show] = useState(""),
    [agent, choose] = useState(""),
    [details, detail] = useState(null);
  const retry = useRef({}),
    sequence = useRef(0);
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
  const get = async (route) => (await request(route)).data;
  async function load(target) {
    const route = trace ? "agent-runs" : page;
    const [rows, agents, missions] = await Promise.all([
      get(route),
      grants ? get("agents") : [],
      grants ? get("missions?limit=100&order=created_desc") : [],
    ]);
    if (target && !caps && !rows.some((x) => x.id === target))
      rows.unshift(await get(route + "/" + target));
    set({ rows, agents: agents.filter((x) => x.state === "active"), missions });
    pick(target || "");
    search("");
  }
  useEffect(() => {
    perform(() => load(anchor));
  }, []);
  const rows =
    data?.rows.filter((x) =>
      [x.name, x.id, x.capability, x.source, x.mission_id, x.status, x.state]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
    ) || [];
  const current = rows.find((x) => x.id === id) || rows[0];
  useEffect(() => {
    if (!trace || !current) return;
    const n = ++sequence.current;
    detail(null);
    get("agent-runs/" + current.id + "/trace")
      .then((t) => {
        if (n === sequence.current) detail(t);
      })
      .catch((e) => {
        if (n === sequence.current) fail(e.message);
      });
    return () => {
      sequence.current++;
    };
  }, [current]);
  useEffect(() => {
    if (!grants || !data || busy || modal) return;
    const next = data.rows
      .filter((x) => x.state === "issued")
      .map((x) => Date.parse(x.expires_at) - Date.now());
    if (!next.length) return;
    const timer = setTimeout(
      () => perform(() => load(id)),
      Math.max(1000, Math.min(...next) + 500),
    );
    return () => clearTimeout(timer);
  }, [data, busy, modal, id]);
  const parent = data?.agents.find((x) => x.id === agent);
  const ready = data?.agents.length && data?.missions.length;
  function submit(e) {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.currentTarget));
    const route =
      modal === "issue"
        ? page
        : modal === "use"
          ? "agent-runs"
          : page + "/" + current.id + "/revoke";
    const body = JSON.stringify(modal === "use" ? grantBody(current) : form);
    perform(async () => {
      if (retry.current.input !== route + body)
        retry.current = { input: route + body, key: crypto.randomUUID() };
      const { data: saved } = await request(route, {
        method: "POST",
        body,
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": retry.current.key,
        },
      });
      retry.current = {};
      show("");
      if (modal === "use") {
        navigate("agent-trace", saved.id);
        return;
      }
      set(null);
      await load(saved.id);
    });
  }
  const state = (x) => (caps ? "read only" : x.state || x.status);
  return (
    <div className="gv nx-module-page p3">
      <div className="nx-page-heading">
        <div>
          <h1>{title}</h1>
          <p>{desc}</p>
        </div>
        <div className="gv-actions">
          <button
            aria-label="Refresh records"
            disabled={busy}
            onClick={() => perform(() => load(current?.id))}
          >
            <RefreshCw size={14} />
          </button>
          {grants && can && data ? (
            <button
              className="primary"
              disabled={busy}
              onClick={() => {
                if (!ready)
                  return navigate(data.agents.length ? "missions" : "agents");
                choose(data.agents[0].id);
                show("issue");
              }}
            >
              <Plus size={14} />
              {ready
                ? "Issue grant"
                : data.agents.length
                  ? "Create mission"
                  : "Register agent"}
            </button>
          ) : (
            <button onClick={() => navigate("execution-grants")}>
              View grants <ArrowRight size={14} />
            </button>
          )}
        </div>
      </div>
      <div className="gv-strip">
        <LockKeyhole size={16} />
        <b>Shadow mode</b>
        <span>Stored observations only</span>
        <span>One read per grant</span>
        <span>5 minute expiry</span>
      </div>
      {!modal && err && <p role="alert">{err}</p>}
      {!data ? (
        busy && <p role="status">Loading records…</p>
      ) : (
        <div className="gv-grid">
          <div className="gv-panel">
            <div className="gv-head">
              <h2>
                {listTitle} · {rows.length}
              </h2>
              <small>{caps ? "System definitions" : "Latest 100"}</small>
            </div>
            <label className="gv-search">
              <Search size={15} />
              <input
                type="search"
                placeholder={
                  caps
                    ? "Search capabilities"
                    : "Search by ID, capability or status"
                }
                aria-label="Search records"
                value={q}
                onChange={(e) => search(e.target.value)}
              />
            </label>
            <div className="gv-list">
              {rows.map((x) => (
                <button
                  key={x.id}
                  disabled={busy}
                  className="gv-row"
                  aria-pressed={current.id === x.id}
                  onClick={() => {
                    fail("");
                    pick(x.id);
                  }}
                >
                  <i>
                    <Icon size={17} />
                  </i>
                  <span>
                    <strong>{caps ? x.name : x.capability}</strong>
                    <small>
                      {caps
                        ? x.id + " · v" + x.version
                        : x.name + " · " + time(x.issued_at || x.recorded_at)}
                    </small>
                  </span>
                  <Badge value={state(x)} />
                  <ChevronRight size={14} />
                </button>
              ))}
            </div>
            {!rows.length && (
              <div className="gv-empty">
                <FileSearch size={22} />
                <h2>{q ? "No matches" : "No records yet"}</h2>
                {q
                  ? "Try another search."
                  : "Records appear here after the first request."}
              </div>
            )}
          </div>
          <div className="gv-panel">
            {current ? (
              <>
                <div className="gv-head">
                  <h2>
                    {caps
                      ? "Capability contract"
                      : grants
                        ? "Grant details"
                        : "Decision path"}
                  </h2>
                  <Badge value={state(current)} />
                </div>
                {caps ? (
                  <>
                    <div className="gv-block">
                      <h3>{current.name}</h3>
                      <Field label="Capability">{current.id}</Field>
                      <Field label="Version">{current.version}</Field>
                      <Field label="Source">{current.source}</Field>
                      <Field label="Stored field">{current.field}</Field>
                    </div>
                    <div className="gv-block">
                      <h2>Enforcement</h2>
                      <Path
                        steps={[
                          [
                            ShieldCheck,
                            "Policy and registration",
                            "Both must allow this read.",
                          ],
                          [
                            KeyRound,
                            "Single-use grant",
                            "Bound to the engineer, observer revision, mission and plan.",
                          ],
                          [
                            Database,
                            "Stored status only",
                            "No engine dispatch or access to customer systems.",
                          ],
                        ]}
                      />
                      <button onClick={() => navigate("policies")}>
                        Inspect policies <ArrowRight size={14} />
                      </button>
                    </div>
                  </>
                ) : grants ? (
                  <>
                    <div className="gv-block">
                      <h3>{current.capability}</h3>
                      <Field label="Grant">{current.id}</Field>
                      <Field label="Engineer">
                        {current.actor === me.actor ? "You" : current.actor}
                      </Field>
                      <Field label="Agent">
                        {current.name} · r{current.agent_revision}
                      </Field>
                      <Field label="Policy">
                        {current.policy_name} · v{current.policy_version}
                      </Field>
                      <Field label="Mission">
                        {current.mission_id} · v{current.mission_version}
                      </Field>
                      <Field label="Plan digest">{current.plan_digest}</Field>
                    </div>
                    <div className="gv-block">
                      <h2>Grant lifecycle</h2>
                      <Field label="Issued">{time(current.issued_at)}</Field>
                      <Field label="Expires">{time(current.expires_at)}</Field>
                      {current.closed_at && (
                        <Field label="Closed">{time(current.closed_at)}</Field>
                      )}
                      {current.state === "issued" && (
                        <small>Eligibility is checked again at use.</small>
                      )}
                      {current.run_id && (
                        <button
                          onClick={() =>
                            navigate("agent-trace", current.run_id)
                          }
                        >
                          Open agent trace <ArrowRight size={14} />
                        </button>
                      )}
                      {can &&
                        current.actor === me.actor &&
                        current.state === "issued" && (
                          <div className="gv-actions">
                            <button
                              className="primary"
                              disabled={busy}
                              onClick={() => show("use")}
                            >
                              Use grant
                            </button>
                            <button
                              disabled={busy}
                              onClick={() => show("revoke")}
                            >
                              Revoke
                            </button>
                          </div>
                        )}
                    </div>
                  </>
                ) : details?.run.id === current.id ? (
                  <Trace details={details} navigate={navigate} />
                ) : (
                  <div className="gv-empty">
                    {err ? "Trace unavailable" : "Loading trace…"}
                  </div>
                )}
              </>
            ) : (
              <div className="gv-empty">
                Select a record to inspect its scope.
              </div>
            )}
          </div>
        </div>
      )}
      {modal && (
        <Modal close={() => !busy && show("")}>
          <form className="gv-form" onSubmit={submit}>
            <h2 id="gv-title">
              {modal === "issue"
                ? "Issue a read grant"
                : modal === "use"
                  ? "Use this grant?"
                  : "Revoke this grant?"}
            </h2>
            {modal === "issue" ? (
              <>
                <label>
                  Agent
                  <select
                    name="agent_id"
                    value={agent}
                    onChange={(e) => choose(e.target.value)}
                  >
                    {data.agents.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.name} · v{a.version}
                      </option>
                    ))}
                  </select>
                </label>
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
                  Capability
                  <select name="capability" key={agent}>
                    {parent.capabilities.map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                  </select>
                </label>
                <small>
                  One status read within five minutes. No target access.
                </small>
              </>
            ) : (
              <>
                <strong>{current.capability}</strong>
                <small>
                  {current.name} · {current.mission_id}
                </small>
                <p>
                  {modal === "use"
                    ? "The grant is spent even if the status is unavailable."
                    : "Revocation is permanent."}
                </p>
              </>
            )}
            {err && <p role="alert">{err}</p>}
            <div className="gv-actions">
              <button type="button" disabled={busy} onClick={() => show("")}>
                Cancel
              </button>
              <button disabled={busy} className="primary">
                {modal === "issue"
                  ? "Confirm issue"
                  : modal === "use"
                    ? "Read status"
                    : "Confirm revoke"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
