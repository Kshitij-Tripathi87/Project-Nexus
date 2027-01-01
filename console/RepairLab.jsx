import React, { useState } from "react";
import {
  FolderGit2,
  FileCode2,
  ShieldCheck,
  GitPullRequest,
  ArrowRight,
  Network,
  LockKeyhole,
  CheckCircle2,
  ClipboardCheck,
} from "lucide-react";
import "./repair-lab.css";
const labels = {
  revise: "Revision requested",
  reject: "Proposal rejected",
  endorse: "Proposal endorsed",
};
export default function RepairLab({ m, me, clock, reload, request, view }) {
  const p = m.repair_lab;
  const [note, edit] = useState(""),
    [action, choose] = useState(""),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [file, open] = useState("fees.py");
  if (!p.report || clock >= p.expires)
    return (
      <div className="rl-box rl-notice" role="status">
        Shadow analysis · {clock >= p.expires ? "Expired" : p.state}. Refresh
        this mission to check for current evidence.
      </div>
    );
  const r = p.report,
    c = r.changes[0],
    entry = r.index[file],
    order = r.ranking.length ? r.ranking : Object.keys(r.index);
  const selected = r.references.filter(
    (x) => x.caller === file || x.definition === file,
  );
  async function submit() {
    wait(true);
    fail("");
    try {
      await request("missions/" + m.mission_id + "/repair-feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, note: note.trim(), receipt: p.receipt }),
      });
      await reload();
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  const summary = (
    <div className="rl-box">
      <div className="rl-heading">
        <Network size={16} />
        Agent activity<small>Lease {p.generation}</small>
      </div>
      {[
        ["Index", order.length + " Python files · " + r.commit.slice(0, 9)],
        ["Locate", r.references.length + " direct caller · " + c.file],
        [
          "Evaluate",
          c.trace.filter((x) => x.tool === "evaluate").length + " alternatives",
        ],
        ["Propose", "One predicate changed"],
        ["Verify", p.rows.length + " static checks · separate QA key"],
      ].map(([name, value]) => (
        <div className="rl-stage" key={name}>
          <CheckCircle2 size={14} />
          <div>
            {name}
            <small>{value}</small>
          </div>
        </div>
      ))}
      <div className="rl-notice">
        <LockKeyhole size={14} />
        {r.ranking.length ? "Local TF-IDF ranking" : "Model access disabled"} ·
        No external inference
      </div>
    </div>
  );
  const feedback = (
    <div className="rl-box">
      <div className="rl-heading">
        <ClipboardCheck size={16} />
        Proposal review
      </div>
      <div className="rl-form">
        {p.decision ? (
          <>
            <strong>{labels[p.decision.action]}</strong>
            <p>{p.decision.note}</p>
            <small>
              Recorded {new Date(p.decision.recorded * 1000).toLocaleString()}
            </small>
          </>
        ) : me.role !== "reviewer" || me.actor === m.owner_id ? (
          <p>
            A separate reviewer with recent step-up authentication is required.
          </p>
        ) : (
          <>
            <label htmlFor="review-note">Review note</label>
            <textarea
              id="review-note"
              value={note}
              onChange={(e) => edit(e.target.value)}
              placeholder="What should the engineer check?"
              maxLength={400}
              rows={3}
            />
            <div className="rl-actions">
              {[
                ["endorse", "Endorse"],
                ["revise", "Request revision"],
                ["reject", "Reject"],
              ].map(([key, text]) => (
                <button
                  type="button"
                  key={key}
                  aria-pressed={action === key}
                  onClick={() => choose(key)}
                >
                  {text}
                </button>
              ))}
            </div>
            <button
              type="button"
              className="rl-save"
              disabled={busy || !action || note.trim().length < 4}
              onClick={submit}
            >
              {busy ? "Recording…" : "Record feedback"}
            </button>
            {error && <p role="alert">{error}</p>}
          </>
        )}
        <small>Feedback only. No merge, deployment or customer write.</small>
      </div>
    </div>
  );
  const qa = (
    <div className="rl-box">
      <div className="rl-heading">
        <ShieldCheck size={16} />
        Static QA<small>{p.rows.length} cases · 1 change</small>
      </div>
      <div className="rl-row">
        <span>Plan</span>
        <span>Region</span>
        <span>Original</span>
        <span>Proposed</span>
      </div>
      {p.rows.map(([tier, region, a, b]) => (
        <div
          className={"rl-row" + (a !== b ? " rl-delta" : "")}
          key={tier + region}
        >
          {[tier, region, a, b].map((t, i) => (
            <span key={i}>{t}</span>
          ))}
        </div>
      ))}
      <div className="rl-notice">
        The verifier evaluated the rule syntax. Runtime testing still requires
        an isolated runner.
      </div>
    </div>
  );
  return (
    <section className="rl">
      <div className="rl-title">
        <h2>{view === "evidence" ? "QA evidence" : "Repair investigation"}</h2>
        <span>Shadow only</span>
      </div>
      <div className="rl-layout">
        <div>
          {view === "evidence" ? (
            qa
          ) : (
            <>
              <div className="rl-box">
                <div className="rl-heading">
                  <FolderGit2 size={16} />
                  {r.root}
                  <small>{order.length} indexed files</small>
                </div>
                <div className="rl-files">
                  {order.map((name) => (
                    <button
                      key={name}
                      aria-pressed={file === name}
                      onClick={() => open(name)}
                    >
                      <FileCode2 size={14} />
                      {name}
                    </button>
                  ))}
                </div>
                <div className="rl-meta">
                  {entry.symbols.join(", ")} ·{" "}
                  {selected.length
                    ? "Direct dependency"
                    : "No direct reference"}
                  {selected.map((x) => (
                    <div key={x.line}>
                      {x.caller}:{x.line} <ArrowRight size={13} />{" "}
                      {x.definition} · {x.symbol}
                    </div>
                  ))}
                </div>
              </div>
              <div className="rl-box">
                <div className="rl-heading">
                  <GitPullRequest size={16} />
                  Proposed diff<small>{c.file}</small>
                </div>
                <div className="rl-code">
                  <div className="rl-minus">
                    −{" "}
                    {c.original.split("    return ")[1] &&
                      "return " + c.original.split("    return ")[1].trim()}
                  </div>
                  {c.source
                    .slice(c.source.indexOf("    return"))
                    .trimEnd()
                    .split("\n")
                    .map((line, i) => (
                      <div className="rl-plus" key={i}>
                        + {line.slice(4)}
                      </div>
                    ))}
                </div>
                <div className="rl-notice">
                  Plus · domestic shipping <span>charged → waived</span>
                </div>
              </div>
            </>
          )}
          <div className="rl-box">
            <div className="rl-heading">
              <ShieldCheck size={16} />
              Signed QA evidence
            </div>
            <div className="rl-fingerprint">
              Bundle SHA-256<div>{p.receipt}</div>Candidate SHA-256
              <div>{c.candidate}</div>
            </div>
          </div>
        </div>
        <div>
          {feedback}
          {summary}
        </div>
      </div>
    </section>
  );
}
