import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  House,
  Play,
  FileCheck2,
  ShieldCheck,
  RefreshCw,
  Plus,
  Download,
  LogOut,
  Search,
  ArrowLeft,
  Activity,
  Clock3,
  TriangleAlert,
  X,
  Layers,
} from "lucide-react";
import "./style.css";
import Demo from "./demo";

const label = (value) => value.replaceAll("_", " ");
const date = (value) => new Date(value).toLocaleString();
const short = (id) => id.slice(0, 8);
const names = ["Overview", "Missions", "Needs attention"];
const actions = {
  create: "New mission",
  replan: "Revise plan",
  "plan/accept": "Accept plan",
  cancel: "Cancel mission",
};
function Brand() {
  return (
    <strong className="brand">
      <b>N</b>Project Nexus
    </strong>
  );
}
function State({ value }) {
  return <span className={"badge " + value}>{label(value)}</span>;
}
const toolLabels = {
  workflo: "Request Workflo inspection",
  handrail: "Request Handrail shadow preview",
  readback: "Read Workflo inspection",
  proposal_read: "Read Handrail proposal",
};
function Dispatch({ authority }) {
  if (!authority) return null;
  return (
    <section className="panel">
      <h2>
        <ShieldCheck />
        Dispatch limits
      </h2>
      <p>
        {authority.reserved_calls} of {authority.max_calls} calls reserved
      </p>
      <ol>
        {authority.tools.map((tool, index) => (
          <li key={tool}>
            {toolLabels[tool]}
            {index < authority.reserved_calls ? " · Reserved" : ""}
          </li>
        ))}
      </ol>
      <p>
        Maximum {authority.max_seconds} seconds. No delegation or filesystem
        access.
      </p>
      {authority.grant_digest && (
        <>
          <p>Grant expiry · {date(authority.expires_at)}</p>
          <code>{authority.grant_digest}</code>
          <small>
            Reservations precede engine requests. Check engine observations for
            results.
          </small>
        </>
      )}
    </section>
  );
}
function Dialog({ action, mission, me, close, send, busy, error }) {
  const ref = useRef();
  const [profile, setProfile] = useState("observe.v1");
  const create = action === "create";
  useLayoutEffect(() => {
    const d = ref.current;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby="title"
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const text = e.currentTarget.message.value.trim();
          if (text) send(text, profile);
        }}
      >
        <div className="line">
          <h2 id="title">{actions[action]}</h2>
          <button
            type="button"
            disabled={busy}
            onClick={close}
            aria-label="Close"
          >
            <X />
          </button>
        </div>
        {create ? (
          <label>
            Workflow
            <select
              value={profile}
              onChange={(e) => setProfile(e.target.value)}
            >
              <option value="observe.v1">Observe mapped records</option>
              {me.shadow_available && (
                <option value="shadow.v1">Staging shadow preview</option>
              )}
            </select>
          </label>
        ) : (
          <>
            <h3>{mission.intent}</h3>
            <p>
              Revision {mission.plan.revision} · {mission.plan.profile}
            </p>
            <code>{mission.plan_digest}</code>
          </>
        )}
        <p>
          {action === "cancel"
            ? "A dispatched operation may still require reconciliation."
            : action === "replan"
              ? "Issue a new revision of this same workflow for review."
              : (create ? profile : mission.plan.profile) === "shadow.v1"
                ? "Run a Workflo admission inspection and request a Handrail staging preview. No target writes."
                : "Read existing Workflo and Handrail records only."}
        </p>
        <label>
          {create ? "Mission title" : "Reason"}
          <input
            name="message"
            required
            pattern=".*\S.*"
            maxLength={create ? 500 : 300}
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy}>
          {create ? "Create mission" : actions[action]}
        </button>
      </form>
    </dialog>
  );
}

function Console() {
  const [me, setMe] = useState(null),
    [rows, setRows] = useState([]),
    [health, setHealth] = useState({});
  const [tab, setTab] = useState(0),
    [query, setQuery] = useState(""),
    [focus, setFocus] = useState(null);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [action, setAction] = useState("");
  const token = useRef(""),
    pending = useRef(null),
    lock = useRef(false);
  const m = focus?.m;
  function logout() {
    token.current = "";
    pending.current = null;
    setMe(null);
    setRows([]);
    setHealth({});
    setFocus(null);
    setAction("");
    setTab(0);
    setQuery("");
    setError("");
  }
  async function request(path, options = {}) {
    const response = await fetch("/nexus/v1/" + path, {
      ...options,
      redirect: "error",
      signal: AbortSignal.timeout(
        path.startsWith("demo/") && options.method === "POST" ? 55000 : 15000,
      ),
      headers: { Authorization: "Bearer " + token.current, ...options.headers },
    });
    if (response.status === 401) {
      logout();
      throw Error("Session expired or invalid. Sign in again.");
    }
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      throw Error(
        (body?.error?.code || "Request failed") +
          " · " +
          response.status +
          (response.status === 409
            ? " · Refresh and review the current version."
            : ""),
      );
    }
    return response.json();
  }
  async function run(fn) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(
        e instanceof TypeError || e.name === "TimeoutError"
          ? "Service unavailable. Refresh to check the latest state."
          : e.message,
      );
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  async function pages(path) {
    const items = [];
    let cursor;
    do {
      const res = await request(
        path + "?limit=100" + (cursor ? "&cursor=" + cursor : ""),
      );
      items.push(...res.data);
      cursor = res.meta.next_cursor;
    } while (cursor);
    return items;
  }
  async function load(id) {
    const list = await pages("missions");
    setRows(
      list.sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at)),
    );
    if (!id) {
      setFocus(null);
      setHealth({});
      setHealth((await request("health/engines")).data);
      return;
    }
    const path = "missions/" + id;
    for (let i = 0; i < 3; i++) {
      const mission = (await request(path)).data;
      const workflow = (await request(path + "/workflow")).data;
      const events = await pages(path + "/events");
      if (
        mission.version === workflow.projection_version &&
        mission.version === events.length
      ) {
        setFocus({ m: mission, workflow, events });
        return;
      }
    }
    throw Error("Mission changed during refresh. Reload to continue.");
  }
  useEffect(() => {
    if (m?.state !== "queued" || error || action) return;
    const timer = setInterval(() => run(() => load(m.mission_id)), 2500);
    return () => clearInterval(timer);
  }, [m, error, action]);
  function open(id) {
    run(async () => {
      await load(id);
      window.scrollTo(0, 0);
    });
  }
  function send(text, profile) {
    run(async () => {
      const create = action === "create",
        s = me.scope;
      const path = create
        ? "missions"
        : "missions/" + m.mission_id + "/" + action;
      const body = JSON.stringify(
        create
          ? {
              intent: text,
              workflow_profile: profile,
              workspace_id: s.workspace,
              project_id: s.project,
              environment_id: s.environment,
            }
          : action === "plan/accept"
            ? {
                plan_version: m.plan.revision,
                plan_digest: m.plan_digest,
                acceptance_reason: text,
              }
            : { reason: text },
      );
      const fingerprint = JSON.stringify([path, body, m?.version]);
      if (pending.current?.fingerprint !== fingerprint)
        pending.current = { fingerprint, key: crypto.randomUUID() };
      const result = await request(path, {
        method: "POST",
        body,
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": pending.current.key,
          ...(create ? {} : { "If-Match": '"' + m.version + '"' }),
        },
      });
      pending.current = null;
      setAction("");
      setFocus(null);
      await load(result.data.mission_id);
    });
  }
  function download() {
    run(async () => {
      const doc = (await request("missions/" + m.mission_id + "/export")).data;
      if (doc.manifest.version !== m.version)
        throw Error("Version changed. Refresh before exporting.");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(
        new Blob([JSON.stringify(doc, null, 2)], { type: "application/json" }),
      );
      a.download = "nexus-" + m.mission_id + "-v" + m.version + ".json";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    });
  }
  if (!me)
    return (
      <main className="signin">
        <form
          className="panel"
          onSubmit={(e) => {
            e.preventDefault();
            token.current = e.currentTarget.token.value.trim();
            e.currentTarget.reset();
            run(async () => {
              const session = (await request("me")).data;
              setMe(session);
              if (!session.demo) await load();
            });
          }}
        >
          <Brand />
          <h1>Mission console</h1>
          <p>
            Use your Nexus access token for this tab. Reloading signs you out.
          </p>
          <label>
            Access token
            <input required name="token" type="password" autoComplete="off" />
          </label>
          {error && <p role="alert">{error}</p>}
          <button disabled={busy} className="primary">
            Sign in
          </button>
        </form>
      </main>
    );
  if (me.demo)
    return <Demo {...{ me, request, run, busy, error, logout, Brand }} />;
  const attention = (r) => r.attention || r.state === "needs_review";
  const shown = rows.filter(
    (r) =>
      (tab !== 2 || attention(r)) &&
      (r.intent + " " + r.mission_id + " " + label(r.state))
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  const write = me.role !== "reader" && me.enabled;
  const perms = focus?.workflow.permissions;
  return (
    <div className="shell">
      <aside>
        <Brand />
        <nav>
          {[House, Play, TriangleAlert].map((Icon, i) => (
            <button
              key={i}
              className={tab === i ? "active" : ""}
              disabled={busy}
              onClick={() => {
                setTab(i);
                setQuery("");
                open();
              }}
            >
              <Icon />
              {names[i]}
            </button>
          ))}
        </nav>
        <div className="foot">
          <ShieldCheck /> Target writes disabled
        </div>
      </aside>
      <main>
        <header className="line">
          <strong>
            <Layers /> Workspace · {short(me.scope.workspace)}
          </strong>
          <div className="row">
            <span className="badge awaiting_plan">
              {me.synthetic ? "Synthetic pilot" : "Observation & shadow"} · No
              target writes
            </span>
            {me.role}
            <button disabled={busy} aria-label="Sign out" onClick={logout}>
              <LogOut />
            </button>
          </div>
        </header>
        <article aria-busy={busy}>
          {m && (
            <button disabled={busy} onClick={() => open()}>
              <ArrowLeft />
              {names[tab]}
            </button>
          )}
          <div className="line heading">
            <div>
              <h1>{m ? m.intent : names[tab]}</h1>
              <p>
                {m
                  ? m.mission_id + " · v" + m.version
                  : "Project " +
                    short(me.scope.project) +
                    " · Environment " +
                    short(me.scope.environment)}
              </p>
            </div>
            <div className="row">
              <button
                disabled={busy}
                onClick={() => open(m?.mission_id)}
                aria-label="Refresh"
              >
                <RefreshCw />
              </button>
              {m ? (
                <button disabled={busy || !!error} onClick={download}>
                  <Download />
                  Export evidence
                </button>
              ) : (
                write && (
                  <button
                    className="primary"
                    disabled={busy || !!error}
                    onClick={() => setAction("create")}
                  >
                    <Plus />
                    New mission
                  </button>
                )
              )}
            </div>
          </div>
          {error && !action && (
            <p role="alert">{error} Displayed data may be stale.</p>
          )}
          {!m ? (
            <>
              {tab === 0 && (
                <>
                  <div className="grid">
                    {["Workflo", "Handrail", "Nexus"].map((name, i) => (
                      <section className="panel engine" key={name}>
                        <b>{name[0]}</b>
                        <div>
                          <h3>{name}</h3>
                          <p>
                            {
                              [
                                "Code inspection",
                                "Governed preview",
                                "Mission control",
                              ][i]
                            }
                          </p>
                        </div>
                        <State
                          value={
                            error
                              ? "unknown"
                              : i === 2
                                ? "online"
                                : health[name.toLowerCase()] === undefined
                                  ? "unknown"
                                  : health[name.toLowerCase()]
                                    ? "online"
                                    : "offline"
                          }
                        />
                      </section>
                    ))}
                  </div>
                  <div className="panel counts">
                    {[
                      ["All missions", () => true],
                      ["Awaiting plan", (r) => r.state === "awaiting_plan"],
                      ["Queued", (r) => r.state === "queued"],
                      ["Needs attention", attention],
                      ["Observed", (r) => r.state === "observed"],
                    ].map(([name, test]) => (
                      <div key={name}>
                        <strong>{rows.filter(test).length}</strong>
                        {name}
                      </div>
                    ))}
                  </div>
                </>
              )}
              <section className="panel">
                <div className="line">
                  <h2>
                    <Activity />
                    {tab === 2 ? "Needs attention" : "Mission history"}
                  </h2>
                  <label className="search">
                    <Search />
                    <input
                      type="search"
                      aria-label="Search missions"
                      placeholder="Search missions"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                    />
                  </label>
                </div>
                {shown.map((r) => (
                  <button
                    className="item"
                    key={r.mission_id}
                    disabled={busy}
                    onClick={() => open(r.mission_id)}
                  >
                    <span>
                      <strong>{r.intent}</strong>
                      <small>
                        {short(r.mission_id)} · {date(r.created_at)}
                      </small>
                    </span>
                    {attention(r) && (
                      <TriangleAlert aria-label="Needs attention" />
                    )}
                    <State value={r.state} />
                  </button>
                ))}
                {!shown.length && (
                  <p>
                    {busy
                      ? "Loading missions…"
                      : error
                        ? "Mission data unavailable."
                        : query
                          ? "No matching missions."
                          : tab === 2
                            ? "No missions need attention."
                            : "No missions yet."}
                  </p>
                )}
              </section>
            </>
          ) : (
            <>
              <div className="row">
                <State value={m.state} />
                <State value={m.aggregate_verdict} />
                <strong>{m.plan.profile}</strong>
                <span>No target writes</span>
              </div>
              {m.attention_reasons.map((x) => (
                <p className="warning" key={x}>
                  {label(x)}
                </p>
              ))}
              <div className="grid">
                {focus.workflow.nodes.map((n) => (
                  <section className="panel" key={n.node_id}>
                    <h3>{n.owner}</h3>
                    <p>{n.label}</p>
                    <State value={n.status} />
                  </section>
                ))}
              </div>
              <div className="split">
                <div>
                  <section className="panel">
                    <h2>
                      <FileCheck2 />
                      Plan · revision {m.plan.revision}
                    </h2>
                    <p>Expires {date(m.expires_at)}</p>
                    <code>{m.plan_digest}</code>
                    {Object.entries(m.plan)
                      .filter(
                        ([k]) =>
                          ![
                            "intent",
                            "mission",
                            "revision",
                            "steps",
                            "profile",
                          ].includes(k),
                      )
                      .map(([k, v]) => (
                        <p key={k}>
                          {label(k)}
                          <code>{v}</code>
                        </p>
                      ))}
                    {m.state === "awaiting_plan" && !perms.can_accept_plan && (
                      <p>
                        Acceptance requires a current plan, active mapping and
                        reviewer step-up.
                      </p>
                    )}
                    <div className="row">
                      {Object.keys(actions)
                        .filter(
                          (k) =>
                            ({
                              "plan/accept": perms.can_accept_plan,
                              cancel: perms.can_request_cancel,
                              replan: write && m.state === "awaiting_plan",
                            })[k],
                        )
                        .map((k) => (
                          <button
                            key={k}
                            className={k === "plan/accept" ? "primary" : ""}
                            disabled={busy || !!error}
                            onClick={() => setAction(k)}
                          >
                            {actions[k]}
                          </button>
                        ))}
                    </div>
                  </section>
                  <Dispatch authority={focus.workflow.dispatch} />
                  {m.engines && (
                    <section className="panel">
                      <h2>Engine observations</h2>
                      <p>
                        Independent QA, deployment and target readback remain
                        unverified.
                      </p>
                      <h3>Workflo inspection</h3>
                      <code>{m.engines.workflo.id}</code>
                      <p>Evidence digest</p>
                      <code>
                        {m.engines.workflo.evidence.digest || "Missing"}
                      </code>
                      <h3>Handrail proposal</h3>
                      <code>{m.engines.handrail.id}</code>
                      <p>Shadow preview digest</p>
                      <code>
                        {m.engines.handrail.preview_digest || "Not observed"}
                      </code>
                      <details>
                        <summary>Source records</summary>
                        <pre>{JSON.stringify(m.engines, null, 2)}</pre>
                      </details>
                    </section>
                  )}
                </div>
                <section className="panel">
                  <h2>
                    <Clock3 />
                    Event history
                  </h2>
                  {focus.events.map((e) => (
                    <details key={e.event_id}>
                      <summary>
                        {e.sequence} · {label(e.event_type)}
                        <small>{date(e.occurred_at)}</small>
                      </summary>
                      <pre>{JSON.stringify(e, null, 2)}</pre>
                    </details>
                  ))}
                </section>
              </div>
            </>
          )}
        </article>
      </main>
      {action && (
        <Dialog
          action={action}
          mission={m}
          me={me}
          send={send}
          busy={busy}
          error={error}
          close={() => setAction("")}
        />
      )}
    </div>
  );
}
createRoot(document.getElementById("root")).render(<Console />);
