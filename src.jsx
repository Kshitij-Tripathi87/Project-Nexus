import React, { useState as state, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  House,
  SendHorizontal,
  CodeXml,
  Box,
  ShieldCheck,
  Download,
  ChartNoAxesColumnIncreasing as Bars,
  Bot,
  Plug,
  CreditCard,
  Settings,
  LayoutGrid,
  ChevronDown,
  Search,
  Bell,
  Sun,
  Moon,
  CalendarDays,
  Play,
  CircleAlert,
  RefreshCw,
  CircleX,
  Clock,
  List,
  ArrowRight,
  TriangleAlert,
  ChevronRight,
  EllipsisVertical,
  Menu,
  X,
  Plus,
  Shield,
  CheckCircle2,
} from "lucide-react";
import "./style.css";
const nav = [
  "Overview",
  "Missions",
  "Projects & Repositories",
  "Environments",
  "Evidence",
  "Audit Export",
  "Analytics",
  "Agent Trace",
  "Integrations",
  "Billing & Usage",
  "Settings",
];
const icons = [
  House,
  SendHorizontal,
  CodeXml,
  Box,
  ShieldCheck,
  Download,
  Bars,
  Bot,
  Plug,
  CreditCard,
  Settings,
];
const engines = ["Workflo", "Handrail", "Nexus"];
const done = (m) => ["Verified", "Reconciled", "Cancelled"].includes(m.status);
const attention = (m) => !done(m) && m.status !== "In progress";
const format = (t, day = false) =>
  new Date(t).toLocaleString("en-US", {
    ...(day ? { month: "short", day: "numeric" } : {}),
    hour: "numeric",
    minute: "2-digit",
  });
const tone = (s) =>
  ({
    Verified: "green",
    Failed: "red",
    "Pending approval": "orange",
    "Needs review": "purple",
    Reconciled: "purple",
    "Stale preview": "orange",
    Cancelled: "gray",
  })[s] || "blue";
const age = (t) => {
  const n = Math.floor((Date.now() - t) / 60000);
  return n < 1
    ? "Just now"
    : n < 60
      ? n + "m ago"
      : n < 1440
        ? Math.floor(n / 60) + "h ago"
        : Math.floor(n / 1440) + "d ago";
};
const day = 86400000;
const dateKey = (t) => new Date(t).toISOString().slice(0, 10);
async function api(path = "", data) {
  const r = await fetch(
    "/api" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  const result = await r.json();
  if (!r.ok) throw Error(result);
  return result;
}
function download(data) {
  const link = document.createElement("a");
  link.download = "nexus-demo-" + dateKey(Date.now()) + ".json";
  link.href = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
function Logo() {
  return (
    <svg width="39" height="39" viewBox="0 0 40 40">
      <defs>
        <linearGradient id="n" x2="1" y2="1">
          <stop stopColor="#0046db" />
          <stop offset="1" stopColor="#249bff" />
        </linearGradient>
      </defs>
      <path
        fill="url(#n)"
        d="M3 9L10 4L27 21V6L31 4L37 9V31L30 36L13 19V34L9 36L3 31Z"
      />
      <path fill="#75bcff" d="M27 6L31 4L37 9L27 15Z" />
      <path fill="#0051ee" d="M3 9L10 4L37 31L30 36Z" />
    </svg>
  );
}
function Spark({ i }) {
  const color = ["#00b774", "#7940ff", "#1676ff"][i];
  const d = [
    "M0 46 Q5 39 10 42 L20 32 Q24 29 30 34 T43 32 L51 24 Q55 21 60 25 T73 21 Q79 13 86 19 T98 21 L106 13 Q110 10 116 15 T128 10 Q135 -1 139 3",
    "M0 46 L6 41 L15 44 L26 32 Q30 28 38 34 T49 32 L54 26 L60 30 L74 15 Q77 12 84 17 L94 23 Q98 24 106 17 L119 2 L128 11 L139 8",
    "M0 38 L10 32 L23 39 Q27 41 36 36 L49 26 Q53 24 61 28 T75 26 L85 20 L94 24 L105 14 L116 20 Q122 22 130 10 L139 4",
  ][i];
  return (
    <svg className="spark" viewBox="0 0 140 58">
      <defs>
        <linearGradient id={"g" + i} x2="0" y2="1">
          <stop stopColor={color} stopOpacity=".24" />
          <stop offset="1" stopColor={color} stopOpacity=".025" />
        </linearGradient>
      </defs>
      <path fill={"url(#g" + i + ")"} d={d + "V58H0Z"} />
      <path
        stroke={color}
        fill="none"
        strokeWidth="2"
        strokeLinejoin="round"
        d={d}
      />
    </svg>
  );
}
function Select({ value, values, onChange, label }) {
  return (
    <label className="select">
      {value}
      <ChevronDown size={15} />
      <select
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {values.map((v) => (
          <option key={v}>{v}</option>
        ))}
      </select>
    </label>
  );
}
function Heat({ rows, weeks, open }) {
  const [filter, F] = state("");
  const mon =
    Date.parse(dateKey(Date.now())) -
    (((new Date().getUTCDay() + 6) % 7) + 7 * (weeks - 1)) * day;
  const groups = {};
  for (const m of rows) {
    if (
      filter &&
      !(filter === "Needs attention"
        ? attention(m)
        : filter === "Reconciliation"
          ? m.status === "Reconciled"
          : m.status === filter)
    )
      continue;
    (groups[dateKey(m.created)] ??= []).push(m);
  }
  return (
    <section className="panel heat">
      <header>
        <Bars />
        <b>Mission activity</b>
        <div className="legend">
          {["Verified", "Failed", "Needs attention", "Reconciliation"].map(
            (v, i) => (
              <button
                className={filter === v ? "chosen" : ""}
                key={v}
                onClick={() => F(filter === v ? "" : v)}
              >
                <i
                  style={{
                    background: ["#127afa", "#ef3345", "#ff9224", "#8641fa"][i],
                  }}
                />
                {v}
              </button>
            ),
          )}
        </div>
      </header>
      <div
        className="calendar"
        style={{ gridTemplateColumns: "34px repeat(" + weeks + ",1fr)" }}
      >
        <span />
        {Array.from({ length: weeks }, (_, i) => (
          <strong key={i}>W{i + 1}</strong>
        ))}
        {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((s, j) => (
          <React.Fragment key={s}>
            <span>{s}</span>
            {Array.from({ length: weeks }, (_, w) => {
              const t = mon + day * (w * 7 + j),
                k = dateKey(t),
                ms = groups[k] || [];
              return (
                <button
                  key={k}
                  disabled={t > Date.now()}
                  title={k + " UTC · " + ms.length + " missions"}
                  onClick={() => open(k + " UTC", ms)}
                >
                  {[0, 1, 2, 3].map((h) => {
                    const n = ms.filter(
                      (m) =>
                        Math.floor(new Date(m.created).getUTCHours() / 6) === h,
                    ).length;
                    return (
                      <em
                        key={h}
                        style={{
                          background: n
                            ? "rgba(0,112,255," +
                              Math.min(1, 0.09 + n * 0.105) +
                              ")"
                            : undefined,
                        }}
                      />
                    );
                  })}
                </button>
              );
            })}
          </React.Fragment>
        ))}
      </div>
    </section>
  );
}
function App() {
  const [data, D] = state({ missions: [], repos: [], envs: [] }),
    [page, P] = state(0),
    [modal, M] = state(null),
    [query, Q] = state(""),
    [env, E] = state("All environments"),
    [weeks, W] = state(12),
    [dark, T] = state(localStorage.theme === "dark"),
    [menu, U] = state(false),
    [error, err] = state(""),
    [now, N] = state(Date.now()),
    [busy, B] = state(false);
  const refresh = async () => {
    D(await api());
    N(Date.now());
  };
  useEffect(() => {
    refresh().catch((e) => err(e.message));
    const timer = setInterval(() => N(Date.now()), 15000);
    const key = (e) => {
      if (e.key === "Escape") {
        M(null);
        U(false);
      }
    };
    window.addEventListener("keydown", key);
    return () => {
      clearInterval(timer);
      window.removeEventListener("keydown", key);
    };
  }, []);
  const rows = data.missions
    .filter(
      (m) =>
        (env === "All environments" || m.env === env) &&
        m.created >= now - weeks * 7 * day &&
        (
          "#" +
          m.id +
          " " +
          m.title +
          " " +
          m.repo +
          " " +
          m.status +
          " " +
          m.agent
        )
          .toLowerCase()
          .includes(query.toLowerCase()),
    )
    .map((m) =>
      m.status === "Pending approval" &&
      (m.expires ?? m.created + 900000) <= now
        ? { ...m, status: "Stale preview" }
        : m,
    );
  const live = rows.filter((m) => !done(m) && m.status !== "Failed"),
    recent = rows.filter(done),
    needs = rows
      .filter(attention)
      .sort(
        (a, b) =>
          [
            "Needs review",
            "Failed",
            "Stale preview",
            "Pending approval",
            "Plan review",
          ].indexOf(a.status) -
          [
            "Needs review",
            "Failed",
            "Stale preview",
            "Pending approval",
            "Plan review",
          ].indexOf(b.status),
      );
  const go = (i) => {
    P(i);
    Q("");
    M(null);
    U(false);
    window.scrollTo(0, 0);
  };
  const open = (title, items) => M({ title, items });
  const detail = async (m) => {
    try {
      M({
        title: "#" + m.id + "  " + m.title,
        m,
        events: await api("/" + m.id),
      });
    } catch (e) {
      err(e.message);
    }
  };
  async function submit(path, payload) {
    B(true);
    try {
      const m = await api(path, payload);
      await refresh();
      await detail(m);
    } catch (e) {
      err(e.message);
      M(null);
      await refresh();
    } finally {
      B(false);
    }
  }
  function theme() {
    localStorage.theme = dark ? "light" : "dark";
    T(!dark);
  }
  const report = () =>
    download({ demo: true, env, weeks, query, missions: rows });
  function table(items, full = false) {
    return items.length ? (
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Mission",
                "Repository",
                "Environment",
                "Engine status",
                "Final status",
                "Created",
                "Agent",
                "",
              ].map((s) => (
                <th key={s}>{s}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((m) => (
              <tr key={m.id} onClick={() => detail(m)}>
                <td>
                  <button>
                    <strong>#{m.id}</strong> {m.title}
                  </button>
                </td>
                <td>{m.repo}</td>
                <td>{m.env}</td>
                <td>
                  <i />
                  Workflo <span className="sep">|</span>{" "}
                  <i className="violet" />
                  Handrail
                </td>
                <td>
                  <span className={"pill " + tone(m.status)}>{m.status}</span>
                </td>
                <td>{format(m.created, full)}</td>
                <td>
                  <Bot size={16} /> {m.agent}
                </td>
                <td>
                  <EllipsisVertical size={15} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    ) : (
      <p>No matching missions in this period.</p>
    );
  }
  const block = (title, items, n, Icon) => (
    <section className="panel">
      <header>
        <Icon />
        <b>{title}</b>
        {n && (
          <button className="link" onClick={() => open(title, items)}>
            View all <ArrowRight size={15} />
          </button>
        )}
      </header>
      {table(items.slice(0, n || 100), title !== "Active missions")}
      {!n && items.length > 100 && (
        <button className="more" onClick={() => open(title, items)}>
          Show all {items.length}
        </button>
      )}
    </section>
  );
  const services = (
    <div className="services">
      {engines.map((name, i) => (
        <button
          className="panel service"
          key={name}
          onClick={() =>
            M({
              title: name,
              info: [
                "Workflo checks the starting tier in the local fixture. Repository access and code execution are disconnected.",
                "Handrail previews the local change and requires a decision. Approvals expire after 15 minutes.",
                "Nexus records local mission transitions and evidence in SQLite. No model provider is connected.",
              ][i],
            })
          }
        >
          <span className={"badge b" + i}>
            {i === 1 ? <Shield fill="white" /> : name[0]}
          </span>
          <div>
            <b>{name}</b>{" "}
            <span className={"pill " + (i ? "blue" : "green")}>
              {i === 2 ? "Online" : "Healthy"}
            </span>
            <small>
              Last activity: {i === 0 ? 2 : i === 1 ? 3 : 1}m ago ·{" "}
              {["v2.14.0", "v1.21.0", "v1.0.0-beta.1"][i]}
            </small>
          </div>
          <Spark i={i} />
          <span>
            {
              [
                "Code execution & verification",
                "Governed actions & approvals",
                "Orchestration & control plane",
              ][i]
            }
          </span>
        </button>
      ))}
    </div>
  );
  const verified = rows.filter((m) => m.status === "Verified"),
    failed = rows.filter((m) => m.status === "Failed"),
    review = needs.filter((m) => m.status === "Needs review"),
    pending = needs.filter((m) => m.status === "Pending approval");
  const metrics = (
    <div className="panel metrics">
      {[
        [Play, "Active missions", live],
        [CircleAlert, "Needs attention", needs],
        [
          ShieldCheck,
          "Verified outcomes",
          verified,
          Math.round(
            (100 * verified.length) / (recent.length + failed.length || 1),
          ) + "%",
        ],
        [RefreshCw, "Reconciliation required", review],
        [CircleX, "Failed missions", failed],
        [
          Bars,
          "Usage (runs)",
          rows,
          rows.length >= 1000
            ? (rows.length / 1000).toFixed(1) + "k"
            : rows.length,
        ],
        [
          Clock,
          "Approval wait time",
          pending,
          pending.length
            ? age(Math.min(...pending.map((m) => m.updated))).replace(
                " ago",
                "",
              )
            : "—",
        ],
      ].map(([Icon, label, items, value], i) => (
        <button key={label} onClick={() => open(label, items)}>
          <Icon
            color={
              ["", "darkorange", "#00ac70", "", "#ef2038"][i] || "var(--blue)"
            }
          />
          <strong>{value ?? items.length}</strong>
          {label}
          <small>
            {
              [
                live.filter((m) => m.status === "In progress").length +
                  " in progress",
                pending.length + " pending approval",
                verified.length + " verified",
                "Awaiting review",
                "Review failures",
                weeks + " week total",
                "Oldest pending",
              ][i]
            }
          </small>
        </button>
      ))}
    </div>
  );
  const heat = <Heat rows={rows} weeks={weeks} open={open} />;
  const overview = (
    <>
      {services}
      {metrics}
      <div className="split">
        {block("Active missions", live, 5, List)}
        <section className="panel attention">
          <header>
            <TriangleAlert color="darkorange" />
            <b>Needs attention</b>
            <span className="pill orange">{needs.length}</span>
          </header>
          {needs
            .filter(
              (m, i) => needs.findIndex((x) => x.status === m.status) === i,
            )
            .slice(0, 4)
            .map((m) => {
              const Icon =
                m.status === "Failed"
                  ? CircleX
                  : m.status === "Needs review"
                    ? RefreshCw
                    : m.status === "Pending approval"
                      ? CheckCircle2
                      : Clock;
              return (
                <button key={m.id} onClick={() => detail(m)}>
                  <Icon className={tone(m.status)} />
                  <div>
                    {{
                      "Needs review": "Reconciliation required",
                      Failed: "Failed QA",
                      "Pending approval": "Pending repair approval",
                    }[m.status] || m.status}
                    <small>
                      #{m.id} – {age(m.updated)}
                    </small>
                  </div>
                  <ChevronRight size={18} />
                </button>
              );
            })}
          {!needs.length && <p>No outstanding decisions.</p>}
        </section>
      </div>
      {heat}
      {block("Recent missions", recent, 3, Clock)}
    </>
  );
  const m = modal?.m;
  const action =
    m &&
    {
      "Plan review": "Accept plan",
      "In progress": "Run checks",
      Failed: "Run checks",
      "Needs review": "Run checks",
      "Stale preview": "Run checks",
      "Pending approval": "Approve repair",
    }[m.status];
  const change = (action) =>
    submit("/change", { id: m.id, version: m.version, action });
  const create = () => M({ title: "New mission", create: true });
  const secondary = () => {
    switch (page) {
      case 1:
      case 4:
      case 7:
        return block(
          nav[page],
          page === 4 ? rows.filter((m) => m.version > 1 || done(m)) : rows,
          null,
          icons[page],
        );
      case 2:
      case 3:
        return (
          <section className="panel">
            {(page === 2 ? data.repos : data.envs).map((v) => {
              const items = rows.filter((m) => [m.repo, m.env].includes(v));
              return (
                <button
                  className="option"
                  key={v}
                  onClick={() => open(v, items)}
                >
                  {v}
                  <span>{items.length} missions</span>
                  <ChevronRight />
                </button>
              );
            })}
          </section>
        );
      case 5:
        return (
          <section className="panel pad">
            <b>Export local evidence</b>
            <p>
              Download {rows.length} mission snapshots and their recorded events
              as JSON. Sample history is illustrative and unsigned.
            </p>
            <button
              className="primary"
              onClick={async () => {
                try {
                  const records = [];
                  for (const mission of rows)
                    records.push({
                      ...mission,
                      events: await api("/" + mission.id),
                    });
                  download({ demo: true, records });
                } catch (e) {
                  err(e.message);
                }
              }}
            >
              <Download /> Export audit log
            </button>
          </section>
        );
      case 6:
        return (
          <>
            {metrics}
            {heat}
          </>
        );
      case 8:
        return (
          <>
            {services}
            <p>
              Local simulation only. Engine health and trends are sample values.
              No external systems connected.
            </p>
          </>
        );
      case 9:
        return (
          <>
            {metrics}
            <section className="panel pad">
              Local demo · {rows.length} runs · No billable services connected
            </section>
          </>
        );
      case 10:
        return (
          <section className="panel pad">
            <button className="option" onClick={theme}>
              Appearance<span>{dark ? "Dark" : "Light"}</span>
              <Sun />
            </button>
            <p>Nexus Workspace · Acme Corporation · Local demo</p>
            <p>
              All environment labels represent isolated local fixtures. Service
              cards show sample telemetry.
            </p>
          </section>
        );
    }
  };
  return (
    <div className={dark ? "app dark" : "app"}>
      {menu && <div className="shade" onClick={() => U(false)} />}
      <aside className={menu ? "show" : ""}>
        <button className="brand" onClick={() => go(0)}>
          <Logo />
          Project
          <br />
          Nexus
        </button>
        {nav.map((s, i) => {
          const Icon = icons[i];
          return (
            <button
              key={s}
              className={"nav " + (page === i ? "active" : "")}
              onClick={() => go(i)}
            >
              <Icon />
              {s}
            </button>
          );
        })}
        <div className="bottom">
          <div className="system">
            <b>System Status</b>
            <div>
              <i />
              Local demo mode
            </div>
            <small>Simulated engines</small>
          </div>
          <span>v1.0.0-beta.1</span>
        </div>
      </aside>
      <main>
        <div className="top">
          <button className="mobile" aria-label="Menu" onClick={() => U(true)}>
            <Menu />
          </button>
          <button
            className="workspace"
            onClick={() =>
              M({
                title: "Nexus Workspace",
                info: "Acme Corporation · Local demo. All service telemetry and historical missions are examples. New missions run against local test records only.",
              })
            }
          >
            <LayoutGrid />
            Nexus Workspace
            <ChevronDown size={15} />
          </button>
          <button className="company" onClick={() => go(10)}>
            Acme Corporation <ChevronDown size={15} />
          </button>
          <Select
            label="Environment"
            value={env}
            values={["All environments", ...data.envs]}
            onChange={E}
          />
          <label className="search">
            <Search />
            <input
              placeholder="Search missions, repositories..."
              value={query}
              onChange={(e) => Q(e.target.value)}
            />
            {query && (
              <button onClick={() => Q("")}>
                <X />
              </button>
            )}
          </label>
          <button
            aria-label="Notifications"
            className="bell"
            onClick={() => open("Needs attention", needs)}
          >
            <Bell />
            {needs.length > 0 && <sup>{needs.length}</sup>}
          </button>
          <button aria-label="Toggle theme" className="theme" onClick={theme}>
            {dark ? <Moon /> : <Sun />}
          </button>
          <button className="avatar" onClick={() => go(10)}>
            GT
          </button>
        </div>
        <article>
          <div className="heading">
            <div>
              <h1>{nav[page]}</h1>
              <span>
                {page === 0
                  ? "Platform health and verified engineering work · Local demo"
                  : "Nexus Workspace · Local demo"}
              </span>
            </div>
            <div className="tools">
              <div>
                <CalendarDays />
                <Select
                  label="Date range"
                  value={"Last " + weeks + " weeks"}
                  values={[4, 8, 12].map((w) => "Last " + w + " weeks")}
                  onChange={(s) => W(+s.split(" ")[1])}
                />
              </div>
              {page === 1 ? (
                <button className="primary" onClick={create}>
                  <Plus /> New mission
                </button>
              ) : (
                <button onClick={report}>
                  <Download /> Export Report
                </button>
              )}
            </div>
          </div>
          {error && (
            <button className="red" onClick={() => err("")}>
              {error} ×
            </button>
          )}
          {query
            ? block("Search results", rows, null, Search)
            : page === 0
              ? overview
              : secondary()}
        </article>
      </main>
      {modal && (
        <div className="shade" onClick={() => M(null)}>
          <section
            role="dialog"
            aria-modal="true"
            aria-label={modal.title}
            className={"dialog panel " + (modal.items ? "wide" : "")}
            onClick={(e) => e.stopPropagation()}
          >
            <header>
              <b>{modal.title}</b>
              <button aria-label="Close" onClick={() => M(null)}>
                <X />
              </button>
            </header>
            {modal.items ? (
              table(modal.items, true)
            ) : (
              <div className="pad">
                {modal.info}
                {modal.create && (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      submit(
                        "/create",
                        Object.fromEntries(new FormData(e.target)),
                      );
                    }}
                  >
                    <b>Customer tier correction · Local simulation</b>
                    <p>
                      Each mission gets a test customer with a Free tier and a
                      Pro entitlement. The title labels this exercise. No
                      repository or external data is changed.
                    </p>
                    <label>
                      Mission title
                      <input
                        autoFocus
                        required
                        pattern=".*\S.*"
                        maxLength="100"
                        name="title"
                        placeholder="Correct signup tier"
                      />
                    </label>
                    {[
                      ["Repository", "repo", data.repos],
                      ["Environment", "env", data.envs],
                    ].map(([s, k, opts]) => (
                      <label key={k}>
                        {s}
                        <select name={k}>
                          {opts.map((v) => (
                            <option key={v}>{v}</option>
                          ))}
                        </select>
                      </label>
                    ))}
                    <button disabled={busy} className="primary">
                      Create mission
                    </button>
                  </form>
                )}
                {m && (
                  <>
                    <span className={"pill " + tone(m.status)}>{m.status}</span>{" "}
                    {m.repo} · {m.env}
                    <p>
                      {m.sample ? "Sample mission" : "Local mission"} ·
                      Simulated engines · No external changes
                    </p>
                    {action && (
                      <div className="plan">
                        <b>
                          {action === "Approve repair"
                            ? "Handrail repair preview"
                            : "Local exercise plan"}
                        </b>
                        <p>
                          Inspect test customer #{m.id}, compare tier with the
                          Pro entitlement, then request approval before updating
                          one record and reading it back.
                        </p>
                        {action === "Approve repair" && (
                          <p>
                            Tier <b>Free → Pro</b> · Expires{" "}
                            {format(m.expires ?? m.created + 900000)}
                          </p>
                        )}
                        <div className="tools">
                          <button
                            disabled={busy}
                            className="primary"
                            onClick={() => change(action)}
                          >
                            {action}
                          </button>
                          <button
                            disabled={busy}
                            onClick={() => change("Cancel")}
                          >
                            Cancel mission
                          </button>
                        </div>
                      </div>
                    )}
                    <h3>Evidence & agent trace</h3>
                    {modal.events.map((e) => (
                      <div className="event" key={e.version}>
                        <b>{e.action}</b> · {format(e.at, true)}
                        <small>{e.detail}</small>
                      </div>
                    ))}
                    <button
                      className="link"
                      onClick={() =>
                        download({
                          demo: true,
                          mission: m,
                          events: modal.events,
                        })
                      }
                    >
                      <Download /> Export evidence
                    </button>
                  </>
                )}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
