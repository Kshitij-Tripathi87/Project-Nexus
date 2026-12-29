import React, { useState, useEffect } from "react";
import {
  House,
  Activity,
  ShieldCheck,
  ArrowLeft,
  Download,
  LogOut,
  RefreshCw,
  GitPullRequest,
  FileCheck2,
  CheckCircle2,
  TriangleAlert,
  Plus,
  ChevronRight,
  Layers,
  Clock3,
} from "lucide-react";
import "./demo.css";

const scenarios = {
  normal: "Normal completion",
  stale: "Stale record C",
  lost_ack: "Lost acknowledgement C",
};
const title = (s) =>
  ({
    needs_review: "Needs human",
    demo_complete: "Demo verified",
    queued: "In progress",
    awaiting_plan: "Plan review",
  })[s] || s.replaceAll("_", " ");
function Badge({ value }) {
  return <span className={"badge " + value}>{title(value)}</span>;
}
const dump = (o) => <pre>{JSON.stringify(o, null, 2)}</pre>;
function download(m) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(m, null, 2)], { type: "application/json" }),
  );
  a.download = "BUG-101-" + m.mission + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
export default function Demo({ me, request, run, busy, error, logout, Brand }) {
  const [missions, list] = useState([]),
    [m, set] = useState(null),
    [scenario, choose] = useState("normal"),
    [tab, select] = useState(0),
    [idx, pick] = useState(0),
    [filter, filterBy] = useState(0);
  async function load(id) {
    list((await request("demo")).data);
    set(id ? (await request("demo/" + id)).data : null);
  }
  useEffect(() => {
    run(() => load());
  }, []);
  useEffect(() => {
    if (m?.shadow?.state !== "queued" || error) return;
    const t = setInterval(() => run(() => load(m.mission)), 850);
    return () => clearInterval(t);
  }, [m, error]);
  function open(id) {
    run(async () => {
      await load(id);
      select(0);
      pick(0);
    });
  }
  const rows = m?.rows || [],
    p = m?.plan.fixture,
    r = rows[idx],
    approved = rows.filter((x) => x.approval).length,
    done = rows.filter((x) => x.effect === "readback_verified").length,
    unknown = rows.some((x) => x.effect === "unknown_effect"),
    active = m?.state === "queued",
    waiting = m?.state === "awaiting_plan";
  function act(action, binding = m?.digest) {
    run(async () => {
      const key = [
        m?.mission || crypto.randomUUID(),
        m?.version,
        action,
        binding?.slice(-10),
      ].join("-");
      const res = await request("demo" + (m ? "/" + m.mission : ""), {
        method: "POST",
        headers: { "Content-Type": "application/json", "Idempotency-Key": key },
        body: JSON.stringify(
          m ? { action, binding, version: m.version } : { scenario },
        ),
      });
      await load(res.data.mission);
      if (action === "approve") {
        const next = rows.findIndex((x, i) => i !== idx && !x.approval);
        if (next >= 0) pick(next);
      }
      if (action === "check") select(1);
      if (action === "apply" || action === "reconcile") pick(Math.min(done, 4));
    });
  }
  const counts = [
    missions.length,
    missions.filter((x) => x.state === "demo_complete").length,
    missions.filter((x) => x.state === "needs_review").length,
  ];
  const steps = ["Plan", "Regression", "Review", "Apply", "Readback"];
  const statuses = [
    waiting ? "Pending" : m?.state === "cancelled" ? "Cancelled" : "Accepted",
    m?.report?.qa || "Waiting",
    approved + " / 5",
    unknown ? "Unknown" : done + " confirmed",
    done + " / 5",
  ];
  return (
    <div className="shell demo">
      <aside>
        <Brand />
        <nav>
          {["Overview", "Verified demos", "Needs human"].map((label, i) => {
            const Icon = [House, FileCheck2, TriangleAlert][i];
            return (
              <button
                key={i}
                disabled={busy}
                className={filter === i ? "active" : ""}
                onClick={() => {
                  filterBy(i);
                  open();
                }}
              >
                <Icon />
                {label}
              </button>
            );
          })}
        </nav>
        <div className="foot">
          <ShieldCheck />
          Production blocked
        </div>
      </aside>
      <main>
        <header className="line">
          <strong>
            <Layers /> Nexus workspace <span> / </span> Signup service
          </strong>
          <div className="row">
            <Badge value="synthetic_demo" />
            Reviewer · {me.actor.slice(0, 8)}
            <button
              disabled={busy}
              aria-label="Refresh"
              onClick={() => run(() => load(m?.mission))}
            >
              <RefreshCw />
            </button>
            <button disabled={busy} aria-label="Sign out" onClick={logout}>
              <LogOut />
            </button>
          </div>
        </header>
        <article aria-busy={busy}>
          {error && <p role="alert">{error}</p>}
          {!m ? (
            <>
              <div className="line heading">
                <div>
                  <h1>Mission overview</h1>
                  <p>Engineering changes and operational reviews</p>
                </div>
              </div>
              <div className="grid">
                {["Missions", "Verified demos", "Needs human"].map((x, i) => (
                  <section className="panel" key={i}>
                    <h2>
                      <Activity />
                      {x}
                    </h2>
                    <strong className="metric">{counts[i]}</strong>
                  </section>
                ))}
              </div>
              <section className="panel">
                <div className="line">
                  <h2>
                    <GitPullRequest />
                    BUG-101 · Signup support tier
                  </h2>
                  <Badge value="fixture_supplied" />
                </div>
                <p>
                  Paid signups receive standard support. Check the proposed fix
                  and review five existing customer corrections.
                </p>
                <div className="row">
                  <select
                    aria-label="Scenario"
                    value={scenario}
                    onChange={(e) => choose(e.target.value)}
                  >
                    {Object.entries(scenarios).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() => act("create")}
                  >
                    <Plus />
                    Create mission
                  </button>
                </div>
              </section>
              <section className="panel">
                <h2>
                  <Clock3 />
                  Mission history
                </h2>
                {!missions.length && <p>No missions yet.</p>}
                {missions
                  .filter(
                    (x) =>
                      !filter ||
                      x.state ===
                        (filter === 1 ? "demo_complete" : "needs_review"),
                  )
                  .map((x) => (
                    <button
                      key={x.id}
                      className="history"
                      disabled={busy}
                      onClick={() => open(x.id)}
                    >
                      <span>
                        {x.intent}
                        <small>
                          {x.id.slice(0, 8)} ·{" "}
                          {new Date(x.created_at).toLocaleString()}
                        </small>
                      </span>
                      <Badge value={x.state} />
                      <ChevronRight />
                    </button>
                  ))}
              </section>
            </>
          ) : (
            <>
              <div className="line">
                <button disabled={busy} onClick={() => open()}>
                  <ArrowLeft />
                  Missions
                </button>
                <button onClick={() => download(m)}>
                  <Download />
                  Export evidence
                </button>
              </div>
              <div className="line heading">
                <div>
                  <h1>BUG-101 · Signup support tier</h1>
                  <p>
                    {scenarios[p.scenario]} · {m.mission.slice(0, 8)} · Revision{" "}
                    {m.version}
                  </p>
                </div>
                <Badge value={m.state} />
              </div>
              {m.shadow && (
                <section className="panel shadowTask">
                  <div className="line">
                    <h2>
                      <ShieldCheck />
                      Staging engine checks
                    </h2>
                    <Badge value={m.shadow.state} />
                  </div>
                  <p>
                    Accepting requests a Workflo inspection and a Handrail
                    shadow preview. Run regression then runs Workflo pytest on
                    the two supplied versions and prepares five Handrail
                    proposals. Each approval and apply affects only the
                    disposable staging database.
                  </p>
                  {m.shadow.state === "observed" && (
                    <strong>Shadow evidence received</strong>
                  )}
                  {m.shadow.state === "needs_review" && (
                    <strong>
                      Engine check blocked. Review the trace before proceeding.
                    </strong>
                  )}
                  <details>
                    <summary>Dispatch plan, engine IDs and evidence</summary>
                    {dump(m.shadow)}
                  </details>
                </section>
              )}
              <div className="flow">
                {steps.map((s, i) => (
                  <button key={s} onClick={() => select(i < 2 ? 0 : 1)}>
                    <span>
                      0{i + 1} · {s}
                    </span>
                    <strong>{statuses[i]}</strong>
                  </button>
                ))}
              </div>
              <div className="line notice" role="status">
                <div>
                  <strong>
                    {waiting
                      ? "Review the proposed change"
                      : active
                        ? !m.report
                          ? "Plan accepted"
                          : approved < 5
                            ? "Review each customer"
                            : unknown
                              ? "Unknown effect · Reconcile C before continuing"
                              : "Ready for customer " +
                                rows[done]?.preview.customer
                        : m.state === "demo_complete"
                          ? "Five synthetic readbacks verified"
                          : m.events.at(-1).detail.failed_final_readback
                            ? "Final readback changed for customer " +
                              m.events.at(-1).detail.failed_final_readback
                            : m.events.at(-1).kind === "row_stale"
                              ? "C is stale · A and B retained · D and E untouched"
                              : title(m.events.at(-1).kind)}
                  </strong>
                  <small>
                    Development fixtures · No deployment · KVM unqualified ·
                    Customer writes blocked
                  </small>
                </div>
                <div className="row">
                  {(waiting || (active && !done && !unknown)) && (
                    <button disabled={busy} onClick={() => act("cancel")}>
                      Cancel mission
                    </button>
                  )}
                  {waiting && tab === 0 && (
                    <button
                      className="primary"
                      disabled={busy}
                      onClick={() => act("accept")}
                    >
                      Accept plan
                    </button>
                  )}
                  {active &&
                    !m.report &&
                    (!m.shadow || m.shadow.state === "observed") && (
                      <button
                        className="primary"
                        disabled={busy}
                        onClick={() => act("check")}
                      >
                        Run regression
                      </button>
                    )}
                  {active && approved === 5 && (
                    <button
                      className="primary"
                      disabled={busy}
                      onClick={() =>
                        act(unknown ? "reconcile" : "apply", rows[done].digest)
                      }
                    >
                      {unknown
                        ? "Reconcile C"
                        : "Apply " + rows[done].preview.customer}
                    </button>
                  )}
                </div>
              </div>
              <div className="row tabs">
                {["Plan & QA", "Actions", "Agent trace", "Evidence"].map(
                  (x, i) => (
                    <button
                      key={x}
                      className={tab === i ? "active" : ""}
                      onClick={() => select(i)}
                    >
                      {x}
                    </button>
                  ),
                )}
              </div>
              {tab === 0 && (
                <div className="work">
                  <section className="panel">
                    <h2>
                      <GitPullRequest />
                      Paid signup regression
                    </h2>
                    <p>
                      Run paid and free checks on both versions. Preview A–E
                      individually. Apply approved rows in order, stopping on
                      uncertainty.
                    </p>
                    <pre>{p.diff}</pre>
                    <p>
                      {p.repository} · {p.origin}
                    </p>
                    {m.report && (
                      <>
                        <h2>
                          Regression checks <Badge value={m.report.qa} />
                        </h2>
                        {m.report.workflo && (
                          <details>
                            <summary>
                              Workflo pytest · baseline and candidate
                            </summary>
                            {dump(m.report.workflo)}
                          </details>
                        )}
                        {m.report.baseline.map((x, i) => (
                          <p key={i}>
                            {x.paid ? "Paid" : "Free"} · {x.actual} →{" "}
                            {m.report.candidate[i].actual} · expected{" "}
                            {x.expected}
                          </p>
                        ))}
                      </>
                    )}
                  </section>
                  <section className="panel">
                    <h2>
                      <ShieldCheck />
                      Scope · Plan v1
                    </h2>
                    <p>{p.action} · max 1 row</p>
                    <p>Standard → priority · {scenarios[p.scenario]}</p>
                    <small>
                      Expires {new Date(m.expires).toLocaleString()}
                    </small>
                    <p>Plan digest</p>
                    <code>{m.digest}</code>
                    <details>
                      <summary>Source and test identities</summary>
                      {dump(p)}
                    </details>
                  </section>
                </div>
              )}
              {tab === 1 &&
                (r ? (
                  <div className="work">
                    <section className="panel">
                      <h2>
                        <CheckCircle2 />
                        Individual repairs
                      </h2>
                      <div className="record">
                        <span>Customer</span>
                        <span>Approved</span>
                        <span>Effect</span>
                      </div>
                      {rows.map((x, i) => (
                        <button
                          aria-label={"Customer " + x.preview.customer}
                          key={i}
                          className={"record " + (idx === i ? "active" : "")}
                          onClick={() => pick(i)}
                        >
                          <strong>{x.preview.customer}</strong>
                          <span>{x.approval ? "Yes" : "No"}</span>
                          <Badge value={x.effect} />
                        </button>
                      ))}
                      <p>
                        Each row is independent. Earlier effects remain in place
                        if a later operation stops.
                      </p>
                    </section>
                    <section className="panel">
                      <h2>
                        Customer {r.preview.customer} · v{r.preview.revision}
                      </h2>
                      <p>{p.action}</p>
                      <h3>
                        {r.preview.before} → {r.preview.after}
                      </h3>
                      <p>{r.preview.policy} · 1 row</p>
                      {r.preview.native && (
                        <>
                          <p>
                            Handrail · {r.preview.native.id} · policy v
                            {r.preview.native.policy_version}
                          </p>
                          <small>Preview digest</small>
                          <code>{r.preview.native.preview_digest}</code>
                          {r.result?.receipt && (
                            <p>Edge receipt · {r.result.receipt}</p>
                          )}
                        </>
                      )}
                      <small>
                        Expires {new Date(r.preview.expires).toLocaleString()}
                      </small>
                      <p>Nexus review digest</p>
                      <code>{r.digest}</code>
                      <details>
                        <summary>Review binding & receipt</summary>
                        {dump(r)}
                      </details>
                      {active && !r.approval && (
                        <div className="row">
                          <button
                            disabled={busy}
                            onClick={() => act("reject", r.digest)}
                          >
                            Reject
                          </button>
                          <button
                            className="primary"
                            disabled={busy}
                            onClick={() => act("approve", r.digest)}
                          >
                            Approve {r.preview.customer}
                          </button>
                        </div>
                      )}
                    </section>
                  </div>
                ) : (
                  <p>Run the regression checks to prepare previews.</p>
                ))}
              {tab === 2 && (
                <section className="panel">
                  <h2>
                    <Activity />
                    Mission timeline · Scripted fixture
                  </h2>
                  {m.events.map((e) => (
                    <details key={e.seq}>
                      <summary>
                        {e.seq} · {title(e.kind)} {e.detail.customer} ·{" "}
                        {new Date(e.created_at).toLocaleTimeString()} ·{" "}
                        {e.actor.slice(0, 8)}
                      </summary>
                      {dump(e)}
                    </details>
                  ))}
                </section>
              )}
              {tab === 3 && (
                <section className="panel">
                  <h2>
                    <FileCheck2 />
                    Signed local evidence
                  </h2>
                  <p>
                    Fixture assurance only. Verify the downloaded JSON with this
                    demo’s local key.
                  </p>
                  {dump(m)}
                </section>
              )}
            </>
          )}
        </article>
      </main>
    </div>
  );
}
