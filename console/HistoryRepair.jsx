import React, { useState, useEffect, useRef } from "react";
import { GitCompare, ScanSearch, ShieldCheck, Cpu } from "lucide-react";
import "./coding.css";

export default function HistoryRepair({ m, request, reload, me }) {
  const p = m.repair_lab,
    [index, select] = useState(null),
    [error, fail] = useState(""),
    [busy, setBusy] = useState(false);
  const refresh = useRef(reload);
  refresh.current = reload;
  const active = ["queued", "indexing", "generating", "evaluating"].includes(
    p.state,
  );
  useEffect(() => {
    if (!active) return;
    const t = setTimeout(() => refresh.current(), 1000);
    return () => clearTimeout(t);
  }, [active, p]);
  async function run() {
    setBusy(true);
    fail("");
    try {
      await request("missions/" + m.mission_id + "/historical-repair", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      await refresh.current();
    } catch (e) {
      fail(e.message);
    } finally {
      setBusy(false);
    }
  }
  const row = p.attempts[index ?? p.attempts.length - 1];
  const label = {
    idle: "Ready to investigate",
    queued: "Queued",
    indexing: "Scanning source",
    generating: "Generating patch",
    evaluating: "Comparing with upstream",
    matched: "Scoped match",
    blocked: "Blocked",
    needs_review: "Needs review",
  }[p.state];
  return (
    <section className="cw hist">
      <div className="cw-top">
        <h2>Historical repair</h2>
        <span>{label}</span>
        <small>Shadow only</small>
      </div>
      <div className="cw-grid">
        <div>
          <div className="cw-card">
            <div className="cw-head">
              <ScanSearch size={16} />
              {p.repo} · {p.base.slice(0, 9)}
              <small>
                {p.modules ? p.modules + " modules scanned" : "Pre-fix source"}
              </small>
            </div>
            {!p.sites.length ? (
              <div className="cw-pad">
                <p>
                  Find related code from the incident description, propose a
                  shared edit and compare it with the historical fix. No source
                  is executed or written.
                </p>
                {p.state === "idle" && (
                  <button
                    disabled={busy || me?.role !== "reviewer"}
                    onClick={run}
                  >
                    Investigate with Qwen
                  </button>
                )}
                {error && <p role="alert">{error}</p>}
              </div>
            ) : (
              p.sites.map((s) => (
                <div key={s.path + s.line} className="cw-parent">
                  <code>
                    {s.path}:{s.line}
                  </code>
                  <small>{s.score === 3 ? "Primary" : "Related"}</small>
                </div>
              ))
            )}
          </div>
          {row && (
            <div className="cw-card">
              <div className="cw-head">
                <GitCompare size={16} />
                Coordinated patch<small>{row.edits.length} edits</small>
              </div>
              <div className="cw-files">
                {p.attempts.map((a, i) => (
                  <button
                    key={a.receipt}
                    aria-pressed={row === a}
                    onClick={() =>
                      select(i === p.attempts.length - 1 ? null : i)
                    }
                  >
                    R{i + 1} · {a.outcome === "MATCH" ? "Matched" : "Revise"}
                  </button>
                ))}
              </div>
              {row.edits.map((e) => (
                <div key={e.path + e.line}>
                  <div className="cw-pad">
                    {e.path}:{e.line}
                  </div>
                  <pre className="old">− {e.before.trimStart()}</pre>
                  <pre>+ {e.after.trimStart()}</pre>
                </div>
              ))}
            </div>
          )}
        </div>
        <div>
          <div className="cw-card">
            <div className="cw-head">
              <Cpu size={16} />
              Local inference
            </div>
            <div className="cw-pad">
              Qwen2.5-Coder · 0.5B
              <br />
              CPU · Q4_K_M · No external inference
              <p role="status">
                {label} {p.iteration ? "· R" + p.iteration : ""} {p.error}
              </p>
              {active && <progress aria-label="Repair in progress" />}
              {row && (
                <code>
                  {row.tokens} tokens · {row.fragment}
                </code>
              )}
            </div>
          </div>
          <div className="cw-card">
            <div className="cw-head">
              <ShieldCheck size={16} />
              Independent static QA
            </div>
            <div className="cw-pad">
              {row ? (
                <>
                  <strong>{row.reason}</strong>
                  <p>Reference · {row.reference.slice(0, 10)}</p>
                  {Object.entries(row.checks).map(([k, v]) => (
                    <p key={k}>
                      {k.split("/").pop()} · {v.match ? "Matched" : "Different"}
                    </p>
                  ))}
                  <details>
                    <summary>Signed receipt digest</summary>
                    <code>{row.receipt}</code>
                  </details>
                </>
              ) : (
                "Waiting for proposal"
              )}
              <p>
                {p.repo === "click"
                  ? "Group and command defaults only. Original class guard retained."
                  : "Full parser wrapper comparison."}{" "}
                Runtime QA remains unverified.
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
