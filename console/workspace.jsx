import Assurance from "./assurance";
import Controls from "./controls";
import Governance from "./governance";
import React, {useEffect, useMemo, useState} from "react";
import {
  Activity, ArrowRight, Bot, ChevronDown, ChevronRight, CircleHelp,
  FileCheck2, FolderKanban, KeyRound, LayoutDashboard, ListChecks, Menu,
  LogOut, Moon, Network, PackageCheck, PanelLeftClose, PanelLeftOpen, Search,
  Settings2, Shield, ShieldCheck, Sun, Users, Workflow, X,
} from "lucide-react";

const groups = [
  {label:"WORKSPACE",items:[
    {id:"overview",label:"Command Center",icon:LayoutDashboard},
    {id:"missions",label:"All missions",icon:ListChecks},
    {id:"attention",label:"Needs attention",icon:Activity},
  ]},
  {label:"AGENT GOVERNANCE",items:[
    {id:"agents",label:"Agent registry",icon:Bot},
    {id:"agent-runs",label:"Agent runs",icon:Workflow},
    {id:"policies",label:"Policies & guardrails",icon:ShieldCheck},
    {id:"capabilities",label:"Capability registry",icon:KeyRound},
    {id:"execution-grants",label:"Execution grants",icon:Shield},
    {id:"agent-trace",label:"Agent trace",icon:Activity},
  ]},
  {label:"ENGINEERING",items:[
    {id:"integrations",label:"Integrations",icon:Network},
    {id:"deployments",label:"Deployments",icon:PackageCheck},
  ]},
  {label:"TRUST & ASSURANCE",items:[
    {id:"approvals",label:"Approval inbox",icon:Shield},
    {id:"shadow-review",label:"Shadow review",icon:FileCheck2},
    {id:"evidence",label:"Evidence intelligence",icon:FileCheck2},
    {id:"activity",label:"Governance audit",icon:Activity},
  ]},
  {label:"ADMINISTRATION",items:[
    {id:"projects",label:"Projects & environments",icon:FolderKanban},
    {id:"team",label:"Team & access",icon:Users},
    {id:"settings",label:"Settings",icon:Settings2},
  ]},
];

const modules = {
  integrations:{eyebrow:"ENGINEERING",title:"Integrations",description:"Connect source control, CI and deployment systems through least-privilege installations. Each connection has a tenant owner, permissions, health and evidence freshness.",icon:Network,sections:[
    ["GitHub","Repository and workflow metadata, installation permissions and verified webhook delivery."],
    ["Continuous integration","Immutable run identity, commit association, test summary and artifact provenance."],
    ["Deployment provider","Artifact digest, deployment identity, environment, rollout and runtime health proof."],
  ],reason:"The current console accepts human-reported GitHub and deployment evidence. Automated provider ingestion is not active."},
  deployments:{eyebrow:"ENGINEERING",title:"Deployments",description:"Establish whether the artifact that passed review is the artifact actually serving in the intended environment.",icon:PackageCheck,sections:[
    ["Build provenance","Source revision, workflow run, builder identity and immutable artifact digest."],
    ["Rollout binding","Deployment provider, target environment, rollout ID and signer identity."],
    ["Runtime observation","Serving artifact digest, health evidence, observation time and mismatch detection."],
  ],reason:"No independent deployment provider or runtime observer is configured."},
  projects:{eyebrow:"ADMINISTRATION",title:"Projects & environments",description:"Map repositories and execution environments to an organization-owned project boundary. Every mission and capability is constrained to an explicitly configured scope.",icon:FolderKanban,sections:[
    ["Project registry","Repository identity, default branch, allowed paths and project owner."],
    ["Environment registry","Development, staging and production classification with independent policy."],
    ["Resource mapping","Verified external project and environment bindings with revocation history."],
  ],reason:"The identity work provisions resource records, but a full project management experience still needs API coverage."},
  team:{eyebrow:"ADMINISTRATION",title:"Team & access",description:"Manage organization membership, workspace resources, role assignments and administrative audit through the configured identity boundary.",icon:Users,sections:[
    ["Identity","OIDC issuer, subject identity, session age and revocation."],
    ["Access model","Organization and environment-scoped roles, groups and separation of duties."],
    ["Administration","Invitations, deprovisioning, directory sync and administrative audit."],
  ],reason:"Managed identity is available only when the managed identity adapter is configured. The existing operator-token mode has no team-management API."},
  settings:{eyebrow:"ADMINISTRATION",title:"Workspace settings",description:"Manage workspace preferences, retention, security defaults, model inference configuration and operational guardrails.",icon:Settings2,sections:[
    ["Inference and data","Customer-controlled provider consent, data classification and retention."],
    ["Security","Session policy, MFA requirements, key management and audit exports."],
    ["Operations","Notifications, evidence retention, quotas and service health."],
  ],reason:"These settings are explanatory only; no configuration is changed from this page."},
};

function Status({children,tone="neutral"}) {
  return <span className={"nx-status nx-status-"+tone}><i aria-hidden="true"/>{children}</span>;
}
function ModulePage({page}) {
  const item=modules[page];
  if(!item)return <div className="nx-module-page"><p>Page not available.</p></div>;
  const Icon=item.icon;
  return <div className="nx-module-page">
    <div className="nx-page-heading"><div><div className="nx-eyebrow">{item.eyebrow}</div><h1>{item.title}</h1><p>{item.description}</p></div><Status>Not connected</Status></div>
    <div className="nx-module-grid">{item.sections.map(([title,description],index)=><section className="nx-surface nx-module-card" key={title}><div className="nx-module-number">0{index+1}</div><h3>{title}</h3><p>{description}</p></section>)}</div>
    <section className="nx-surface nx-not-connected"><div className="nx-empty-mark"><Icon size={22}/></div><div><h2>Awaiting an authoritative data connection</h2><p>{item.reason} The interface will show live records when the corresponding tenant-scoped API and authorization checks are available.</p></div><Status tone="warning">Design surface only</Status></section>
    <div className="nx-module-foot"><span>Customer writes disabled</span><span>External model inference disabled until tenant policy is configured</span></div>
  </div>;
}

export default function NexusWorkspace({request,busy,children,me,managed,page,onNavigate,onAccess,onLogout}) {
  const [theme,setTheme]=useState(()=>{try{return localStorage.getItem("nexus-theme")==="light"?"light":"dark"}catch{return "dark"}});
  const [collapsed,setCollapsed]=useState(false);
  const [mobileOpen,setMobileOpen]=useState(false);
  const [openGroups,setOpenGroups]=useState(()=>Object.fromEntries(groups.map(g=>[g.label,true])));
  const [palette,setPalette]=useState(false);
  const [filter,setFilter]=useState("");
  const [activeIndex,setActiveIndex]=useState(0);
  const [helpOpen,setHelpOpen]=useState(false);
  const selected=page==="mission-workspace"?"missions":page;
  const org=managed?.organization||"Nexus workspace";
  const scope=me?.scope;
  const routeTitle=page==="mission-workspace"?"Mission workspace":(groups.flatMap(g=>g.items).find(x=>x.id===page)?.label||"Workspace");
  const visibleCommands=useMemo(()=>groups.flatMap(g=>g.items).filter(x=>(x.label+" "+(groups.find(g=>g.items.some(i=>i.id===x.id))?.label||"")).toLowerCase().includes(filter.toLowerCase())),[filter]);
  useEffect(()=>{try{localStorage.setItem("nexus-theme",theme)}catch{}},[theme]);
  useEffect(()=>{const handler=e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){e.preventDefault();setPalette(true)}if(e.key==="Escape"){setPalette(false);setMobileOpen(false);setHelpOpen(false)}};window.addEventListener("keydown",handler);return()=>window.removeEventListener("keydown",handler)},[]);
  useEffect(()=>{setMobileOpen(false);setPalette(false)},[page]);
  useEffect(()=>{
    if(!palette)return;
    const handler=e=>{
      if(e.key==="ArrowDown"){e.preventDefault();setActiveIndex(i=>Math.min(i+1,visibleCommands.length-1))}
      if(e.key==="ArrowUp"){e.preventDefault();setActiveIndex(i=>Math.max(0,i-1))}
      if(e.key==="Enter"&&visibleCommands[activeIndex]){e.preventDefault();navigate(visibleCommands[activeIndex].id);setFilter("");setPalette(false)}
    };
    window.addEventListener("keydown",handler);
    return()=>window.removeEventListener("keydown",handler);
  },[palette,activeIndex,visibleCommands]);
  const [anchor,setAnchor]=useState("");
  function navigate(id, target=""){setAnchor(target);setMobileOpen(false);if(id==="team"&&managed){onAccess?.();return}onNavigate(id)}
  function chooseCommand(id){navigate(id);setFilter("");setActiveIndex(0);setPalette(false)}
  return <div className={"nx-app "+(collapsed?"nx-collapsed ":"")+(mobileOpen?"nx-mobile-open ":"")} data-theme={theme}>
    <div className="nx-mobile-scrim" onClick={()=>setMobileOpen(false)} aria-hidden="true"/>
    <aside className="nx-sidebar" aria-label="Primary navigation">
      <div className="nx-brand-row"><div className="nx-brand-mark">N</div><div className="nx-brand-copy"><strong>NEXUS</strong><span>ENGINEERING CONTROL PLANE</span></div><button className="nx-icon-button nx-collapse-button" onClick={()=>setCollapsed(v=>!v)} aria-label={collapsed?"Expand sidebar":"Collapse sidebar"}>{collapsed?<PanelLeftOpen size={17}/>:<PanelLeftClose size={17}/>}</button></div>
      <button type="button" className="nx-org-switch" onClick={onAccess} aria-label="Organization and access settings"><div className="nx-org-avatar">{org.slice(0,1).toUpperCase()}</div><div><strong>{org}</strong><span>{managed?.role?.replaceAll("_"," ")||me?.role||"Workspace"}</span></div><ChevronDown size={14}/></button>
      <nav className="nx-nav">{groups.map(group=><div className="nx-nav-group" key={group.label}><button className="nx-nav-group-label" onClick={()=>setOpenGroups(v=>({...v,[group.label]:!v[group.label]}))}>{group.label}<ChevronDown size={12} className={openGroups[group.label]?"":"nx-chevron-closed"}/></button>{(collapsed||openGroups[group.label])&&group.items.map(item=>{const Icon=item.icon;return <button disabled={busy} key={item.id} className={"nx-nav-item "+(selected===item.id?"is-active":"")} title={item.label} onClick={()=>navigate(item.id)}><Icon size={17}/><span>{item.label}</span></button>})}</div>)}</nav>
      <div className="nx-sidebar-bottom"><div className="nx-mode-card"><div className="nx-mode-dot"/><div><strong>{me?.synthetic?"SYNTHETIC PILOT":"SHADOW MODE"}</strong><span>Customer writes disabled</span></div><ShieldCheck size={16}/></div><button className="nx-nav-item" onClick={()=>setHelpOpen(v=>!v)}><CircleHelp size={17}/><span>Help & documentation</span></button><button className="nx-profile" onClick={onAccess}><div className="nx-profile-avatar">{(managed?.actor||me?.actor||"N").slice(0,1).toUpperCase()}</div><div><strong>{managed?.role?.replaceAll("_"," ")||me?.role||"Member"}</strong><span>{managed?.actor||me?.actor||"Signed-in user"}</span></div><ChevronDown size={14}/></button></div>
    </aside>
    <main className="nx-main">
      <header className="nx-topbar"><div className="nx-topbar-left"><button className="nx-icon-button nx-mobile-menu" onClick={()=>setMobileOpen(true)} aria-label="Open navigation"><Menu size={18}/></button><div className="nx-breadcrumb"><span>{org}</span><ChevronRight size={13}/><strong>{routeTitle}</strong></div></div><div className="nx-topbar-actions"><button className="nx-search-trigger" onClick={()=>{setFilter("");setActiveIndex(0);setPalette(true)}}><Search size={15}/><span>Search Nexus</span><kbd>⌘ K</kbd></button><button className="nx-icon-button" onClick={()=>setTheme(t=>t==="dark"?"light":"dark")} aria-label={theme==="dark"?"Switch to light theme":"Switch to dark theme"}>{theme==="dark"?<Sun size={17}/>:<Moon size={17}/>}</button><button className="nx-user-button" onClick={onAccess}><span className="nx-profile-avatar">{(managed?.actor||me?.actor||"N").slice(0,1).toUpperCase()}</span><ChevronDown size={13}/></button><button className="nx-icon-button" onClick={onLogout} aria-label="Sign out"><LogOut size={17}/></button></div></header>
      <div className="nx-environment-bar"><span className="nx-env-label"><span className="nx-dot"/>{me?.synthetic?"SYNTHETIC ENVIRONMENT":"READ-ONLY SHADOW"}</span><span>Project <b>{scope?.project?.slice(0,8)||"Not selected"}</b></span><span>Environment <b>{scope?.environment?.slice(0,8)||"Not selected"}</b></span><span className="nx-env-lock"><Shield size={13}/> No customer writes · External inference off</span></div>
      <section className="nx-content">{["approvals","evidence","activity"].includes(page)?<Assurance key={page+anchor} {...{request,page,me,anchor}} navigate={navigate}/>:["capabilities","execution-grants","agent-trace"].includes(page)?<Controls key={page+anchor} {...{request,page,me,anchor}} navigate={navigate}/>:["agents","agent-runs","policies"].includes(page)?<Governance key={page} {...{request,page,me}} onNavigate={navigate}/>:["overview","missions","attention","shadow-review","mission-workspace"].includes(page)?children:<ModulePage page={page}/>}</section>
    </main>
    {palette&&<div className="nx-palette-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setPalette(false)}}><section className="nx-command-palette" role="dialog" aria-modal="true" aria-label="Search Nexus"><div className="nx-palette-input"><Search size={18}/><input autoFocus value={filter} onChange={e=>{setFilter(e.target.value);setActiveIndex(0)}} placeholder="Jump to a page or workspace feature"/><kbd>ESC</kbd></div><div className="nx-palette-list">{visibleCommands.map((item,index)=>{const Icon=item.icon;return <button key={item.id} className={index===activeIndex?"is-current":""} onMouseEnter={()=>setActiveIndex(index)} onClick={()=>chooseCommand(item.id)}><Icon size={16}/><span>{item.label}</span><small>{groups.find(g=>g.items.some(x=>x.id===item.id))?.label}</small><ChevronRight size={14}/></button>})}{!visibleCommands.length&&<p>No matching pages.</p>}</div><footer><span><kbd>↑</kbd><kbd>↓</kbd> Browse</span><span><kbd>↵</kbd> Open</span></footer></section></div>}
    {helpOpen&&<div className="nx-help-popover"><strong>Nexus support</strong><p>Mission operations remain governed by server-side identity and policy. Documentation and live support links will be connected here.</p><button onClick={()=>setHelpOpen(false)}>Close</button></div>}
  </div>;
}
