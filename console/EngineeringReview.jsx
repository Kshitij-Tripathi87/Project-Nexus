import React, { useState } from "react";
import {
  Activity,
  LockKeyhole,
  FileCode2,
  Check,
  FlaskConical,
} from "lucide-react";
import "./engineering.css";
const titles = {
  inspect: "Inspected tier.py",
  diagnose: "Located routing defect",
  evaluate: "Evaluated alternatives",
  propose: "Proposed change",
  baseline: "Reproduced defect",
  regression: "Ran regression suite",
  matrix: "Checked HTTP behavior",
  attest: "Signed QA receipt",
};
function Timeline({ events }) {
  const trials = events.filter((x) => x.tool === "evaluate");
  return (
    <div className="er-box">
      <div className="er-bar">
        <Activity size={16} />
        Agent timeline<small>{events.length} events</small>
      </div>
      <div className="er-list">
        {events.map((e, i) => {
          if (e.tool === "evaluate" && e !== trials[0]) return null;
          return (
            <React.Fragment key={i}>
              {(i === 0 || e.tool === "baseline") && (
                <div className="er-role">
                  {i === 0 ? "Workflo" : "Separate QA process"}
                </div>
              )}
              <div className="er-event">
                <Check size={14} />
                <time title={new Date(e.at).toISOString()}>
                  +{((e.at - events[0].at) / 1000).toFixed(3)}s
                </time>
                {e.tool === "evaluate" ? (
                  <details>
                    <summary>{trials.length} alternatives</summary>
                    {trials.map((t) => (
                      <span key={t.seq}>
                        {t.detail.replace("1 mismatches", "1 mismatch")}
                      </span>
                    ))}
                  </details>
                ) : (
                  <>
                    {e.tool === "inspect"
                      ? "Inspected " + e.detail
                      : titles[e.tool]}
                    {e.tool !== "inspect" && (
                      <span>
                        {e.detail.replace(
                          "1 failing examples",
                          "1 failing example",
                        )}
                      </span>
                    )}
                  </>
                )}
              </div>
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
}
export default function EngineeringReview({ proof: p }) {
  const [full, setFull] = useState(false);
  const changed = p.lines
    .map(([tag], i) => (tag === " " ? -1 : i))
    .filter((i) => i >= 0);
  return (
    <section className="er" aria-label="Engineering review">
      <div className="er-head">
        <h2>Change verification</h2>
        <LockKeyhole size={13} />
        Shadow only
      </div>
      {p.investigation && (
        <div className="er-path">
          <FileCode2 size={15} />
          lambda_entry.py:18 → tier.py · route
          <span>Inspect + plan only · Lease {p.job.generation}</span>
        </div>
      )}
      <div className="er-grid">
        <div>
          <div className="er-box">
            <div className="er-bar">
              <FileCode2 size={16} />
              {p.file}
              <span className="er-count">
                +{p.lines.filter((l) => l[0] === "+").length}
              </span>
              <em>−{p.lines.filter((l) => l[0] === "-").length}</em>
              <button type="button" onClick={() => setFull(!full)}>
                {full ? "Changes only" : "Full file"}
              </button>
            </div>
            <div
              className="er-scroll"
              tabIndex={0}
              aria-label="Source comparison"
            >
              <div>
                {p.lines.map(([tag, a, b, line], i) =>
                  full || changed.some((j) => Math.abs(i - j) <= 4) ? (
                    <div key={i} className="er-line" data-kind={tag}>
                      <i>{a}</i>
                      <i>{b}</i>
                      <strong>{tag}</strong>
                      <span className="er-source">{line}</span>
                    </div>
                  ) : null,
                )}
              </div>
            </div>
          </div>
          <div className="er-box">
            <div className="er-bar">
              <FlaskConical size={16} />
              QA results<small>Local rehearsal</small>
            </div>
            {[
              ["Original", "Active Pro failed", "7 / 8"],
              ["Candidate", "Regression suite", "8 / 8"],
              ["HTTP", "Local service", p.matrix + " / 11"],
            ].map(([label, detail, count], i) => (
              <div className="er-row" key={label}>
                <strong>{label}</strong>
                <span>{detail}</span>
                <span
                  className="er-count"
                  style={{ color: i ? "var(--nx-good)" : "var(--nx-warn)" }}
                >
                  {count}
                </span>
              </div>
            ))}
            <details className="er-receipt">
              <summary>Signed evidence</summary>
              {["original", "candidate", "artifact", "suite", "review"].map(
                (k) => (
                  <div key={k}>
                    {k}
                    <code>{p[k]}</code>
                  </div>
                ),
              )}
              <p>
                Valid until {new Date(p.expires * 1000).toISOString()} ·
                Separate signing keys under shared administration.
              </p>
            </details>
          </div>
          <div className="er-note">
            <LockKeyhole size={15} />
            Gate B blocked · Hardware isolation remains unverified. No execution
            grant.
          </div>
        </div>
        <Timeline events={p.trace} />
      </div>
    </section>
  );
}
