import React, { useState, useEffect, useRef } from "react";
import {
  GitBranch,
  RefreshCw,
  Box,
  Activity,
  Download,
  LockKeyhole,
  ChevronRight,
  GitCommitHorizontal,
  ArrowRight,
  ShieldCheck,
  Workflow,
  Network,
  FileCheck2,
  Server,
  ExternalLink,
} from "lucide-react";
import { Badge, Field, Modal } from "./governance";
import "./delivery.css";

const pages = {
  integrations: [
    "GitHub & CI",
    "Check a commit and GitHub Actions run against the configured repository.",
  ],
  deployments: [
    "Deployment assurance",
    "Compare the signed build with the observed runtime. Historical checks never authorize a rollout.",
  ],
  projects: [
    "Environment registry",
    "Inspect the workspace, project and environment bound to this session.",
  ],
  graph: [
    "Incident evidence graph",
    "Follow one mission through delivery checks, engine observations and independent review.",
  ],
};
const date = (x) =>
  new Date(x).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
const trim = (x) => x?.slice(0, 10) || "Missing";
const text = (x) => x.replaceAll("_", " ");
function download(data) {
  const link = document.createElement("a");
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  link.href = url;
  link.download = "incident-" + data.record.mission.id + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
function Node({ icon: Icon, label, value, meta }) {
  return (
    <div className="dl-node">
      <small>
        <Icon size={14} />
        {label}
      </small>
      <strong>{value || "Not observed"}</strong>
      <small>{meta}</small>
    </div>
  );
}
function Graph({ doc, navigate, title }) {
  const {
    mission: m,
    delivery: d,
    finding,
    workflo,
    handrail,
    feedback,
    runs,
  } = doc.record;
  return (
    <>
      <div className="gv-panel">
        <div className="gv-head">
          <h2>{title || "Incident"}</h2>
          <Badge value={m.state} />
        </div>
        <div className="dl-map">
          <div className="dl-root">
            <GitBranch size={17} />
            <div>
              <strong>Mission · {m.id.slice(0, 8)}</strong>
              <small>
                Revision {m.version} · Plan {trim(m.plan_digest.slice(7))}
              </small>
            </div>
          </div>
          <div className="dl-lanes">
            <section>
              <Node
                icon={GitCommitHorizontal}
                label="GitHub source"
                value={d?.source_sha.slice(0, 12)}
                meta={d?.repository || "No linked revision"}
              />
              <Node
                icon={Workflow}
                label="Continuous integration"
                value={d?.ci}
                meta={d ? "Run #" + d.run_id : "No workflow linked"}
              />
              <Node
                icon={Box}
                label="Deployment assurance"
                value={text(finding)}
                meta={d?.runtime?.deployment || "No runtime identity"}
              />
            </section>
            <section>
              <Node
                icon={Activity}
                label="Workflo"
                value={workflo}
                meta="Stored investigation"
              />
              <Node
                icon={ShieldCheck}
                label="Handrail"
                value={handrail}
                meta="Shadow preview"
              />
              <Node
                icon={FileCheck2}
                label="Independent feedback"
                value={feedback}
                meta="No business authorization"
              />
            </section>
          </div>
        </div>
      </div>
      <div className="gv-panel">
        <div className="gv-head">
          <h2>Observer evidence · {runs.length}</h2>
          <small>Latest 50</small>
        </div>
        {runs.length ? (
          runs.map((r) => (
            <button
              key={r.id}
              className="gv-row"
              onClick={() => navigate("evidence", r.id)}
            >
              <i>
                <FileCheck2 size={16} />
              </i>
              <span>
                <strong>{r.capability}</strong>
                <small>
                  {r.plan_digest === m.plan_digest
                    ? "Current plan"
                    : "Earlier plan"}{" "}
                  · {r.decision || "No feedback"}
                </small>
              </span>
              <Badge value={r.status} />
              <ChevronRight size={13} />
            </button>
          ))
        ) : (
          <div className="gv-empty">No consumed grants for this mission.</div>
        )}
        <div className="gv-block">
          <h2>Snapshot</h2>
          <Field label="Generated">{date(doc.issued_at)}</Field>
          <Field label="Signer">{doc.key_id}</Field>
          <Field label="Digest">{doc.record_digest}</Field>
          <small>
            Branches share a mission. They do not prove that Workflo tested this
            commit.
          </small>
          <button onClick={() => navigate("deployments", m.id)}>
            Deployment checks <ArrowRight size={14} />
          </button>
        </div>
      </div>
    </>
  );
}
function Report({ d, deploy, navigate }) {
  const repo = "https://github.com/" + d.repository;
  return (
    <>
      <div className="gv-head">
        <h2>{deploy ? "Delivery check" : "Source provenance"}</h2>
        <Badge value={deploy ? d.finding : d.ci} />
      </div>
      <div className="gv-block">
        <h3>{d.repository}</h3>
        <Field label="Source SHA">{d.source_sha}</Field>
        <Field label="Workflow">
          {d.workflow_id} · attempt {d.attempt}
        </Field>
        <Field label="Checked">{date(d.observed_at)}</Field>
        <div className="dl-links">
          {[
            ["Commit", "commit/" + d.source_sha],
            ...(d.pull_number
              ? [["PR #" + d.pull_number, "pull/" + d.pull_number]]
              : []),
            ["Run #" + d.run_id, "actions/runs/" + d.run_id],
          ].map(([name, path]) => (
            <a
              key={name}
              href={repo + "/" + path}
              target="_blank"
              rel="noreferrer"
            >
              {name} <ExternalLink size={12} />
            </a>
          ))}
        </div>
      </div>
      <div className="gv-block">
        <h2>Artifact comparison</h2>
        <Field label="CI">
          <Badge value={d.ci} />
        </Field>
        <Field label="Signed build">{d.build?.digest || "Missing"}</Field>
        <Field label="Runtime">{d.runtime?.digest || "Missing"}</Field>
        <Field label="Deployment">
          {d.runtime?.deployment || "Unconfirmed"}
        </Field>
        <Field label="Health">
          {d.runtime?.healthy === true
            ? "Healthy"
            : d.runtime?.healthy === false
              ? "Unhealthy"
              : "Unknown"}
        </Field>
        <div className="dl-result">
          <LockKeyhole size={15} /> {text(d.finding)} · shadow only
        </div>
        <Field label="Plan">{d.plan_digest}</Field>
        <small>Mission v{d.mission_version} · Result at collection time</small>
        <button onClick={() => navigate("graph", d.mission)}>
          Open incident graph <ArrowRight size={14} />
        </button>
      </div>
    </>
  );
}
export default function Delivery({ request, page, me, navigate, anchor }) {
  const graph = page === "graph",
    env = page === "projects",
    deploy = page === "deployments";
  const [title, subtitle] = pages[page];
  const [data, set] = useState(null),
    [doc, show] = useState(null),
    [err, fail] = useState(""),
    [busy, wait] = useState(false),
    [modal, open] = useState(false),
    [mid, select] = useState(anchor),
    [chosen, pick] = useState(""),
    [tick, reload] = useState(0);
  const retry = useRef({});
  const source = data?.env.source,
    site = data?.env;
  const list = data?.rows.filter((x) => !mid || x.mission === mid) || [],
    current = list.find((x) => x.id === chosen) || list[0];
  const mission = mid || data?.missions[0]?.mission_id;
  const can = me.enabled && me.role === "engineer";
  useEffect(() => {
    let live = true;
    set(null);
    fail("");
    async function load() {
      const get = async (p) => (await request(p)).data;
      const [sites, rows, missions] = await Promise.all([
        get("environments"),
        get("deployments"),
        get("missions?limit=100&order=created_desc"),
      ]);
      if (anchor && !missions.some((x) => x.mission_id === anchor))
        missions.unshift(await get("missions/" + anchor));
      if (live) set({ env: sites[0], rows, missions });
    }
    load().catch((e) => {
      if (live) fail(e.message);
    });
    return () => {
      live = false;
    };
  }, [tick]);
  useEffect(() => {
    if (!graph || !mission || !data) return;
    let live = true;
    show(null);
    fail("");
    request("missions/" + mission + "/incident-graph")
      .then((r) => {
        if (live) show(r.data);
      })
      .catch((e) => {
        if (live) fail(e.message);
      });
    return () => {
      live = false;
    };
  }, [mission, data]);
  async function submit(e) {
    e.preventDefault();
    wait(true);
    fail("");
    try {
      const f = new FormData(e.currentTarget),
        mid = f.get("mission");
      const m = data.missions.find((x) => x.mission_id === mid);
      const body = {
        source_sha: f.get("sha").trim(),
        run_id: Number(f.get("run")),
        mission_version: m.version,
      };
      if (f.get("pr")) body.pull_number = Number(f.get("pr"));
      for (const role of ["build", "runtime"]) {
        const file = f.get(role);
        if (file?.size) {
          if (file.size > 4096) throw Error("Proof exceeds 4 KB");
          body[role] = JSON.parse(await file.text());
        }
      }
      const query = mid + JSON.stringify(body);
      if (retry.current.query !== query)
        retry.current = { query, key: crypto.randomUUID() };
      const saved = await request("missions/" + mid + "/delivery", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": retry.current.key,
        },
        body: JSON.stringify(body),
      });
      retry.current = {};
      open(false);
      pick(saved.data.id);
      select(mid);
      reload((v) => v + 1);
    } catch (e) {
      fail(e instanceof SyntaxError ? "Invalid proof JSON." : e.message);
    } finally {
      wait(false);
    }
  }
  return (
    <div className="gv p3 dl nx-module-page">
      <div className="nx-page-heading">
        <div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        <div className="gv-actions">
          <button
            disabled={busy}
            aria-label="Refresh records"
            onClick={() => reload((v) => v + 1)}
          >
            <RefreshCw size={14} />
          </button>
          {graph ? (
            doc &&
            doc.record.mission.id === mission &&
            data && (
              <button className="primary" onClick={() => download(doc)}>
                <Download size={14} />
                Export graph
              </button>
            )
          ) : env ? (
            <button onClick={() => navigate("integrations")}>
              GitHub & CI <ArrowRight size={14} />
            </button>
          ) : source && can && mission ? (
            <button
              className="primary"
              onClick={() => {
                fail("");
                open(true);
              }}
            >
              <GitBranch size={15} />
              Check revision
            </button>
          ) : null}
        </div>
      </div>
      {err && !modal && <p role="alert">{err}</p>}
      {site ? (
        <>
          <div className="gv-strip">
            <LockKeyhole size={15} />
            <b>Shadow mode</b>
            <span>{site.environment}</span>
            <span>No deployments</span>
            <span>Customer writes off</span>
          </div>
          {!env && (
            <div className="dl-filter">
              <select
                aria-label="Filter by mission"
                value={graph ? mission || "" : mid}
                onChange={(e) => select(e.target.value)}
              >
                {!graph && <option value="">All missions</option>}
                {data.missions.map((x) => (
                  <option key={x.mission_id} value={x.mission_id}>
                    {x.intent} · {x.mission_id.slice(0, 8)}
                  </option>
                ))}
              </select>
              {!graph && <small>Latest 100 checks</small>}
            </div>
          )}
          {env ? (
            <div className="gv-grid">
              <div className="gv-panel">
                <div className="gv-head">
                  <h2>Active binding</h2>
                  <Badge value="shadow" />
                </div>
                <div className="gv-block">
                  <h3>
                    {site.workspace} / {site.project}
                  </h3>
                  <div className="dl-env">
                    <Server size={19} />
                    <div>
                      <strong>{site.environment}</strong>
                      <small>Current session scope</small>
                    </div>
                  </div>
                  {Object.entries(site.scope).map(([k, v]) => (
                    <Field key={k} label={k}>
                      {v}
                    </Field>
                  ))}
                  <Field label="binding">{site.binding_id}</Field>
                </div>
              </div>
              <div className="gv-panel">
                <div className="gv-head">
                  <h2>Trust configuration</h2>
                </div>
                <div className="gv-block">
                  <Field label="Repository">
                    {source?.repository || "Unconfigured"}
                  </Field>
                  <Field label="Workflow">
                    {source?.workflow_id || "Unconfigured"}
                  </Field>
                  <Field label="Build key">
                    {source?.builder || "Not pinned"}
                  </Field>
                  <Field label="Observer key">
                    {source?.observer || "Not pinned"}
                  </Field>
                  <small>
                    Changing a binding requires administrator configuration. No
                    execution permissions are issued here.
                  </small>
                </div>
              </div>
            </div>
          ) : graph ? (
            !mission ? (
              <div className="gv-empty">
                Create a mission to see its evidence.
              </div>
            ) : doc?.record.mission.id === mission ? (
              <div className="gv-grid">
                <Graph
                  {...{ doc, navigate }}
                  title={
                    data.missions.find((x) => x.mission_id === mission)?.intent
                  }
                />
              </div>
            ) : (
              !err && <p>Loading evidence…</p>
            )
          ) : (
            <div className="gv-grid">
              <div>
                <div className="gv-panel">
                  <div className="gv-head">
                    <h2>{deploy ? "Environment" : "GitHub Actions"}</h2>
                    <Badge value={source ? "configured" : "offline"} />
                  </div>
                  <div className="gv-block">
                    <div className="dl-env">
                      <Network size={19} />
                      <div>
                        <strong>
                          {deploy
                            ? site.environment
                            : source?.repository || "No repository configured"}
                        </strong>
                        <small>
                          {source
                            ? "Workflow " + source.workflow_id + " · Read only"
                            : "Configure a pinned repository and workflow on the server."}
                        </small>
                      </div>
                    </div>
                    <Field label="Proof sources">
                      {source?.builder && source?.observer
                        ? "Two keys pinned"
                        : "Independent keys incomplete"}
                    </Field>
                    {source && !mission && (
                      <small>Create a mission to check a revision.</small>
                    )}
                  </div>
                </div>
                <div className="gv-panel">
                  <div className="gv-head">
                    <h2>Check history · {list.length}</h2>
                    <small>Newest first</small>
                  </div>
                  <div className="gv-list">
                    {list.map((d) => (
                      <button
                        key={d.id}
                        className="gv-row"
                        aria-pressed={current.id === d.id}
                        onClick={() => pick(d.id)}
                      >
                        <i>
                          <Box size={17} />
                        </i>
                        <span>
                          <strong>{d.repository}</strong>
                          <small>
                            {trim(d.source_sha)} · {date(d.observed_at)}
                          </small>
                        </span>
                        <Badge value={deploy ? d.finding : d.ci} />
                        <ChevronRight size={14} />
                      </button>
                    ))}
                  </div>
                  {!list.length && (
                    <div className="gv-empty">
                      No recorded checks for this scope.
                    </div>
                  )}
                </div>
              </div>
              <div className="gv-panel">
                {current ? (
                  <Report d={current} {...{ deploy, navigate }} />
                ) : (
                  <div className="gv-empty">
                    Select a revision check to inspect its evidence.
                  </div>
                )}
              </div>
            </div>
          )}
        </>
      ) : (
        !err && <p>Opening workspace…</p>
      )}
      {modal && (
        <Modal close={() => !busy && open(false)}>
          <form className="gv-form" onSubmit={submit}>
            <h2 id="gv-title">Check revision</h2>
            <small>{source.repository} · Read only</small>
            <label>
              Mission
              <select name="mission" defaultValue={mission}>
                {data.missions.map((m) => (
                  <option key={m.mission_id} value={m.mission_id}>
                    {m.intent} · v{m.version}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Commit SHA
              <input
                name="sha"
                required
                pattern="[a-f0-9]{40}([a-f0-9]{24})?"
              />
            </label>
            <label>
              Workflow run ID
              <input name="run" required pattern="[1-9][0-9]*" />
            </label>
            <label>
              Pull request (optional)
              <input name="pr" pattern="[1-9][0-9]*" />
            </label>
            <details>
              <summary>Signed proof files (optional)</summary>
              <label>
                Build statement
                <input type="file" name="build" accept=".json" />
              </label>
              <label>
                Runtime statement
                <input type="file" name="runtime" accept=".json" />
              </label>
            </details>
            {err && <p role="alert">{err}</p>}
            <div className="gv-actions">
              <button disabled={busy} type="button" onClick={() => open(false)}>
                Cancel
              </button>
              <button disabled={busy} className="primary">
                {busy ? "Checking…" : "Read GitHub"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
