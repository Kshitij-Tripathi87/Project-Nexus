import React, { useState } from "react";
import {
  Network,
  FileCode2,
  GitPullRequest,
  Package,
  ClipboardCheck,
  FlaskConical,
  Server,
  ShieldCheck,
  Layers,
  ArrowRight,
} from "lucide-react";
import "./lineage.css";
const layout = {
  mission: [0, 0, Layers],
  caller: [1, 0, FileCode2],
  source: [2, 0, FileCode2],
  patch: [3, 0, GitPullRequest],
  artifact: [4, 0, Package],
  review: [0, 1, ShieldCheck],
  runtime: [1, 1, Server],
  suite: [2, 1, FlaskConical],
  qa: [4, 1, ClipboardCheck],
};
export default function Lineage({ proof: p }) {
  const [id, select] = useState("qa"),
    [all, expand] = useState(false);
  const nodes = p.graph,
    by = Object.fromEntries(nodes.map((n) => [n.id, n])),
    active = by[id] || by.qa;
  const inputs = active.parents.map((k) => by[k]),
    outputs = nodes.filter((n) => n.parents.includes(active.id));
  const { before, after } = p.paired;
  const changes = Object.keys(after).filter((k) => before[k] !== after[k]);
  return (
    <section className="lg-root" aria-label="Evidence graph">
      <div className="lg-caption">
        <Network size={18} />
        <h2>Evidence graph</h2>
        <span>{nodes.length} nodes · Shadow only</span>
      </div>
      <div className="lg-map">
        <svg
          viewBox="0 0 1000 200"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          {nodes
            .filter((n) => layout[n.id])
            .flatMap((n) =>
              n.parents.map((k) => {
                const [x, y] = layout[k],
                  [u, v] = layout[n.id];
                const a = x * 200 + 100,
                  b = y * 100 + 50,
                  c = u * 200 + 100,
                  d = v * 100 + 50;
                const path =
                  x === u || y === v
                    ? "M" + a + " " + b + " L" + c + " " + d
                    : "M" + a + " " + b + " V100 H" + c + " V" + d;
                return (
                  <path
                    key={k + n.id}
                    d={path}
                    fill="none"
                    stroke={
                      k === id || n.id === id
                        ? "var(--nx-accent)"
                        : "var(--nx-sub)"
                    }
                    strokeDasharray={n.status === "Missing" ? "4 4" : undefined}
                    strokeWidth="1.6"
                  />
                );
              }),
            )}
        </svg>
        {nodes
          .filter((n) => layout[n.id])
          .map((n) => {
            const [x, y, Icon] = layout[n.id];
            return (
              <button
                key={n.id}
                type="button"
                style={{ "--x": x + 1, "--y": y + 1 }}
                aria-pressed={active.id === n.id}
                onClick={() => select(n.id)}
              >
                <Icon size={16} />
                <span>{n.label}</span>
                <small
                  className={
                    ["Missing", "Different"].includes(n.status) ? "lg-wait" : ""
                  }
                >
                  {n.status}
                </small>
              </button>
            );
          })}
      </div>
      <div className="lg-inspect">
        <div>
          <strong>{active.label}</strong> · {active.detail}
        </div>
        {active.digest && <div className="lg-hash">{active.digest}</div>}
        <div className="lg-links">
          {[
            ["Inputs", inputs],
            ["Used by", outputs],
          ].map(
            ([label, list]) =>
              list.length > 0 && (
                <React.Fragment key={label}>
                  {label}
                  {list.map((n) => (
                    <button
                      type="button"
                      key={n.id}
                      onClick={() => select(n.id)}
                    >
                      {n.label}
                      <ArrowRight size={12} />
                    </button>
                  ))}
                </React.Fragment>
              ),
          )}
        </div>
      </div>
      <div className="lg-caption">
        <FlaskConical size={17} />
        <h2>Behavior comparison</h2>
        <button type="button" onClick={() => expand(!all)}>
          {all ? "Changes only" : "All 11 cases"}
        </button>
      </div>
      {(all ? Object.keys(after) : changes).map((k) => (
        <div className="lg-result" key={k}>
          <span>{k}</span>
          <span>{before[k]}</span>
          <ArrowRight size={14} />
          <span>{after[k]}</span>
        </div>
      ))}
      <div className="lg-foot">
        Local HTTP · {changes.length} changed ·{" "}
        {Object.keys(after).length - changes.length} unchanged · Deployment and
        review require separate evidence.
      </div>
    </section>
  );
}
