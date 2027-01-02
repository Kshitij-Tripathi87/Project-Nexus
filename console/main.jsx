import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  House,
  Play,
  FileCheck2,
  ShieldCheck,
  RefreshCw,
  Plus,
  Download,
  LogOut,
  Search,
  ArrowLeft,
  Activity,
  Clock3,
  TriangleAlert,
  X,
  Layers,
} from "lucide-react";
import "./style.css";
import Demo from "./demo";
import Identity from "./identity";
import History, {initialHistory} from "./history";
import NexusWorkspace from "./workspace";
import "./workspace.css";
import Incident from "./incident";
import {locationFor,readRoute,section} from "./routes";
import "./incident.css";
import "./precision.css";

function recoveryKey(me) {
  const s = me.scope;
  return ["nexus-intake",s.tenant,s.workspace,s.project,s.environment,me.actor].join(".");
}

const label = (value) => value.replaceAll("_", " ");
const date = (value) => new Date(value).toLocaleString();
const short = (id) => id.slice(0, 8);
const names = ["Command Center", "All missions", "Needs attention", "Shadow review"];
const actions = {
  investigation: "Link GitHub evidence",
  create: "New mission",
  replan: "Revise plan",
  "plan/accept": "Accept plan",
  cancel: "Cancel mission",
};
function Brand() {
  return (
    <strong className="brand">
      <b>N</b>Project Nexus
    </strong>
  );
}
function State({ value }) {
  return <span className={"badge " + value}>{label(value)}</span>;
}
const toolLabels = {
  workflo: "Request Workflo inspection",
  handrail: "Request Handrail shadow preview",
  readback: "Read Workflo inspection",
  proposal_read: "Read Handrail proposal",
};
function Dispatch({ authority }) {
  if (!authority) return null;
  return (
    <section className="panel">
      <h2>
        <ShieldCheck />
        Dispatch limits
      </h2>
      <p>
        {authority.reserved_calls} of {authority.max_calls} calls reserved
      </p>
      <ol>
        {authority.tools.map((tool, index) => (
          <li key={tool}>
            {toolLabels[tool]}
            {index < authority.reserved_calls ? " · Reserved" : ""}
          </li>
        ))}
      </ol>
      <p>
        Maximum {authority.max_seconds} seconds. No delegation or filesystem
        access.
      </p>
      {authority.grant_digest && (
        <>
          <p>Grant expiry · {date(authority.expires_at)}</p>
          <code>{authority.grant_digest}</code>
          <small>
            Reservations precede engine requests. Check engine observations for
            results.
          </small>
        </>
      )}
    </section>
  );
}
const evidenceFields = [
  ["repository", "GitHub repository", "owner/repository"],
  ["source_sha", "Source SHA", "40 lowercase hexadecimal characters"],
  ["ci_run", "GitHub Actions run ID", "Numeric run ID"],
  ["ci_result", "CI result", ["unknown", "passed", "failed"]],
  ["artifact_digest", "Build artifact digest", "sha256:..."],
  ["deployment_id", "Deployment ID", "Rollout identifier"],
  ["runtime_digest", "Running artifact digest", "sha256:..."],
  ["health", "Runtime health", ["unknown", "healthy", "unhealthy"]],
];

function InvestigationFields({report}) {
  return <>
    <p>Human attestation only. Saving replaces the current report and creates a new plan revision. Earlier reports remain in history.</p>
    {evidenceFields.map(([key, name, hint], i) =>
      <label key={key}>{name}{i > 1 && " (optional)"}
        {Array.isArray(hint)
          ? <select name={key} defaultValue={report?.[key] || "unknown"}>
              {hint.map(v => <option key={v}>{v}</option>)}
            </select>
          : <input name={key} defaultValue={report?.[key] || ""} required={i < 2}
              maxLength={128} placeholder={hint} />}
      </label>)}
  </>;
}

function Investigation({ report, edit, disabled, onEdit }) {
  return <section className="panel investigation">
    <div className="line">
      <h2>Source and deployment</h2>
      {edit && <button disabled={disabled} onClick={onEdit}>Link GitHub evidence</button>}
    </div>
    {!report ? <p>No manual attestation linked. See Delivery for provider evidence.</p> : <>
      <p>Human attestation by {report.actor_id} on {date(report.recorded_at)}. Independent verification pending.</p>
      <div className="grid">
        <div><h3>GitHub revision</h3>
          <a href={"https://github.com/" + report.repository + "/commit/" + report.source_sha}
             target="_blank" rel="noreferrer">{report.repository}</a>
          <code>{report.source_sha}</code>
        </div>
        <div><h3 className={report.ci_result === "passed" && report.ci_run ? "ciPassed" : ""}>CI {report.ci_result}</h3>
          {report.ci_run && <a href={"https://github.com/" + report.repository + "/actions/runs/" + report.ci_run}
            target="_blank" rel="noreferrer">Run {report.ci_run}</a>}
          <code>{report.artifact_digest || "Build digest missing"}</code>
        </div>
        <div><h3 className="blockedText">Deployment blocked</h3>
          {report.deployment_id || "No deployment ID"} / Health {report.health}
          <code>{report.runtime_digest || "Runtime digest missing"}</code>
        </div>
      </div>
      <p className="warning">{report.blocker === "artifact_mismatch"
        ? "Artifact mismatch. The running digest differs from the CI build."
        : label(report.blocker)}</p>
    </>}
  </section>;
}

function Inspector({m, me, shown, open, review, disabled, events}) {
  const index = shown.findIndex(row => row.mission_id === m.mission_id);
  const proposal = m.engines?.handrail;
  const change = proposal?.change;
  const result = m.shadow_review;
  const independent = !events.some(e => ["plan_proposed", "mission_replanned"].includes(e.event_type)
    && me.actor === e.actor_id);
  const [clock, setClock] = useState(Date.now);
  useEffect(() => {
    const tick = setInterval(() => setClock(Date.now()), 1000);
    return () => clearInterval(tick);
  }, []);
  if (!proposal) return <p>Refresh to inspect this record.</p>;
  const eligible = m.review_target && me.enabled && me.role === "reviewer" && independent &&
    change && clock < Date.parse(change.expires_at) && m.state === "observed" &&
    !proposal.reconciliation_required && proposal.status === "PROPOSED";
  return <>
    <div className="line">
      <h2>{result ? "Reviewed in shadow" : "Previewed"}</h2>
      <div className="row">
        <button disabled={disabled || index <= 0} onClick={() => open(shown[index-1].mission_id)}>Previous</button>
        {index+1} of {shown.length}
        <button disabled={disabled || index < 0 || index+1 >= shown.length} onClick={() => open(shown[index+1].mission_id)}>Next</button>
      </div>
    </div>
    <section className="panel investigation">
      <h2>{proposal.action_name}@{proposal.action_version}</h2>
      <p>Proposal {proposal.id} / revision {proposal.revision}</p>
      {change ? <>
        <div className="grid">
          <div><small>Customer</small><h3>{m.review_target || "Reviewer access required"}</h3></div>
          <div><small>Before</small><h3>{change.before}</h3></div>
          <div><small>Proposed</small><h3>{change.after}</h3></div>
        </div>
        <p>Policy v{change.policy_version} / Previewed {date(change.previewed_at)} ({Math.max(0,Math.floor((clock-Date.parse(change.previewed_at))/60000))} min ago)</p>
        <p>{clock >= Date.parse(change.expires_at) ? "Expired" : "Expires"} {date(change.expires_at)}</p>
      </> : <p>Complete row details unavailable. Review blocked.</p>}
      <code>{proposal.preview_digest}</code>
      <p>Nexus read the Handrail preview on {date(m.engines.observed_at)}. This review records an opinion in Nexus only. No approval or apply job is issued.</p>
    </section>
    <Investigation report={m.investigation} />
    <section className="panel investigation">
      <h2>Shadow review</h2>
      {result ? <p>{result.decision} / {result.reviewer_id} / {date(result.reviewed_at)}</p> :
        <><p>Pending / Signed in as {me.actor}</p>
          {!eligible ? <p>A current preview and an independent reviewer are required.</p> :
            <div className="row">
              <button disabled={disabled} onClick={() => review("disagree")}>Record disagreement</button>
              <button disabled={disabled} onClick={() => review("agree")}>Record agreement</button>
            </div>}
        </>}
    </section>
  </>;
}

function Dialog({ action, mission, me, close, send, busy, error }) {
  const ref = useRef();
  const [profile, setProfile] = useState("observe.v1");
  const create = action === "create";
  useLayoutEffect(() => {
    const d = ref.current;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby="title"
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (action === "investigation") {
            const fields = [...new FormData(e.currentTarget)].filter(([,v]) => v.trim());
            send(Object.fromEntries(fields));
            return;
          }
          const text = e.currentTarget.message.value.trim();
          if (text) send(text, profile);
        }}
      >
        <div className="line">
          <h2 id="title">{actions[action]}</h2>
          <button
            type="button"
            disabled={busy}
            onClick={close}
            aria-label="Close"
          >
            <X />
          </button>
        </div>
        {action === "investigation" ? (
          <InvestigationFields report={mission.investigation} />
        ) : <>
        {create ? (
          <label>
            Project <code>{me.scope.project}</code>
            Environment <code>{me.scope.environment}</code>
            {me.shadow_available && <>Workflow
            <select
              value={profile}
              onChange={(e) => setProfile(e.target.value)}
            >
              <option value="observe.v1">Observe mapped records</option>
              {me.shadow_available && (
                <option value="shadow.v1">Staging shadow preview</option>
              )}
            </select></>}
          </label>
        ) : (
          <>
            <h3>{mission.intent}</h3>
            <p>
              Revision {mission.plan.revision} · {mission.plan.profile}
            </p>
            <code>{mission.plan_digest}</code>
          </>
        )}
        <p>
          {action === "cancel"
            ? "A dispatched operation may still require reconciliation."
            : action === "replan"
              ? "Issue a new revision of this same workflow for review."
              : (create ? profile : mission.plan.profile) === "shadow.v1"
                ? "Run a Workflo admission inspection and request a Handrail staging preview. No target writes."
                : "Read existing Workflo and Handrail records only."}
        </p>
        <label>
          {create ? "Defect summary" : "Reason"}
          <input
            name="message"
            required
            pattern=".*\S.*"
            maxLength={create ? 500 : 300}
          />
        </label>
        </>}
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy}>
          {create ? "Create mission" : action === "investigation" ? "Save attestation" : actions[action]}
        </button>
      </form>
    </dialog>
  );
}

function PlanControls({managed,children}){
  return managed ? <details className="panel ix-controls"><summary>Plan controls &amp; dispatch limits</summary>{children}</details> : children
}
function Console({managed,onAccess,onLogout,expired}) {
  const [filters,setFilters] = useState(initialHistory);
  const [refresh,setRefresh] = useState(0);
  const [me, setMe] = useState(null),
    [rows, setRows] = useState([]),
    [health, setHealth] = useState({});
  const [tab, setTab] = useState(1),
    [query, setQuery] = useState(""),
    [workspacePage, setWorkspacePage] = useState("missions"),
    [focus, setFocus] = useState(null);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [action, setAction] = useState("");
  const token = useRef(""),
    pending = useRef(null),
    lock = useRef(false);
  const m = focus?.m;
  const [view,setView]=useState("overview"),[slot,setSlot]=useState(1),[anchor,setAnchor]=useState("");
  const epoch=useRef(0)
  function commitRoute(session,page,id,area="overview",item=1,target="",replace=false,criteria=filters) {
    const hash=locationFor(session,page,criteria,id,area,item,target)
    // URLs contain only scope and record identifiers. Never persist incident search text.
    const state={cursors:criteria.q?[null]:criteria.cursors,actor:session.actor}
    history[replace||hash===location.hash?"replaceState":"pushState"](state,"",hash)
    setWorkspacePage(id?"mission-workspace":page)
    setView(area);setSlot(item);setAnchor(target)
  }
  function changeFilters(next){
    setFilters(next)
    commitRoute(me,"missions",null,"overview",1,"",true,next)
  }
  async function restore(session){
    ++epoch.current
    setFocus(null);setAction("");setQuery("");setError("")
    setWorkspacePage("missions");setTab(1)
    const r=readRoute(session)
    const criteria=initialHistory()
    if(history.state?.actor===session.actor && Array.isArray(history.state.cursors))criteria.cursors=history.state.cursors
    setFilters(criteria)
    const idx=section.indexOf(r.page)
    if(idx>=0){setTab(idx);await load(r.mission,idx)}
    commitRoute(session,r.page,r.mission,r.view,r.slot,r.anchor,true,criteria)
  }
  useEffect(()=>{
    if(!me||me.demo)return
    let timer
    const pop=()=>{
      epoch.current++
      setFocus(null);setAction("")
      clearTimeout(timer)
      const resume=()=>{if(lock.current)timer=setTimeout(resume,50);else run(()=>restore(me))}
      resume()
    }
    window.addEventListener("popstate",pop)
    return ()=>{window.removeEventListener("popstate",pop);clearTimeout(timer)}
  },[me])
  function inspect(area,item=slot){
    commitRoute(me,section[tab],m.mission_id,area,item)
  }
  function logout() {
    ++epoch.current;
    if (managed) return expired();
    token.current = "";
    history.replaceState(null,"",location.pathname + location.search);
    setFilters(initialHistory());
    pending.current = null;
    setMe(null);
    setRows([]);
    setHealth({});
    setFocus(null);
    setAction("");
    setTab(1);
    setQuery("");
    setError("");
  }
  async function request(path, { retryOnTransportError = false, ...options } = {}) {
    const sessionToken = token.current;
    const sessionEpoch = epoch.current;
    const initialRoute = location.hash;
    function send() {
      const timeout = AbortSignal.timeout(
        path.startsWith("demo/") && options.method === "POST" ? 55000 : path.endsWith("/delivery") ? 40000 : 15000,
      );
      return fetch("/nexus/v1/" + path, {
        ...options,
        redirect: "error",
        signal: options.signal ? AbortSignal.any([timeout, options.signal]) : timeout,
        headers: { ...(managed ? {"X-Nexus-CSRF":managed.csrf} : {Authorization:"Bearer " + sessionToken}), ...options.headers },
      });
    }
    let response;
    try {
      response = await send();
    } catch (error) {
      if (
        !retryOnTransportError ||
        !(error instanceof TypeError || error.name === "TimeoutError") ||
        sessionEpoch !== epoch.current || sessionToken !== token.current ||
        initialRoute !== location.hash || options.signal?.aborted
      ) throw error;
      response = await send();
    }
    if (sessionToken !== token.current || options.signal?.aborted)
      throw new DOMException("Session changed", "AbortError");
    if (response.status === 401 || (managed && response.status===403 && path==="me")) {
      logout();
      throw Error("Session expired or invalid. Sign in again.");
    }
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      if (["HISTORY_SCOPE_REVOKED","CONFIG_CHANGED","ACCESS_DENIED"].includes(body?.error?.code)) {
        logout();
        throw Error("Access changed. Sign in again.");
      }
      const problem = Error(
        (body?.error?.code || "Request failed") +
          " · " +
          response.status +
          (response.status === 409
            ? " · Refresh and review the current version."
            : ""),
      );
      problem.status = response.status;
      throw problem;
    }
    if (options.stream) return response.body;
    return response.json();
  }
  async function run(fn) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(
        e instanceof TypeError || e.name === "TimeoutError"
          ? "Service unavailable. Refresh to check the latest state."
          : e.message,
      );
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  async function pages(path) {
    const items = [];
    let cursor;
    do {
      const res = await request(
        path + "?limit=100" + (path === "missions" ? "&order=created_desc" : "") + (cursor ? "&cursor=" + encodeURIComponent(cursor) : ""),
      );
      items.push(...res.data);
      cursor = res.meta.next_cursor;
    } while (cursor);
    return items;
  }
  async function load(id, target = tab) {
    const current=epoch.current;
    if (target !== 1) setRows(await pages("missions"));
    if (!id) {
      setFocus(null);
      setHealth({});
      if (target === 0) setHealth((await request("health/engines")).data);
      if (target === 1) setRefresh(n => n+1);
      return;
    }
    const path = "missions/" + id;
    for (let i = 0; i < 3; i++) {
      const mission = (await request(path)).data;
      const workflow = (await request(path + "/workflow")).data;
      const events = await pages(path + "/events");
      if (
        mission.version === workflow.projection_version &&
        mission.version === events.length
      ) {
        if(current!==epoch.current) throw Error("Navigation changed");
        setFocus({ m: mission, workflow, events });
        return;
      }
    }
    throw Error("Mission changed during refresh. Reload to continue.");
  }
  useEffect(() => {
    if (m?.state !== "queued" || error || action) return;
    const timer = setInterval(() => run(() => load(m.mission_id)), 2500);
    return () => clearInterval(timer);
  }, [m, error, action]);
  useEffect(() => {
    if (!me || me.demo || m || action || error || tab === 1) return;
    let active = true;
    const timer = setInterval(async () => {
      if (lock.current || document.hidden || !active) return;
      try {
        const list = await pages("missions");
        if (active && !lock.current) setRows(list);
      } catch {
        if (active && !lock.current) setError("Could not refresh missions.");
      }
    }, 20000);
    return () => { active = false; clearInterval(timer); };
  }, [me, m, action, error, tab]);
  function open(id, target = tab) {
    run(async () => {
      await load(id, target);
      setTab(target)
      const same=id && id===m?.mission_id
      commitRoute(me,section[target],id,same?view:"overview",same?slot:1)
      window.scrollTo(0, 0);
    });
  }
  function navigateWorkspace(page,targetId="") {
    if(lock.current)return;
    if(page==="review-set"){
      run(async()=>{
        await load(targetId,1)
        setTab(1)
        commitRoute(me,"missions",targetId,"records")
      })
      return
    }
    const target = ({overview:0,missions:1,attention:2,"shadow-review":3})[page];
    setQuery("");
    if (target !== undefined) {
      setTab(target);
      open(undefined, target);
    } else {
      setFocus(null);
      setAction("");
      commitRoute(me,page,null,"overview",1,targetId);
    }
  }
  function review(decision) {
    run(async () => {
      await request("missions/" + m.mission_id + "/shadow-review", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "If-Match": '"' + m.version + '"',
          "Idempotency-Key": "review-" + m.version + "-" + decision,
        },
        body: JSON.stringify({decision, preview_digest: m.engines.handrail.preview_digest}),
      });
      await load(m.mission_id);
    });
  }
  function send(text, profile) {
    run(async () => {
      const create = action === "create",
        s = me.scope;
      const path = create
        ? "missions"
        : "missions/" + m.mission_id + "/" + action;
      const body = JSON.stringify(
        create
          ? {
              intent: text,
              workflow_profile: profile,
              workspace_id: s.workspace,
              project_id: s.project,
              environment_id: s.environment,
            }
          : action === "investigation" ? text : action === "plan/accept"
            ? {
                plan_version: m.plan.revision,
                plan_digest: m.plan_digest,
                acceptance_reason: text,
              }
            : { reason: text },
      );
      const fingerprint = JSON.stringify([path, body, m?.version]);
      const changed = pending.current && pending.current.fingerprint !== fingerprint;
      if (!pending.current || changed)
        pending.current = { fingerprint, key: crypto.randomUUID() };
      if (create) {
        const storage = recoveryKey(me);
        const prior = sessionStorage.getItem(storage);
        if (prior) {
          const existing = await request("missions/intake", {headers:{"Idempotency-Key":prior}});
          if (existing.data) {
            await load(existing.data.mission_id,1);setTab(1);commitRoute(me,"missions",existing.data.mission_id);
            sessionStorage.removeItem(storage);
            pending.current = null;
            setAction("");
            return;
          }
          if (!changed) pending.current.key = prior;
        }
        sessionStorage.setItem(storage,pending.current.key);
      }
      const submit = () => request(path, {
        method: "POST",
        body,
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": pending.current.key,
          ...(create ? {} : { "If-Match": '"' + m.version + '"' }),
        },
      });
      let result;
      try {
        result = await submit();
      } catch (err) {
        const ambiguous = err instanceof TypeError || err.name === "TimeoutError" ||
          err instanceof SyntaxError || [502, 503, 504].includes(err.status);
        if (!create || !ambiguous) {
          if (create && err.status >= 400 && err.status < 500) sessionStorage.removeItem(recoveryKey(me));
          throw err;
        }
        result = await submit();
      }
      await load(result.data.mission_id);
      if (create) {setTab(1);commitRoute(me,"missions",result.data.mission_id);sessionStorage.removeItem(recoveryKey(me));}
      pending.current = null;
      setAction("");
    });
  }
  function download() {
    run(async () => {
      const doc = (await request("missions/" + m.mission_id + "/export")).data;
      if (doc.manifest.version !== m.version)
        throw Error("Version changed. Refresh before exporting.");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(
        new Blob([JSON.stringify(doc, null, 2)], { type: "application/json" }),
      );
      a.download = "nexus-" + m.mission_id + "-v" + m.version + ".json";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    });
  }
  useEffect(() => {
    if (!managed) return;
    run(async () => {
      const session=(await request("me")).data;
      setMe(session);
      const storage=recoveryKey(session);
      const key=sessionStorage.getItem(storage);
      let restored = false;
      if (key) {
        const recovered=await request("missions/intake",{headers:{"Idempotency-Key":key}});
        if (recovered.data) {
          await load(recovered.data.mission_id,1);setTab(1);commitRoute(session,"missions",recovered.data.mission_id);
          sessionStorage.removeItem(storage);
          restored = true;
        }
      }
      if (!restored) await restore(session);
    });
  },[managed]);
  if (!me && managed) return <main className="signin"><section className="panel">
    {error ? <p role="alert">{error}</p> : <p role="status">Opening workspace...</p>}
    <button onClick={onAccess}>Team &amp; access</button>
  </section></main>;
  if (!me)
    return (
      <main className="signin">
        <form
          className="panel"
          onSubmit={(e) => {
            e.preventDefault();
            token.current = e.currentTarget.token.value.trim();
            e.currentTarget.reset();
            run(async () => {
              const session = (await request("me")).data;
              setMe(session);
              if (!session.demo) {
                const storage = recoveryKey(session);
                const key = sessionStorage.getItem(storage);
                let restored = false;
                if (key) {
                  const recovered = await request("missions/intake",{headers:{"Idempotency-Key":key}});
                  if (recovered.data) {
                    await load(recovered.data.mission_id,1);setTab(1);commitRoute(session,"missions",recovered.data.mission_id);
                    sessionStorage.removeItem(storage);
                    restored = true;
                  }
                }
                if (!restored) await restore(session);
              }
            });
          }}
        >
          <Brand />
          <h1>Mission console</h1>
          <p>
            Use your Nexus access token for this tab. Reloading signs you out.
          </p>
          <label>
            Access token
            <input required name="token" type="password" autoComplete="off" />
          </label>
          {error && <p role="alert">{error}</p>}
          <button disabled={busy} className="primary">
            Sign in
          </button>
        </form>
      </main>
    );
  if (me.demo)
    return <Demo {...{ me, request, run, busy, error, logout, Brand }} />;
  const attention = (r) => r.attention || !!r.blocker || r.state === "needs_review";
  const shown = rows.filter(
    (r) =>
      (tab !== 3 || r.has_preview) && (tab !== 2 || attention(r)) &&
      (r.intent + " " + r.mission_id + " " + label(r.state))
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  const write = (managed ? me.role==="engineer" : me.role !== "reader") && me.enabled;
  const perms = focus?.workflow.permissions;
  return (
    <NexusWorkspace
      busy={busy}
      request={request}
      me={me}
      managed={managed}
      anchor={anchor}
      page={workspacePage}
      onNavigate={navigateWorkspace}
      onAccess={onAccess || (() => setWorkspacePage("team"))}
      onLogout={managed ? onLogout : logout}
    >
    <div className="shell">
      <aside>
        <Brand />
        <nav>
          {[House, Play, TriangleAlert, FileCheck2].map((Icon, i) => (
            <button
              key={i}
              className={tab === i ? "active" : ""}
              disabled={busy}
              onClick={() => {
                setTab(i);
                setQuery("");
                open(undefined, i);
              }}
            >
              <Icon />
              {names[i]}
            </button>
          ))}
          {managed && <button disabled={busy} onClick={onAccess}><ShieldCheck/>Team &amp; access</button>}
        </nav>
        <div className="foot">
          <ShieldCheck /> Target writes disabled
        </div>
      </aside>
      <main>
        <header className="line">
          <strong>
            {managed && <span>{managed.organization}</span>}<Layers /> Tenant {short(me.scope.tenant)} / Workspace · {short(me.scope.workspace)}
          </strong>
          <div className="row">
            <span className="badge awaiting_plan">
              {me.synthetic ? "Synthetic pilot" : "Observation & shadow"} · No
              target writes
            </span>
            <span title={me.actor}>{managed?.role || me.role} / {short(me.actor)}</span>
            <button disabled={busy} aria-label="Sign out" onClick={managed ? onLogout : logout}>
              <LogOut />
            </button>
          </div>
        </header>
        <article aria-busy={busy}>
          {m && (
            <button disabled={busy} onClick={() => open()}>
              <ArrowLeft />
              {names[tab]}
            </button>
          )}
          <div className="line heading">
            <div>
              <h1>{m ? m.intent : names[tab]}</h1>
              <p>
                {m
                  ? m.mission_id + " · Revision " + m.version
                  : "Project " +
                    short(me.scope.project) +
                    " · Environment " +
                    short(me.scope.environment)}
              </p>
            </div>
            <div className="row">
              <button
                disabled={busy}
                onClick={() => open(m?.mission_id)}
                aria-label="Refresh"
              >
                <RefreshCw />
              </button>
              {m ? (
                <button disabled={busy || !!error} onClick={download}>
                  <Download />
                  {managed||m.assessment?.record_set ? 'Export mission v1' : 'Export evidence'}
                </button>
              ) : (
                write && tab !== 3 && (
                  <button
                    className="primary"
                    disabled={busy || !!error}
                    onClick={() => setAction("create")}
                  >
                    <Plus />
                    New mission
                  </button>
                )
              )}
            </div>
          </div>
          {error && !action && (
            <p role="alert">{error} Displayed data may be stale.</p>
          )}
          {!m && tab === 1 ? (
            <History setFilters={changeFilters} {...{request, filters, refresh, open, busy, me, State}}
              paused={!!action || busy} />
          ) : !m ? (
            <>
              {tab === 0 && (
                <>
                  <div className="grid">
                    {["Workflo", "Handrail", "Nexus"].map((name, i) => (
                      <section className="panel engine" key={name}>
                        <b>{name[0]}</b>
                        <div>
                          <h3>{name}</h3>
                          <p>
                            {
                              [
                                "Code inspection",
                                "Governed preview",
                                "Mission control",
                              ][i]
                            }
                          </p>
                        </div>
                        <State
                          value={
                            error
                              ? "unknown"
                              : i === 2
                                ? "online"
                                : health[name.toLowerCase()] === undefined
                                  ? "unknown"
                                  : health[name.toLowerCase()]
                                    ? "online"
                                    : "offline"
                          }
                        />
                      </section>
                    ))}
                  </div>
                  <div className="panel counts">
                    {[
                      ["All missions", () => true],
                      ["Awaiting plan", (r) => r.state === "awaiting_plan"],
                      ["Queued", (r) => r.state === "queued"],
                      ["Needs attention", attention],
                      ["Observed", (r) => r.state === "observed"],
                    ].map(([name, test]) => (
                      <div key={name}>
                        <strong>{rows.filter(test).length}</strong>
                        {name}
                      </div>
                    ))}
                  </div>
                </>
              )}
              <section className="panel">
                <div className="line">
                  <h2>
                    <Activity />
                    {tab === 3 ? "Shadow previews" : tab === 2 ? "Needs attention" : "Mission history"}
                  </h2>
                  <label className="search">
                    <Search />
                    <input
                      type="search"
                      aria-label="Search missions"
                      placeholder="Search missions"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                    />
                  </label>
                </div>
                {shown.map((r) => (
                  <button
                    className="item missionRow"
                    key={r.mission_id}
                    disabled={busy}
                    onClick={() => open(r.mission_id)}
                  >
                    <span>
                      <strong>{r.intent}</strong>
                      <small>
                        {short(r.mission_id)} · {date(r.created_at)}
                      </small>
                    </span>
                    <span title={r.project_id}><small>Project</small>{short(r.project_id)}</span>
                    <span title={r.environment_id}><small>Environment</small>{short(r.environment_id)}</span>
                    <span title={r.owner_id}><small>Owner</small>{r.owner_id === me.actor ? "You" : short(r.owner_id)}</span>
                    <State value={tab === 3 ? (r.reviewed ? "Reviewed in shadow" : "Previewed") : r.state} />
                    <span className={attention(r) ? "blockedText" : ""}>
                      <small>Blocker</small>{label(r.assessment?.blockers[0] || r.attention_reason || r.blocker ||
                        (r.state === "awaiting_plan" ? "Plan review" : r.state === "observed" ? "Deployment unconfirmed" : r.state === "needs_review" ? "Review required" : "None reported"))}
                    </span>
                  </button>
                ))}
                {!shown.length && (
                  <p>
                    {busy
                      ? "Loading missions…"
                      : error
                        ? "Mission data unavailable."
                        : query
                          ? "No matching missions."
                          : tab === 3 ? "No shadow previews yet." : tab === 2
                            ? "No missions need attention."
                            : "No missions yet."}
                  </p>
                )}
              </section>
            </>
          ) : (
            <>
              {tab!==3 && <Incident key={m.mission_id} {...{me,m,managed,request,view,slot,inspect,busy,navigateWorkspace}} events={focus.events} reload={()=>load(m.mission_id)} />}
              {(view==="overview"||tab===3)&&<>
              {!managed&&!m.assessment?.record_set&&<div className="row context">
                <span>Tenant {me.scope.tenant}</span>
                <span>Project {me.scope.project}</span>
                <span>Owner {m.owner_id}</span>
                <span>Environment {me.scope.environment}</span>
                <State value={m.state} />
                <State value={m.aggregate_verdict} />
                <strong>{m.plan.profile}</strong>
                <span>No target writes</span>
              </div>}
              {!managed && m.assessment && !m.assessment.record_set && <div className="row context"><strong>Artifact · {label(m.assessment.comparison)}</strong><span>Candidate · {label(m.assessment.relationship)}</span><span>Next · {label(m.assessment.next_action)} ({m.assessment.required_role})</span></div>}
              {tab === 3 ? <Inspector {...{m, me, shown, open, review}} events={focus.events} disabled={busy || !!error} /> : <>
              <PlanControls managed={managed||m.assessment?.record_set}>
              {m.engines?.handrail.preview_digest && m.plan.profile === "shadow.v1" &&
                <button disabled={busy} onClick={() => {setTab(3); setQuery(""); open(m.mission_id,3);}}>Inspect shadow preview</button>}
              <Investigation report={m.investigation} edit={write && m.state === "awaiting_plan"}
                disabled={busy || !!error} onEdit={() => setAction("investigation")} />
              {m.attention_reasons.map((x) => (
                <p className="warning" key={x}>
                  {label(x)}
                </p>
              ))}
              <div className="grid">
                {focus.workflow.nodes.map((n) => (
                  <section className="panel" key={n.node_id}>
                    <h3>{n.owner}</h3>
                    <p>{n.label}</p>
                    <State value={n.status} />
                  </section>
                ))}
              </div>
              <div className="split">
                <div>
                  <section className="panel">
                    <h2>
                      <FileCheck2 />
                      Plan · revision {m.plan.revision}
                    </h2>
                    <p>Expires {date(m.expires_at)}</p>
                    <code>{m.plan_digest}</code>
                    {Object.entries(m.plan)
                      .filter(
                        ([k]) =>
                          ![
                            "intent",
                            "mission",
                            "revision",
                            "steps",
                            "profile",
                          ].includes(k),
                      )
                      .map(([k, v]) => (
                        <p key={k}>
                          {label(k)}
                          <code>{v}</code>
                        </p>
                      ))}
                    {m.state === "awaiting_plan" && !perms.can_accept_plan && (
                      <p>
                        Acceptance requires a current plan, active mapping and
                        reviewer step-up.
                      </p>
                    )}
                    <div className="row">
                      {Object.keys(actions)
                        .filter(
                          (k) =>
                            ({
                              "plan/accept": perms.can_accept_plan,
                              cancel: perms.can_request_cancel,
                              replan: write && m.state === "awaiting_plan",
                            })[k],
                        )
                        .map((k) => (
                          <button
                            key={k}
                            className={k === "plan/accept" ? "primary" : ""}
                            disabled={busy || !!error}
                            onClick={() => setAction(k)}
                          >
                            {actions[k]}
                          </button>
                        ))}
                    </div>
                  </section>
                  <Dispatch authority={focus.workflow.dispatch} />
                  {m.engines && (
                    <section className="panel">
                      <h2>Engine observations</h2>
                      <p>
                        Independent QA, deployment and target readback remain
                        unverified.
                      </p>
                      <h3>Workflo inspection</h3>
                      <code>{m.engines.workflo.id}</code>
                      <p>Evidence digest</p>
                      <code>
                        {m.engines.workflo.evidence.digest || "Missing"}
                      </code>
                      <h3>Handrail proposal</h3>
                      <code>{m.engines.handrail.id}</code>
                      <p>Shadow preview digest</p>
                      <code>
                        {m.engines.handrail.preview_digest || "Not observed"}
                      </code>
                      <details>
                        <summary>Source records</summary>
                        <pre>{JSON.stringify(m.engines, null, 2)}</pre>
                      </details>
                    </section>
                  )}
                </div>
                <section className="panel">
                  <h2>
                    <Clock3 />
                    Event history
                  </h2>
                  {focus.events.map((e) => (
                    <details key={e.event_id}>
                      <summary>
                        {e.sequence} · {label(e.event_type)}
                        <small>{date(e.occurred_at)}</small>
                      </summary>
                      <pre>{JSON.stringify(e, null, 2)}</pre>
                    </details>
                  ))}
                </section>
              </div>
              </PlanControls>
              </>}
              </>}
            </>
          )}
        </article>
      </main>
      {action && (
        <Dialog
          action={action}
          mission={m}
          me={me}
          send={send}
          busy={busy}
          error={error}
          close={() => setAction("")}
        />
      )}
    </div>
    </NexusWorkspace>
  );
}
createRoot(document.getElementById("root")).render(<Identity Console={Console} Brand={Brand} />);
