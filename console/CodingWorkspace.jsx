import React, { useState, useEffect, useRef } from "react";
import {
  Activity,
  FileCode2,
  GitCompare,
  Search,
  ShieldCheck,
  LockKeyhole,
  ArrowRight,
  FolderGit2,
} from "lucide-react";
import "./coding.css";
function Source({ title, text, peer, mode }) {
  const lines = text.trimEnd().split("\n"),
    other = peer?.split("\n") || [];
  return (
    <div className="cw-source">
      <div className="cw-label">{title}</div>
      {lines.map((line, i) => (
        <div
          className={"cw-line " + (peer && !other.includes(line) ? mode : "")}
          key={i}
        >
          <span>{i + 1}</span>
          <span>{line || " "}</span>
        </div>
      ))}
    </div>
  );
}
function Events({ base, request, revision }) {
  const [events, set] = useState([]),
    [status, show] = useState("Connecting");
  useEffect(() => {
    const ctl = new AbortController();
    let cursor = 0;
    async function listen() {
      while (!ctl.signal.aborted) {
        try {
          const stream = await request(base + "/agent-stream?after=" + cursor, {
            stream: true,
            signal: ctl.signal,
          });
          const reader = stream
            .pipeThrough(new TextDecoderStream())
            .getReader();
          let pending = "";
          show("Connected");
          while (!ctl.signal.aborted) {
            const { done, value } = await reader.read();
            if (done) break;
            pending += value;
            const list = pending.split("\n\n");
            pending = list.pop();
            for (const frame of list) {
              const line = frame
                .split("\n")
                .find((l) => l.startsWith("data: "));
              if (!line) continue;
              const event = JSON.parse(line.slice(6));
              if (event.id <= cursor) continue;
              cursor = event.id;
              set((xs) => [...xs, event].slice(-64));
            }
          }
        } catch (e) {
          if (ctl.signal.aborted) return;
          show("Reconnecting");
          if (e.status === 401 || e.status === 403) return;
        }
        await new Promise((resolve) => setTimeout(resolve, 500));
      }
    }
    listen();
    return () => ctl.abort();
  }, [base]);
  const current = events.filter((e) => e.revision === revision);
  return (
    <div className="cw-card">
      <div className="cw-head">
        <Activity size={15} />
        Agent stream<small>{status}</small>
      </div>
      <div className="cw-events">
        {current.map((e) => (
          <div key={e.id}>
            <i />
            <div>
              {e.role}
              <small>{e.message}</small>
            </div>
            <time>{new Date(e.at).toISOString().slice(11, 19)}</time>
          </div>
        ))}
        {!current.length && <p>Waiting for events</p>}
      </div>
    </div>
  );
}
function Evaluation({ p }) {
  const [all, show] = useState(false);
  const deltas = p.rows.filter((row) => row[3] !== row[4]);
  return (
    <div className="cw-card">
      <div className="cw-head">
        <ShieldCheck size={16} />
        Independent static QA<small>{p.rows.length} comparisons</small>
      </div>
      <div className="nn-metrics">
        {[
          [p.report.changes.length, "Files verified"],
          [deltas.length, "Intended changes"],
          [p.rows.length - deltas.length, "Preserved"],
        ].map(([value, label]) => (
          <div key={label}>
            <strong>{value}</strong>
            <small>{label}</small>
          </div>
        ))}
      </div>
      <div className="cw-table nn-cases">
        {[
          ["Module", "Plan", "Region", "Before", "After"],
          ...(all ? p.rows : deltas),
        ].map((row, i) => (
          <div key={i} className={i && row[3] !== row[4] ? "cw-add" : ""}>
            {row.map((v, j) => (
              <span key={j}>{v}</span>
            ))}
          </div>
        ))}
      </div>
      <div className="cw-parent">
        No candidate execution
        <button onClick={() => show(!all)}>
          {all ? "Only changes" : "All 40 cases"}
        </button>
      </div>
    </div>
  );
}
function Review({ p, base, request, reload, allowed }) {
  const [action, pick] = useState(""),
    [note, edit] = useState(""),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  async function send() {
    wait(true);
    try {
      await request(base + "/repair-feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ receipt: p.receipt, note: note.trim(), action }),
      });
      await reload();
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  return (
    <div className="cw-card">
      <div className="cw-head">
        <ShieldCheck size={16} />
        Review proposal<small>R{p.revision}</small>
      </div>
      <div className="cw-review">
        {p.decision ? (
          <>
            <strong>
              {p.decision.action === "endorse" ? "Endorsed" : "Rejected"}
            </strong>
            <p>{p.decision.note}</p>
          </>
        ) : !allowed ? (
          <p>A separate reviewer is required.</p>
        ) : (
          <>
            <div className="cw-choices">
              {[
                ["endorse", "Endorse"],
                ...(p.templates.length ? [["revise", "Revise"]] : []),
                ["reject", "Reject"],
              ].map(([key, title]) => (
                <button
                  key={key}
                  aria-pressed={action === key}
                  onClick={() => {
                    pick(key);
                    edit(
                      key === "revise" && !p.report.model ? p.templates[0] : "",
                    );
                  }}
                >
                  {title}
                </button>
              ))}
            </div>
            {action === "revise" && p.report.model ? (
              <>
                <textarea
                  rows={3}
                  aria-label="Revision instruction"
                  placeholder="Ask to check the location before the plan"
                  value={note}
                  maxLength={250}
                  onChange={(e) => edit(e.target.value)}
                />
                <small>
                  One revision · Change check order in both rules. Eligibility
                  stays fixed.
                </small>
              </>
            ) : action === "revise" ? (
              <select
                aria-label="Revision instruction"
                value={note}
                onChange={(e) => edit(e.target.value)}
              >
                {p.templates.map((t) => (
                  <option key={t}>{t}</option>
                ))}
              </select>
            ) : (
              <textarea
                rows={2}
                aria-label="Review note"
                placeholder="Add a review note"
                maxLength={400}
                value={note}
                onChange={(e) => edit(e.target.value)}
              />
            )}
            <button
              className="cw-primary"
              disabled={busy || !action || note.trim().length < 4}
              onClick={send}
            >
              {busy
                ? "Saving…"
                : action === "revise"
                  ? "Generate revision"
                  : "Record feedback"}
              <ArrowRight size={14} />
            </button>
            {error && <p role="alert">{error}</p>}
          </>
        )}
        <small>Feedback only · No deployment or writes</small>
      </div>
    </div>
  );
}
export default function CodingWorkspace({
  m,
  me,
  request,
  reload,
  clock,
  view,
}) {
  const p = m.repair_lab,
    r = p.report,
    base = "missions/" + m.mission_id;
  const [file, open] = useState("fees.py"),
    [query, type] = useState(""),
    [hits, update] = useState(null),
    [compare, swap] = useState(true);
  const refresh = useRef(reload);
  refresh.current = reload;
  useEffect(() => {
    if (!["leased", "pending"].includes(p.state)) return;
    const t = setTimeout(() => refresh.current(), 600);
    return () => clearTimeout(t);
  }, [p]);
  useEffect(() => {
    if (!query.trim()) {
      update(null);
      return;
    }
    const ctl = new AbortController();
    const t = setTimeout(
      () =>
        request(base + "/code-search?q=" + encodeURIComponent(query.trim()), {
          signal: ctl.signal,
        })
          .then((x) => update(x.data))
          .catch(() => {
            if (!ctl.signal.aborted) update([]);
          }),
      170,
    );
    return () => {
      clearTimeout(t);
      ctl.abort();
    };
  }, [base, query, p.receipt]);
  if (clock >= p.expires)
    return <p role="alert">This proposal has expired. Refresh the mission.</p>;
  const c = r?.changes.find((x) => x.file === file) || r?.changes[0],
    prior = compare && (p.previous_files?.[file] || p.previous),
    files = hits || Object.keys(r?.index || {}).map((path) => ({ path })),
    evidence = view === "evidence";
  return (
    <section className="cw" aria-label="Coding workspace">
      <div className="cw-top">
        <h2>{evidence ? "Verification" : "Coding workspace"}</h2>
        <span>Patch {p.revision}</span>
        <small>
          <LockKeyhole size={13} />
          Shadow only
        </small>
      </div>
      {r?.model && (
        <div className="nn-banner">
          <span>Local neural decoder</span>
          <small>
            {r.changes.length} files changed · {r.micros.toLocaleString()} µs
            inference and scope checks
          </small>
          <small>Model {r.model.slice(0, 10)}</small>
        </div>
      )}
      <div className="cw-grid">
        <div>
          {!r ? (
            <div className="cw-card cw-pad">Patch · {p.state}</div>
          ) : (
            <>
              {!evidence && (
                <div className="cw-card">
                  <div className="cw-head">
                    <FolderGit2 size={16} />
                    {r.root}
                    <small>{r.commit.slice(0, 9)}</small>
                  </div>
                  <div className="cw-search">
                    <Search size={15} />
                    <input
                      type="search"
                      value={query}
                      onChange={(e) => type(e.target.value)}
                      maxLength={200}
                      aria-label="Search repository"
                      placeholder="Search files by concept or symbol"
                    />
                  </div>
                  <div className="cw-files">
                    {files.map(({ path, reason }) => (
                      <button
                        key={path}
                        aria-pressed={file === path}
                        onClick={() => open(path)}
                      >
                        <FileCode2 size={15} />
                        {path}
                        {reason && <small>{reason}</small>}
                      </button>
                    ))}
                    {!files.length && <small>No matching files</small>}
                  </div>
                </div>
              )}
              {evidence && r.model ? (
                <Evaluation p={p} />
              ) : evidence ? (
                <div className="cw-card">
                  <div className="cw-head">
                    <ShieldCheck size={16} />
                    Static verification<small>{p.rows.length} cases</small>
                  </div>
                  <div className="cw-table">
                    {[
                      "Plan Region Original Candidate".split(" "),
                      ...p.rows,
                    ].map((row, i) => (
                      <div
                        key={i}
                        className={i && row[2] !== row[3] ? "cw-add" : ""}
                      >
                        {row.map((v, j) => (
                          <span key={j}>{v}</span>
                        ))}
                      </div>
                    ))}
                  </div>
                  <div className="cw-pad">
                    Static checks only. Execution requires a qualified runner.
                  </div>
                </div>
              ) : (
                <div className="cw-card">
                  <div className="cw-head">
                    <GitCompare size={16} />
                    {file}
                    <small>{r.index[file].symbols.join(", ")}</small>
                  </div>
                  {file === c.file ? (
                    <>
                      {p.previous && (
                        <div className="cw-parent">
                          {p.instruction}
                          <button onClick={() => swap(!compare)}>
                            {compare ? "Compare original" : "Compare R1"}
                          </button>
                        </div>
                      )}
                      <div className="cw-split">
                        <Source
                          title={prior ? "Revision 1" : "Original"}
                          text={prior || c.original}
                          peer={c.source}
                          mode="cw-remove"
                        />
                        <Source
                          title={"Revision " + p.revision}
                          text={c.source}
                          peer={prior || c.original}
                          mode="cw-add"
                        />
                      </div>
                    </>
                  ) : (
                    <Source title="Committed source" text={r.sources[file]} />
                  )}
                  <div className="cw-pad">
                    {r.references
                      .filter((x) => x.definition === file || x.caller === file)
                      .map((x) => (
                        <span
                          style={{ display: "block" }}
                          key={x.definition + x.line}
                        >
                          {x.caller}:{x.line} → {x.definition} · {x.symbol}
                        </span>
                      ))}
                  </div>
                </div>
              )}
              <div className="cw-card">
                <div className="cw-head">
                  <ShieldCheck size={16} />
                  Signed evidence<small>{p.rows.length} static checks</small>
                </div>
                <div className="cw-proof">
                  {[
                    ["Receipt", p.receipt],
                    ["Parent", p.parent],
                    ...(r.model
                      ? r.changes.map((item) => [item.file, item.candidate])
                      : [["Candidate", c.candidate]]),
                  ]
                    .filter((x) => x[1])
                    .map(([k, v]) => (
                      <div key={k}>
                        <span>{k}</span>
                        <span>{v}</span>
                      </div>
                    ))}
                </div>
              </div>
            </>
          )}
        </div>
        <div>
          {r && (
            <Review
              key={p.receipt}
              {...{ p, base, request, reload }}
              allowed={me.role === "reviewer" && me.actor !== m.owner_id}
            />
          )}
          <Events {...{ base, request }} revision={p.revision} />
        </div>
      </div>
    </section>
  );
}
