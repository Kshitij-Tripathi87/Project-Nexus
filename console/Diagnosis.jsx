import React, { useState, useEffect, useRef } from "react";
import { Network, ScanSearch, GitCompare, Cpu } from "lucide-react";
import "./coding.css";

export default function Diagnosis({ m, me, request, reload }) {
  const p = m.repair_lab,
    report = p.report,
    graph = report?.graph ?? p.progress?.graph,
    active = ["pending", "leased"].includes(p.state);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [selected, select] = useState("");
  const refresh = useRef(reload);
  refresh.current = reload;
  useEffect(() => {
    if (!active) return;
    const timer = setTimeout(() => refresh.current(), 1200);
    return () => clearTimeout(timer);
  }, [p, active]);
  async function send(action) {
    setBusy(true);
    setError("");
    try {
      await request("missions/" + m.mission_id + "/" + action, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      await refresh.current();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  const path = selected || graph?.ranking[0]?.path;
  const edges = graph?.edges.filter(([a, b]) => a === path || b === path) ?? [];
  const title =
    {
      PROPOSED: "Unverified proposal",
      NO_MATCH: "No match",
      REJECTED: "Patch rejected",
      BLOCKED: "Inference blocked",
    }[report?.outcome] ??
    {
      idle: "Ready",
      pending: "Queued",
      leased: p.progress?.phase === "inference" ? "Generating" : "Indexing",
      cancelled: "Cancelled",
      expired: "Expired",
      exhausted: "Retry limit reached",
    }[p.state] ??
    p.state;
  return (
    <section className="cw hist diag">
      <div className="cw-top">
        <h2>Fault investigation</h2>
        <span role="status">{title}</span>
        <small>Shadow only · No repository writes</small>
      </div>
      <div className="cw-grid">
        <div>
          <div className="cw-card">
            <div className="cw-head">
              <ScanSearch size={16} />
              Ranked locations
              <small>
                {p.repo} · {p.base.slice(0, 9)}
              </small>
            </div>
            {!graph ? (
              <div className="cw-pad">
                Scan the pinned Python source for symbols related to this
                incident. Review any proposed patch before deciding what to
                investigate next.
              </div>
            ) : (
              <div className="cw-pad">
                {graph.modules} modules · {graph.edges.length} dependency links
                {graph.ranking.slice(0, 6).map((r, i) => (
                  <button
                    className="location"
                    key={i}
                    aria-pressed={path === r.path}
                    onClick={() => select(r.path)}
                  >
                    <b>{i + 1}</b>
                    <span>
                      {r.symbol}
                      <small>
                        {r.path}:{r.line}
                      </small>
                    </span>
                    <code>{r.score.toFixed(1)}</code>
                  </button>
                ))}
              </div>
            )}
          </div>
          {graph && (
            <div className="cw-card">
              <div className="cw-head">
                <Network size={16} />
                Dependency graph<small>{edges.length} linked edges</small>
              </div>
              <div className="cw-pad">
                <strong>{path}</strong>
                {edges.length === 0 && <p>No resolved links</p>}
                {edges.map(([a, b, type], i) => (
                  <button
                    className="edge"
                    key={i}
                    onClick={() => select(a === path ? b : a)}
                  >
                    <span>
                      {a === path ? "→" : "←"} {type}
                    </span>
                    {a === path ? b : a}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
        <div>
          <div className="cw-card">
            <div className="cw-head">
              <Cpu size={16} />
              Local worker
            </div>
            <div className="cw-pad">
              Qwen2.5-Coder · 1.5B
              <p>Generation {p.generation ?? 0} · External inference off</p>
              {active && <progress aria-label="Worker active" />}
              {me.role === "reviewer" && (active || p.state === "idle") && (
                <button
                  disabled={busy}
                  onClick={() =>
                    send(active ? "cancel-investigation" : "historical-repair")
                  }
                >
                  {active ? "Cancel job" : "Start investigation"}
                </button>
              )}
              {error && <p role="alert">{error}</p>}
            </div>
          </div>
          <div className="cw-card">
            <div className="cw-head">
              <GitCompare size={16} />
              Patch review
            </div>
            <div className="cw-pad">
              Up to two files and four edits. No candidate execution.
              {report && (
                <>
                  <p>
                    {title} · {report.reason ?? report.tokens + " tokens"}
                  </p>
                  {report.patch?.changes.map((c, i) => (
                    <div key={i}>
                      <p>
                        {c.path}:{c.line}
                      </p>
                      <pre className="old">− {c.before.trimStart()}</pre>
                      <pre>+ {c.after.trimStart()}</pre>
                    </div>
                  ))}
                  <details>
                    <summary>Signed receipt digest</summary>
                    <code>{p.receipt}</code>
                  </details>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
