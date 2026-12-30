import React, { useEffect, useState } from "react";
import {
  Github,
  ArrowRight,
  GitCommitHorizontal,
  Workflow,
  Box,
  Radio,
  ShieldCheck,
  LockKeyhole,
  RefreshCw,
  ExternalLink,
  TriangleAlert,
  CheckCircle2,
  Plug,
} from "lucide-react";
import { Badge, Field } from "./governance";
import "./integration-health.css";

const time = (x) =>
  x
    ? new Date(x).toLocaleString("en-GB", {
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      })
    : "Waiting";
const label = (x) => x?.replaceAll("_", " ") || "Unconfirmed";
function Stage({ icon: Icon, name, value, detail }) {
  return (
    <div>
      <small>
        <Icon size={15} />
        {name}
      </small>
      <strong>{value || "Waiting"}</strong>
      <small>{detail}</small>
    </div>
  );
}
export default function IntegrationHealth({ request, me, navigate }) {
  const [data, set] = useState(null),
    [revision, reload] = useState(0),
    [error, fail] = useState(""),
    [setup, open] = useState(false),
    [busy, wait] = useState(false),
    [chosen, choose] = useState("");
  useEffect(() => {
    let active = true,
      timer;
    async function read() {
      try {
        const r = await request("integration-health");
        if (active) {
          set(r.data);
          fail("");
        }
      } catch {
        if (active) {
          set(null);
          fail("Integration status unavailable. Check your session or retry.");
        }
      } finally {
        if (active) timer = setTimeout(read, 10000);
      }
    }
    read();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [revision]);
  async function refresh() {
    wait(true);
    try {
      await request("integration-refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      choose("");
      reload((v) => v + 1);
    } catch {
      fail("Could not request a check. Verify engineer access.");
    } finally {
      wait(false);
    }
  }
  const app = data?.app,
    rows = data?.history || [],
    r = rows.find((x) => x.claim === chosen) || rows[0],
    provider = r?.provider,
    drift = r?.drift || [];
  return (
    <div className="gv dl nx-module-page nh">
      <div className="nx-page-heading">
        <div>
          <h1>Integration health</h1>
          <p>Track repository access, delivery signals and deployment drift.</p>
        </div>
        <div className="gv-actions">
          <button
            aria-label="Reload health"
            onClick={() => reload((v) => v + 1)}
          >
            <RefreshCw size={15} />
          </button>
          {app?.installation_id && me.role === "engineer" && (
            <button
              className="primary"
              disabled={busy || data.queued}
              onClick={refresh}
            >
              <Radio size={15} />
              {data.queued ? "Check queued" : "Request check"}
            </button>
          )}
        </div>
      </div>
      <div className="gv-strip">
        <LockKeyhole size={15} />
        <b>Shadow mode</b>
        <span>Read-only access</span>
        <span>No deployments</span>
        <span>Customer writes off</span>
      </div>
      {error && <p role="alert">{error}</p>}
      {data && !app && (
        <div className="gv-panel">
          <div className="gv-head">
            <h2>Connect a GitHub App</h2>
            <Badge value="not_configured" />
          </div>
          <div className="gv-block">
            <p>
              Ask your administrator to pin the GitHub App and installation in
              this managed environment. Existing revision checks stay available.
            </p>
            <button className="nh-link" onClick={() => navigate("projects")}>
              Environment registry <ArrowRight size={14} />
            </button>
          </div>
        </div>
      )}
      {app && (
        <>
          <div className="gv-panel">
            <div className="gv-head">
              <div className="nh-title">
                <Github size={20} />
                <h2>{data.repository}</h2>
              </div>
              <Badge
                value={
                  data.status === "verified" ? "access_verified" : data.status
                }
              />
            </div>
            <div className="nh-stages">
              <Stage
                icon={Plug}
                name="Installation"
                value={
                  app.installation_id ? "#" + app.installation_id : "Pending"
                }
                detail={app.slug}
              />
              <Stage
                icon={Radio}
                name="Last webhook"
                value={label(data.hook?.event)}
                detail={time(data.hook?.at)}
              />
              <Stage
                icon={Workflow}
                name="Last check"
                value={time(rows[0]?.at)}
                detail={"Poll every " + app.interval + " seconds"}
              />
              <Stage
                icon={Box}
                name="Environment"
                value={app.environment}
                detail="GitHub Deployments"
              />
            </div>
          </div>
          <div className="gv-grid">
            <section className="gv-panel">
              <div className="gv-head">
                <h2>Refresh history</h2>
                <small>
                  {rows.length} {rows.length === 1 ? "check" : "checks"}
                </small>
              </div>
              {!rows.length && (
                <div className="gv-block">
                  Waiting for the integration worker. Link a revision in GitHub
                  &amp; CI to compare deployment evidence.
                </div>
              )}
              {rows.map((x) => (
                <button
                  key={x.claim}
                  className="gv-row"
                  aria-pressed={x === r}
                  onClick={() => {
                    choose(x.claim);
                    open(false);
                  }}
                >
                  <i>
                    {x.drift.length ? (
                      <TriangleAlert size={16} />
                    ) : (
                      <CheckCircle2 size={16} />
                    )}
                  </i>
                  <span>
                    <strong>
                      {x.source?.slice(0, 12) || "Installation check"}
                    </strong>
                    <small>
                      {time(x.at)} ·{" "}
                      {x.trigger === "hook"
                        ? "Webhook"
                        : x.trigger === "request"
                          ? "Requested"
                          : "Scheduled"}
                    </small>
                  </span>
                  <Badge
                    value={x.drift[0] || (x.source ? "aligned" : "connected")}
                  />
                </button>
              ))}
              <div className="gv-block">
                <button onClick={() => navigate("integrations")}>
                  <GitCommitHorizontal size={15} />
                  GitHub &amp; CI
                  <ArrowRight size={14} />
                </button>
              </div>
            </section>
            <section className="gv-panel">
              <div className="gv-head">
                <h2>
                  {setup || !r ? "GitHub App setup" : "Evidence comparison"}
                </h2>
                {r && (
                  <button onClick={() => open(!setup)}>
                    {setup ? "View evidence" : "App setup"}
                  </button>
                )}
              </div>
              {setup || !r ? (
                <div className="gv-block">
                  <h3>1. Install on the pinned repository</h3>
                  <p>
                    Grant read access to Actions, contents, deployments and pull
                    requests.
                  </p>
                  <a
                    href={
                      "https://github.com/apps/" +
                      app.slug +
                      "/installations/new"
                    }
                    target="_blank"
                    rel="noreferrer"
                  >
                    Install GitHub App <ExternalLink size={13} />
                  </a>
                  <h3>2. Confirm the installation</h3>
                  <Field label="App ID">{app.app_id}</Field>
                  <Field label="Installation">
                    {app.installation_id || "Awaiting operator pin"}
                  </Field>
                  <h3>3. Configure signed delivery</h3>
                  <p>
                    Use JSON events and the operator-provisioned webhook secret.
                    Keep credentials out of the console.
                  </p>
                  <code>
                    {location.origin}/hooks/github/{data.binding}
                  </code>
                  <p>
                    After installation, have an operator pin the installation ID
                    and restart the managed services. Request a check to verify
                    access. Only the operator can change the configured pins.
                  </p>
                </div>
              ) : (
                <>
                  <div className="gv-block">
                    <small>Snapshot · {time(r.at)}</small>
                    <Field label="Linked revision">
                      {r.source?.slice(0, 12) || "Missing"}
                    </Field>
                    <Field label="Deployed revision">
                      {provider?.sha?.slice(0, 12) || "Unknown"}
                    </Field>
                    <Field label="Workflow">{label(r.ci)}</Field>
                    <Field label="Provider status">
                      {label(provider?.state)}
                    </Field>
                    <Field label="Prior signed check">{label(r.runtime)}</Field>
                  </div>
                  <div className="gv-block">
                    {drift.length ? (
                      <div className="nh-warn">
                        <TriangleAlert size={16} />
                        <strong>
                          {drift.includes("revision_changed")
                            ? "Deployment drift detected"
                            : "Review required"}
                        </strong>
                      </div>
                    ) : (
                      <div className="nh-title">
                        <ShieldCheck size={16} />
                        Check recorded
                      </div>
                    )}
                    <p>
                      {drift.includes("revision_changed")
                        ? "The deployed revision differs from the linked commit. Inspect the incident before proceeding."
                        : drift.length
                          ? drift.map(label).join(" · ")
                          : "This observation grants no execution authority."}
                    </p>
                    {r.mission && (
                      <button onClick={() => navigate("graph", r.mission)}>
                        Open incident graph <ArrowRight size={14} />
                      </button>
                    )}
                  </div>
                </>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
