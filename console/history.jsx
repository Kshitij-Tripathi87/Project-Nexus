import React, { useEffect, useState } from "react";
import { ArrowDown, ArrowUp, ChevronLeft, ChevronRight, Search } from "lucide-react";

const stages = ["awaiting_plan", "queued", "observed", "needs_review", "cancelled", "code_verified"];
const readable = value => value.replaceAll("_", " ");
const date = new Intl.DateTimeFormat(undefined, {
  month: "short", day: "numeric", year: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short",
});
const size = 10;

export function initialHistory() {
  const params = new URLSearchParams(location.hash.slice(1));
  return {
    order: params.get("order") === "created_asc" ? "created_asc" : "created_desc",
    stage: stages.includes(params.get("stage")) ? params.get("stage") : "",
    q: "", cursors: [null],
  };
}

function Time({ value, missing }) {
  return value ? <time dateTime={value} title={value}>{date.format(new Date(value))}</time> : missing;
}

function blocker(row) {
  const reason = row.attention_reason || row.blocker || row.assessment?.blockers[0];
  if(reason==="no_observation")return "No delivery evidence";
  if (reason) return reason==="independent_qa_missing"?"Independent QA missing":readable(reason).replace(/^./,c=>c.toUpperCase());
  return ({awaiting_plan:"Plan review", observed:"Deployment unconfirmed",
    needs_review:"Review required"})[row.state] || "None reported";
}

export default function History({request, filters, setFilters, refresh, open, busy, me, State, paused}) {
  const {order, stage, q, cursors} = filters;
  const [snapshot, setSnapshot] = useState(null);
  const [failure, setFailure] = useState("");
  const [loading, setLoading] = useState(true);
  const [attempt, setAttempt] = useState(0);
  const cursor = cursors.at(-1);
  const params = new URLSearchParams({order, stage, q, limit: size});
  if (cursor) params.set("cursor", cursor);
  const path = "missions?" + params;
  const page = snapshot?.path === path ? snapshot : null;
  const desc = order === "created_desc";
  const SortIcon = desc ? ArrowDown : ArrowUp;
  const update = patch => setFilters({...filters, cursors:[null], ...patch});

  useEffect(() => {
    if (paused) return;
    const controller = new AbortController();
    let timer;
    async function fetchPage() {
      if (controller.signal.aborted) return;
      setLoading(true);
      try {
        const result = await request(path, {signal: controller.signal});
        if (controller.signal.aborted) return;
        setSnapshot({...result, path});
        setFailure("");
      } catch (err) {
        if (controller.signal.aborted) return;
        setFailure(err.message.includes("INVALID_CURSOR") ? "Page expired. Return to the first page." :
          "Mission history is unavailable.");
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
          timer = setTimeout(fetchPage, 20000);
        }
      }
    }
    setFailure("");
    setLoading(true);
    timer = setTimeout(fetchPage, q ? 200 : 0);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [path, refresh, attempt, paused]);

  const total = page?.meta.total;
  const counts=page?.data||[];
  return <>
    {page&&counts.length>0&&<div className="ix-summary" aria-label="Current page summary">
      {[
        ["On this page",counts.length,"Newest activity",null],
        ["Plan review",counts.filter(r=>r.state==="awaiting_plan").length,"Awaiting decision","awaiting_plan"],
        ["Observed",counts.filter(r=>r.state==="observed").length,"Engine observations","observed"],
        ["Needs review",counts.filter(r=>r.state==="needs_review").length,"Manual follow-up","needs_review"],
      ].map(([title,value,note,filter])=><button key={title} onClick={()=>update({stage:filter||""})}><span>{title}</span><strong>{value}</strong><small>{filter?note:desc?"Newest first":"Oldest first"}</small></button>)}
    </div>}
    <section className="panel historyPanel" aria-label="Mission history">
    <div className="line historyTools">
      <label className="search"><Search />
        <input type="search" aria-label="Search missions" placeholder="Search summary, ID or stage"
          maxLength={160} value={q} onChange={e => update({q:e.target.value})} />
      </label>
      <select aria-label="Filter by stage" value={stage} onChange={e => update({stage:e.target.value})}>
        <option value="">All stages</option>
        {stages.map(s => <option value={s} key={s}>{readable(s)}</option>)}
      </select>
      {(stage || q) && <button onClick={() => update({stage:"", q:""})}>Clear filters</button>}
    </div>
    <div className="line historyStatus" role="status">
      <strong>{page ? (total == null ? "Counts unavailable" : total + (total === 1 ? " mission" : " missions")) :
        failure ? "Counts unavailable" : "Loading missions..."}</strong>
      {page && <span>{loading ? "Refreshing" : failure ? "Last updated" : "Updated"} <Time value={page.meta.server_time} /></span>}
    </div>
    {failure && <div className="warning" role="alert">{failure} {page && "Displayed data may be stale."}
      <button onClick={() => setAttempt(n => n+1)}>Retry</button>
      {cursor && <button onClick={() => update({})}>First page</button>}
    </div>}
    <table aria-label="All missions" aria-busy={loading}>
      <thead><tr>
        <th scope="col">Defect summary</th>
        <th scope="col" aria-sort={desc ? "descending" : "ascending"}>
          <button onClick={() => update({order:desc?"created_asc":"created_desc"})}>Created <SortIcon aria-hidden="true" /></button>
        </th>
        <th scope="col" className="secondary">Project / environment</th>
        <th scope="col" className="secondary">Owner</th>
        <th scope="col">Stage</th>
        <th scope="col" className="secondary">Blocker</th>
      </tr></thead>
      <tbody>{page?.data.map(r => <tr key={r.mission_id} className="missionRow" onClick={e=>{if(!busy && !e.target.closest("button") && !window.getSelection()?.toString())open(r.mission_id)}}>
        <th scope="row"><button disabled={busy} onClick={() => open(r.mission_id)}>
          <strong>{r.intent}</strong><small title={r.mission_id}>{r.mission_id.slice(0,8)}</small>
        </button></th>
        <td><Time value={r.created_at} missing="Creation time unavailable" />
          <small>Activity <Time value={r.last_activity_at} missing="unavailable" /></small></td>
        <td className="secondary"><span title={r.project_id}>{r.project_id.slice(0,8)}</span>
          <small title={r.environment_id}>{r.environment_id.slice(0,8)}</small></td>
        <td className="secondary" title={r.owner_id || ""}>{r.owner_id === me.actor ? "You" : r.owner_id?.slice(0,8) || "Unknown"}</td>
        <td><State value={r.state} /><small className="compactReason">{blocker(r)}</small></td>
        <td className={"secondary " + (r.attention || r.blocker ? "blockedText" : "")}>{blocker(r)}</td>
      </tr>)}</tbody>
    </table>
    {page && !page.data.length && !failure && <p className="historyEmpty">
      {cursor ? "No more missions." : stage || q ? "No matching missions." : "No missions yet."}
    </p>}
    <div className="line historyFoot">
      <span>Page {cursors.length}</span>
      <div className="row">
        <button disabled={loading || !cursor} onClick={() => update({cursors:cursors.slice(0,-1)})}><ChevronLeft /> Previous page</button>
        <button disabled={loading || !page?.meta.next_cursor || !!failure}
          onClick={() => update({cursors:[...cursors,page.meta.next_cursor]})}>Next page <ChevronRight /></button>
      </div>
    </div>
  </section></>;
}
