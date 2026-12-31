import React, {useEffect, useState} from "react";
import {Building2, LogOut, ShieldCheck, Users} from "lucide-react";

const titles = {
  owner: "Organization owner", org_admin: "Organization administrator",
  platform_admin: "Platform administrator", engineer: "Incident engineer",
  agent_operator: "Agent operator", reviewer: "Reviewer", auditor: "Auditor", reader: "Read-only member",
};

async function request(path, csrf, method = "GET", data) {
  const result = await fetch("/identity/" + path, {
    method, cache: "no-store", redirect:"error", signal:AbortSignal.timeout(10000),
    headers: { ...(csrf && {"X-Nexus-CSRF":csrf}), ...(data && {"Content-Type":"application/json"}) },
    body: data && JSON.stringify(data),
  });
  const payload = await result.json().catch(() => ({}));
  if (!result.ok) throw Object.assign(new Error(payload.detail || "Access unavailable"), {status:result.status});
  return payload;
}

export default function Identity({Console, Brand}) {
  const [providers, setProviders] = useState();
  const [account, setAccount] = useState();
  const [error, setError] = useState(location.search === "?denied=1" ? "Access denied. Verify your organization and sign in again." : "");
  const [admin, setAdmin] = useState(false);
  const [busy, setBusy] = useState(false);

  function clear(message) {
    setAccount(null);
    setAdmin(false);
    history.replaceState(null,"",location.pathname);
    setError(message);
  }
  useEffect(() => {
    let active = true;
    async function boot() {
      try {
        const available = await request("providers");
        if (!active) return;
        setProviders(available);
        const identity = await request("session");
        if (active) {
          const pending=sessionStorage.getItem("nexus-return")
          sessionStorage.removeItem("nexus-return")
          if(!location.hash && pending?.startsWith("#page="))history.replaceState(null,"",pending)
          setAccount(identity)
        }
      } catch (e) {
        if (!active) return;
        if (e.status === 404) setProviders(null);
        else if (e.status === 401) setAccount(null);
        else setError("Unable to load sign-in options. Reload to try again.");
      }
    }
    boot();
    return () => {active = false;};
  }, []);
  useEffect(() => {
    if (!account) return;
    let active = true;
    const check = async () => {
      try {
        const current=await request("session");
        if (active && current.csrf !== account.csrf) clear("Session changed. Sign in again.");
      } catch {
        if (active) clear("Session expired, revoked or unavailable. Sign in again.");
      }
    };
    const timer=setInterval(check,10000);
    window.addEventListener("focus",check);
    return () => {active=false; clearInterval(timer); window.removeEventListener("focus",check);};
  },[account]);

  if (providers === null) return <Console />;
  if (!account) return <main className="signin">
    <section className="panel loginPanel"><Brand />
      <h1>Organization sign-in</h1>
      {error && <p role="alert">{error}</p>}
      {!providers && !error && <p role="status">Loading access settings...</p>}
      {providers && <form onSubmit={e=>{e.preventDefault();sessionStorage.removeItem("nexus-return");if(/^#page=[a-z-]+(&[a-z]+=[a-z0-9_-]+)*$/.test(location.hash)&&location.hash.length<480)sessionStorage.setItem("nexus-return",location.hash);location.assign("/identity/login/"+e.currentTarget.org.value);}}>
        <label>Organization<select name="org">{providers.map(p=><option key={p.slug} value={p.slug}>{p.name}</option>)}</select></label>
        <button className="primary" disabled={account===undefined}>Continue with SSO</button>
      </form>}
    </section>
  </main>;

  async function change(path,method,data) {
    setBusy(true);setError("");
    try {
      await request(path,account.csrf,method,data);
      if (path==="logout") {clear("Signed out.");return;}
      if (path==="select") {location.replace("/console/");return;}
      setAccount(await request("session"));
    } catch(e) {
      if (e.status===401) clear("Session revoked. Sign in again.");
      else {setError(e.message);setAdmin(true);}
    } finally {setBusy(false);}
  }
  const signout=()=>change("logout","POST");
  const bound=account.enabled.includes(account.environment);
  if (!admin && bound) return <Console managed={account}
    onAccess={()=>{setError("");setAdmin(true);}} onLogout={signout}
    expired={()=>clear("Session expired or access revoked. Sign in again.")} />;
  return <Access {...{account,providers,error,busy,change,signout,bound,Brand}} close={()=>setAdmin(false)}/>;
}

function Access({account:a,providers,error,busy,change,signout,bound,Brand,close}) {
  const [team,setTeam]=useState(null);
  const [audit,setAudit]=useState([]);
  const [issue,setIssue]=useState("");
  const [kind,setKind]=useState("workspace");
  const privileged=["owner","org_admin"].includes(a.role);
  const fresh=new Date(a.step_until).getTime()>Date.now();
  const allowed=Object.keys(titles).filter(k=>k!=="owner" && (a.role==="owner" ||
    !["org_admin","platform_admin","reviewer"].includes(k)));
  useEffect(()=>{
    let active=true;
    setTeam(null); setIssue("");
    if (fresh && privileged) request("team",a.csrf).then(t=>{if(active)setTeam(t);}).catch(e=>{if(active)setIssue(e.message);});
    if (fresh && (privileged || a.role==="auditor")) request("audit",a.csrf).then(t=>{if(active)setAudit(t);}).catch(e=>{if(active)setIssue(e.message);});
    return ()=>{active=false;};
  },[a,fresh,privileged]);
  const envs=a.resources.filter(r=>r.kind==="environment" && r.active);
  const resource=id=>a.resources.find(r=>r.id===id);
  function path(id) {
    const names=[];
    for(let i=0;i<3 && id;i++){const item=resource(id);if (!item) break;names.unshift(item.name); id=item.parent;}
    return names.join(" / ");
  }
  const scopeSelect=(selected,available=envs)=><label>Environment<select name="environment" defaultValue={selected||""} required>
    <option value="">Choose scope</option>
    {available.map(r=><option key={r.id} value={r.id}>{path(r.id)}</option>)}
  </select></label>;
  const roles=role=><label>Role<select name="role" defaultValue={role}>{allowed.map(k=><option value={k} key={k}>{titles[k]}</option>)}</select></label>;
  const send=(url,method="POST",transform=x=>x)=>e=>{
    e.preventDefault(); const form=e.currentTarget;
    change(url,method,transform(Object.fromEntries(new FormData(form))));
  };
  return <div className="shell access">
    <aside><Brand/><nav>
      <button disabled={!bound} onClick={close}>All missions</button>
      <button className="active"><Users/>Team &amp; access</button>
    </nav></aside>
    <main><header className="line"><strong><Building2/>{a.organization}</strong>
      <button onClick={signout} disabled={busy}><LogOut/>Sign out</button></header>
      <article><h1>Team &amp; access</h1>
        {(error||issue) && <p role="alert">{error||issue}</p>}
        <section className="panel"><h2><ShieldCheck/> {titles[a.role]}</h2>
          <p>{a.actor}</p><p>OIDC issuer {a.issuer}</p>
          <p>Session expires {new Date(a.expires).toLocaleString()}</p>
          <p>{fresh?"Fresh MFA until "+new Date(a.step_until).toLocaleTimeString():"Fresh MFA required for privileged actions."}</p>
          <div className="row"><a href={"/identity/login/"+a.slug+"?step=true"}>Verify again</a>
            {providers.filter(p=>p.slug!==a.slug).map(p=><a key={p.slug} href={"/identity/login/"+p.slug}>Sign in to {p.name}</a>)}
          </div>
          {!bound && <p className="warning">No authorized mission environment. Ask an administrator to assign access and verify the engine binding.</p>}
          {bound && <form onSubmit={send("select")}>{scopeSelect(a.environment,envs.filter(r=>a.enabled.includes(r.id)))}
            <button disabled={busy}>Open workspace</button></form>}
        </section>
        {(privileged || a.role==="platform_admin") && fresh && <>
          <section className="panel"><h2>Organization setup</h2>
            {a.role==="owner" && <form onSubmit={send("organization")}><label>Organization name<input name="name" required maxLength={96} defaultValue={a.organization}/></label>
              <button disabled={busy}>Save organization</button></form>}
            <h3>Projects &amp; environments</h3>
            {a.resources.map(r=><p key={r.id}>{path(r.id)} <code>{r.id}</code></p>)}
            <form onSubmit={send("resources")}>
              <label>Resource type<select name="kind" value={kind} onChange={e=>setKind(e.target.value)}>
                {["workspace","project","environment"].map(k=><option key={k}>{k}</option>)}
              </select></label>
              {kind!=="workspace" && <label>Parent<select name="parent" required>
                {a.resources.filter(r=>r.active && r.kind===(kind==="project"?"workspace":"project")).map(r=><option value={r.id} key={r.id}>{path(r.id)}</option>)}
              </select></label>}
              <label>Resource name<input name="name" required maxLength={96}/></label>
              <button disabled={busy}>Create resource</button>
            </form>
          </section>
          {team && <><section className="panel"><h2>Invitations</h2>
            <p>Access is reserved for the exact identity provider subject at next sign-in. No email is sent.</p>
            <form onSubmit={send("invitations")}><label>Provider subject<input name="subject" required maxLength={255}/></label>
              {roles("reader")}{scopeSelect(a.environment)}
              <button className="primary" disabled={busy}>Create invitation</button></form>
            {team.invitations.map(i=><div key={i.id} className="line"><span>{i.subject} / {titles[i.role]} / {path(i.environment)} / expires {new Date(i.expires).toLocaleString()}</span>
              <button disabled={busy} onClick={()=>change("invitations/"+i.id,"DELETE")}>Withdraw</button></div>)}
          </section>
          <section className="panel"><h2>Members</h2>
            {team.members.map(m=><details key={m.id}>
              <summary>{m.subject} / {titles[m.role]} / {m.active && m.provisioned?"Active":"Disabled"}</summary>
              <code>{m.id}</code>
              {m.id!==a.actor && allowed.includes(m.role) &&
              <form onSubmit={send("members/"+m.id,"PUT",x=>({...x,active:x.active==="on",required_group:x.required_group||null}))}>
                {roles(m.role)}{scopeSelect(m.environment)}
                <label>Required directory group<select name="required_group" defaultValue={m.required_group||""}>
                  <option value="">No group requirement</option>
                  {m.required_group && !team.groups.some(g=>g.id===m.required_group) && <option value={m.required_group}>Inactive group</option>}
                  {team.groups.map(g=><option key={g.id} value={g.id}>{g.name}</option>)}
                </select></label>
                <label className="row"><input type="checkbox" name="active" defaultChecked={m.active}/>Membership active</label>
                <button disabled={busy}>Save and revoke sessions</button>
              </form>}
            </details>)}
          </section></>}
        </>}
        {fresh && audit.length>0 && <section className="panel"><h2>Administrative audit</h2>
          {audit.map(e=><details key={e.id}><summary>{e.action} / {new Date(e.recorded_at).toLocaleString()}</summary>
            <p>{e.actor}</p><pre>{e.detail}</pre></details>)}</section>}
      </article></main>
  </div>;
}
