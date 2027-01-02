import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const url = process.argv[2];
const errors = [];
try {
  async function login(subject,deepLink) {
    const context = await browser.newContext({ignoreHTTPSErrors:true, viewport:{width:1440,height:940}});
    const page = await context.newPage();
    page.on("pageerror", err => console.error(err.message) || errors.push(err.message));
    page.setDefaultTimeout(13000);
    await page.goto(deepLink||url+"/console/");
    await page.getByRole("combobox",{name:"Organization"}).selectOption("red");
    await page.getByRole("button",{name:"Continue with SSO"}).click();
    await page.getByRole("link",{name:subject,exact:true}).click();
    if(deepLink) await page.getByText("Record C · 3 of 5").waitFor();
    else await page.getByRole("heading",{name:"All missions"}).waitFor();
    const cookie=(await context.cookies()).find(c=>c.name==="__Host-nexus");
    assert.ok(cookie && cookie.secure && cookie.httpOnly && cookie.sameSite==="Lax");
    assert.ok(!await page.evaluate(()=>document.cookie.includes("__Host-nexus")));
    return page;
  }
  const owner = await login("owner-red");
  const button=(page,name)=>page.getByRole("button",{name,exact:true});
  assert.equal(await button(owner,"New mission").count(),0);
  await button(owner,"Team & access").click();
  await owner.getByLabel("Organization name").fill("Red Operations");
  await button(owner,"Save organization").click();
  await owner.getByText("Red Operations",{exact:true}).waitFor();
  await owner.getByLabel("Resource name").fill("Partner testing");
  await button(owner,"Create resource").click();
  await owner.getByText("Partner testing",{exact:false}).first().waitFor();
  await owner.getByLabel("Provider subject").fill("browser-engineer");
  await owner.getByRole("combobox",{name:"Role",exact:true}).selectOption("engineer");
  await button(owner,"Create invitation").click();
  await button(owner,"Withdraw").waitFor();
  const engineer=await login("browser-engineer");
  await button(engineer,"New mission").click();
  await engineer.getByLabel("Defect summary").fill("Investigate stale subscription");
  await engineer.locator("select").filter({hasText:"Staging shadow preview"}).selectOption("shadow.v1")
  await button(engineer,"Create mission").click();
  await engineer.getByRole("heading",{name:"Investigate stale subscription"}).waitFor();
  await engineer.getByRole("navigation").getByText("All missions").click();
  await engineer.getByText("Investigate stale subscription").waitFor();
  await engineer.screenshot({path:".engines/managed-history.png"});
  const nav=label=>engineer.getByRole("navigation").getByText(label,{exact:true}).click();
  const click=name=>button(engineer,name).click()
  const snap=async name=>{
    await engineer.locator(".gv-row").first().waitFor()
    await engineer.screenshot({animations:"disabled",path:".engines/p3-"+name+".png",fullPage:true})
  }
  await nav("Policies & guardrails")
  await click("New policy")
  await engineer.getByLabel("Name",{exact:true}).fill("Incident triage")
  await engineer.getByLabel("Workflo inspection").check()
  await click("Publish policy")
  await engineer.getByLabel("Test capability").selectOption("customer.write")
  await click("Simulate")
  await engineer.getByText("Denied · shadow boundary").waitFor()
  await snap("policy")
  await nav("Agent registry")
  await click("Register agent")
  await engineer.getByLabel("Name",{exact:true}).fill("Subscription inspector")
  await engineer.getByLabel("Workflo inspection").check()
  await click("Save registration")
  await snap("registry")
  await nav("Agent runs")
  async function inspect(capability){
    await click("New inspection")
    await engineer.locator("select[name=capability]").selectOption(capability)
    await click("Run inspection")
  }
  await inspect("workflo.read")
  await engineer.getByText("No observation recorded").waitFor()
  await inspect("mission.read")
  await engineer.getByText("awaiting plan",{exact:true}).waitFor()
  await snap("runs")
  await nav("Capability registry")
  await engineer.locator(".gv-row").filter({hasText:"Handrail preview"}).click()
  await engineer.getByText("observations.handrail.status").waitFor()
  await snap("capabilities")
  await click("View grants")
  const issue=async()=>{
    await click("Issue grant")
    await click("Confirm issue")
    await button(engineer,"Use grant").waitFor()
  }
  await issue()
  await click("Revoke")
  await click("Confirm revoke")
  await engineer.locator(".gv-head .revoked").waitFor()
  await snap("revoked")
  await issue()
  await snap("issued")
  await click("Use grant")
  await click("Read status")
  await engineer.getByText("Observed · awaiting plan").waitFor()
  await snap("trace")
  await click("Inspect grant")
  await button(engineer,"Open agent trace").waitFor()
  await snap("consumed")
  await click("Open agent trace")
  await engineer.getByText("Observed · awaiting plan").waitFor()
  await nav("Agent registry")
  await click("Suspend")
  await click("Confirm change")
  await click("Resume")
  await click("Cancel")
  await click("View history")
  await engineer.getByText("r2 · suspended").waitFor()
  await nav("Agent runs")
  await inspect("mission.read")
  await engineer.getByText("Blocked before reading mission data").waitFor()
  await snap("denied")
  await click("Open trace")
  await engineer.getByText("Denied · suspended").waitFor()
  await snap("blocked")
  const live=process.env.NEXUS_TEST_PUBLIC_GITHUB==="1"
  const prefix=live?"live":"fixture"
  const capture=async name=>engineer.screenshot({path:".engines/p5-"+prefix+"-"+name+".png",fullPage:true,animations:"disabled"})
  await nav("Environment registry")
  await engineer.getByText("Trust configuration").waitFor()
  await capture("environment")
  await nav("GitHub & CI")
  async function lookup(proofs){
    await click("Check revision")
    await engineer.getByLabel("Commit SHA").fill("b7d03b14b5482f4b7b4fd31d8f36464d60d323dbbffa88485f1a2920ec329b33")
    await engineer.getByLabel("Workflow run ID").fill("52707839468")
    await engineer.getByLabel("Pull request (optional)").fill("7")
    if(proofs){
      for(const field of ["build","runtime"]){
        await engineer.locator('input[name="'+field+'"]').setInputFiles({name:field+".json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(proofs[field]))})
      }
    }
    const done=engineer.waitForResponse(r=>r.url().endsWith("/delivery"),{timeout:18000})
    await click("Read GitHub")
    const res=await done
    assert.equal(res.status(),200)
    await engineer.getByText("Run #52707839468",{exact:true}).waitFor()
    return (await res.json()).data
  }
  const first=await lookup()
  assert.equal(first.finding,"build_missing")
  await capture("ci")
  await nav("Deployment assurance")
  await engineer.getByText("Delivery check").waitFor()
  await capture("blocked")
  if(!live){
    const fixture=await engineer.request.get(url+"/fixture/p5")
    assert.equal(fixture.status(),200)
    const proofs=await fixture.json()
    assert.equal((await lookup({build:proofs.build,runtime:proofs.wrong})).finding,"artifact_mismatch")
    await engineer.getByText("artifact mismatch · shadow only").waitFor()
    await capture("mismatch")
    assert.equal((await lookup(proofs)).finding,"matched")
    await engineer.getByText("matched · shadow only").waitFor()
    await capture("matched")
    const aligned=await engineer.request.post(url+"/fixture/p6/start")
    assert.deepEqual((await aligned.json()).drift,[])
  }
  await click("Open incident graph")
  await engineer.getByText("Observer evidence",{exact:false}).waitFor()
  await capture("graph")
  const graphDownload=engineer.waitForEvent("download")
  await click("Export graph")
  await (await graphDownload).saveAs(".engines/p5-"+prefix+".json")
  await engineer.setViewportSize({width:390,height:844})
  assert.ok(await engineer.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await capture("mobile")
  await engineer.setViewportSize({width:1440,height:940})
  await engineer.locator(".dl .gv-row").first().click()
  await engineer.getByText("Evidence lineage",{exact:true}).waitFor()
  console.log("P5 delivery, signed graph and evidence navigation passed",prefix)
  if(!live){
    const shot=name=>engineer.screenshot({path:".engines/p6-"+name+".png",fullPage:true,animations:"disabled"})
    await nav("Integration health")
    await engineer.getByText("aligned",{exact:true}).waitFor()
    await shot("connected")
    await click("App setup")
    await engineer.getByText("GitHub App setup").waitFor()
    await shot("onboarding")
    await click("View evidence")
    await click("Request check")
    await engineer.getByText("Check queued").waitFor()
    await owner.reload()
    await owner.getByRole("navigation").getByText("Alerts & incidents",{exact:true}).click()
    await button(owner,"Incident rules").click()
    await owner.getByLabel("Critical deadline").fill("10")
    await button(owner,"Save rules").click()
    await owner.getByText("revision 1",{exact:true}).waitFor()
    await owner.screenshot({path:".engines/p7-rules.png",fullPage:true})
    const drift=await engineer.request.post(url+"/fixture/p6/drift")
    assert.deepEqual((await drift.json()).drift,["revision_changed"])
    await click("Reload health")
    await engineer.getByText("Deployment drift detected").waitFor()
    await shot("drift")
    await engineer.setViewportSize({width:390,height:844})
    assert.ok(await engineer.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await shot("mobile")
    await engineer.setViewportSize({width:1440,height:940})
    await click("Open incident graph")
    await engineer.locator(".dl-node").getByText("revision changed",{exact:true}).waitFor()
    await shot("graph")
    console.log("P6 installation, signed webhook, refresh, drift and graph passed")
    const capture7=name=>engineer.screenshot({path:".engines/p7-"+name+".png",fullPage:true,animations:"disabled"})
    await nav("Alerts & incidents")
    await engineer.locator(".ir-history").getByText("Opened",{exact:true}).waitFor()
    await capture7("alerts")
    await engineer.getByRole("combobox",{name:"Responder"}).selectOption({label:"browser-engineer"})
    await click("Assign")
    await button(engineer,"Acknowledge").waitFor()
    await click("Acknowledge")
    await engineer.locator(".ir-history").getByText("Acknowledged",{exact:true}).waitFor()
    await capture7("assigned")
    await click("Escalate")
    await engineer.locator(".ir-history").getByText("Escalated",{exact:true}).waitFor()
    assert.equal(await button(engineer,"Resolve incident").count(),0)
    await capture7("escalated")
    const proof=engineer.waitForEvent("download")
    await click("Export evidence")
    await (await proof).saveAs(".engines/p7-response.json")
    await engineer.setViewportSize({width:390,height:844})
    assert.ok(await engineer.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    assert.ok(await engineer.locator(".ir-history strong").evaluateAll(labels=>labels.length===4&&labels.every(x=>x.getBoundingClientRect().height<25&&x.getBoundingClientRect().width>40)))
    await capture7("mobile")
    await engineer.setViewportSize({width:1440,height:940})
    await engineer.locator(".ir").getByRole("button",{name:"Incident graph",exact:true}).click()
    await engineer.locator(".dl-node").getByText("revision changed",{exact:true}).waitFor()
    await capture7("graph")
    await nav("Integration health")
    await click("Request check")
    await engineer.getByText("Check queued").waitFor()
    const recovery=await engineer.request.post(url+"/fixture/p6/recovery")
    assert.deepEqual((await recovery.json()).drift,[])
    await nav("Alerts & incidents")
    await button(engineer,"Resolve incident").waitFor()
    await engineer.locator(".ir-history").getByText("Recovered",{exact:true}).waitFor()
    await capture7("recovery")
    await click("Resolve incident")
    await engineer.locator(".ir-summary").getByRole("button",{name:/Resolved.*1/}).click()
    await engineer.locator(".ir-history").getByText("Resolved",{exact:true}).waitFor()
    await engineer.getByText("Recovery confirmed and incident closed by the responder.",{exact:true}).waitFor()
    const closed=engineer.waitForEvent("download")
    await click("Export evidence")
    await (await closed).saveAs(".engines/p7-closed.json")
    await capture7("resolved")
    await engineer.locator(".ir").getByRole("button",{name:"Incident graph",exact:true}).click()
    const panel=engineer.locator(".nx-assess")
    for(const name of ["Resolved","No preview","unlinked","matched"])await panel.getByText(name,{exact:true}).waitFor()
    await engineer.screenshot({path:".engines/p8-recovered.png",fullPage:true})
    await click("Propose candidate link")
    await panel.getByText("proposed",{exact:true}).waitFor()
    assert.equal(await button(engineer,"Confirm candidate link").count(),0)
    console.log("P7 drift to incident, assignment, acknowledgment, escalation, export, graph, recovery and human closure passed")
  }
  await owner.reload()
  await button(owner,"Team & access").click()
  await owner.getByLabel("Provider subject").fill("browser-reviewer")
  await owner.getByRole("combobox",{name:"Role",exact:true}).selectOption("reviewer")
  await button(owner,"Create invitation").click()
  await button(owner,"Withdraw").waitFor()
  const reviewer=await login("browser-reviewer")
  const visit=text=>reviewer.locator(".nx-nav").getByText(text,{exact:true}).click()
  const press=text=>button(reviewer,text).click()
  const shot=name=>reviewer.screenshot({path:".engines/p4-"+name+".png",fullPage:true,animations:"disabled"})
  if(!live){
    await visit("Incident graph")
    await button(reviewer,"Confirm candidate link").waitFor()
    await reviewer.getByText("Inspect proof and plan identifiers").click()
    await reviewer.getByText(/Deployment · github:42/).waitFor()
    await reviewer.screenshot({path:".engines/p8-review.png",fullPage:true})
    await press("Confirm candidate link")
    await reviewer.locator(".nx-assess").getByText("reviewed",{exact:true}).waitFor()
    await reviewer.screenshot({path:".engines/p8-reviewed.png",fullPage:true})
    const packet=reviewer.waitForEvent("download")
    await press("Export assessment")
    await (await packet).saveAs(".engines/p8-assessment.json")
  }
  await visit("Approval inbox")
  await reviewer.getByRole("button",{name:/Observer runs/}).click()
  await reviewer.getByText("Read denied",{exact:true}).waitFor()
  await press("Next record")
  await reviewer.getByText("Linked observation",{exact:true}).waitFor()
  await button(reviewer,"Agree").waitFor()
  await shot("review")
  await press("Agree")
  await press("Record feedback")
  await reviewer.getByText("Recorded",{exact:true}).waitFor()
  await shot("feedback")
  await visit("Governance audit")
  await reviewer.getByText("Observer feedback",{exact:true}).waitFor()
  await shot("audit")
  await reviewer.getByLabel("Filter records").selectOption("trace review")
  assert.equal(await reviewer.locator(".p4-log>div").count(),1)
  await reviewer.locator(".p4-log button").click()
  await reviewer.getByText("Recorded",{exact:true}).waitFor()
  const download=reviewer.waitForEvent("download")
  await press("Export signed record")
  await (await download).saveAs(".engines/p4-record.json")
  await reviewer.getByText(/Signed snapshot downloaded/).waitFor()
  await shot("export")
  if(!live){
    const shot9=async (page,name)=>{
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name)
      await page.screenshot({path:".engines/p9-"+name+".png",fullPage:true,animations:"disabled"})
    }
    const missionTitle="Investigate stale subscription"
    const enter=async page=>{
      await page.locator(".nx-nav").getByText("All missions",{exact:true}).click()
      await page.locator("tbody").getByText(missionTitle).click()
      await page.locator(".ix-focus").waitFor()
    }
    for(const title of ["Delayed renewal notifications","Duplicate billing events after retry","Priority routing missing on upgrade"]){
      await engineer.locator(".nx-nav").getByText("All missions",{exact:true}).click()
      await button(engineer,"New mission").click()
      await engineer.getByLabel("Defect summary").fill(title)
      await button(engineer,"Create mission").click()
      await engineer.getByRole("heading",{name:title}).waitFor()
    }
    await enter(engineer)
    await click("Record review")
    await click("Link 5 shadow previews")
    await engineer.getByText("Record A · 1 of 5").waitFor()
    await engineer.goBack()
    await engineer.locator(".ix-stages").waitFor()
    await engineer.goBack()
    await engineer.locator("tbody").getByText(missionTitle).waitFor()
    await shot9(engineer,"missions")
    await visit("Approval inbox")
    await reviewer.locator(".ix-selector").getByText(missionTitle).click()
    await reviewer.getByText("Record A · 1 of 5").waitFor()
    await enter(reviewer)
    await shot9(reviewer,"workspace")
    await press("Investigation")
    await shot9(reviewer,"investigation")
    await press("Delivery")
    await shot9(reviewer,"delivery")
    await reviewer.locator(".ix-tabs").getByText("Record review").click()
    const feedback=async()=>{
      await press("Agree with preview")
      await reviewer.locator(".ix-head strong.ix-agree").waitFor()
    }
    const reviewRequests = []
    const reviewRoute = "**/nexus/v1/missions/*/records"
    const loseFirstResponse = async route => {
      const request = route.request()
      assert.equal(request.method(), "POST")
      reviewRequests.push([request.headers()["idempotency-key"], request.postData()])
      if (reviewRequests.length === 1) {
        const committed = await route.fetch({maxRetries: 0})
        assert.equal(committed.status(), 200)
        assert.equal((await committed.json()).data.status, "agree")
        await route.abort("connectionreset")
      } else {
        await route.continue()
      }
    }
    await reviewer.route(reviewRoute, loseFirstResponse)
    await feedback()
    await reviewer.unroute(reviewRoute, loseFirstResponse)
    assert.equal(reviewRequests.length, 2)
    assert.ok(reviewRequests[0][0])
    assert.deepEqual(reviewRequests[0], reviewRequests[1])
    await press("Next record")
    await feedback()
    await press("Next record")
    await reviewer.reload()
    await reviewer.getByText("Record C · 3 of 5").waitFor()
    await shot9(reviewer,"record-c")
    const deep=reviewer.url()
    const copied=await login("browser-reviewer",deep)
    await copied.context().close()
    await reviewer.request.post(url+"/fixture/p9/change")
    await press("Agree with preview")
    await reviewer.getByText(/No feedback was recorded/).waitFor()
    await shot9(reviewer,"stale")
    await press("Evidence")
    await reviewer.getByText("Evidence lineage · Record C").waitFor()
    await shot9(reviewer,"lineage")
    const download9=reviewer.waitForEvent("download")
    await press("Export signed set")
    await (await download9).saveAs(".engines/p9-stale.json")
    await reviewer.setViewportSize({width:390,height:844})
    await shot9(reviewer,"mobile")
    await reviewer.setViewportSize({width:1440,height:940})
    await engineer.goto(deep)
    await click("Refresh record C")
    await engineer.locator(".ix-head strong.ix-pending").waitFor()
    await reviewer.goto(deep)
    await feedback()
    await press("Next record")
    await feedback()
    await press("Next record")
    await feedback()
    const end=reviewer.waitForEvent("download")
    await press("Export signed set")
    await (await end).saveAs(".engines/p9-complete.json")
    await shot9(reviewer,"feedback")
    await press("Timeline")
    await shot9(reviewer,"timeline")
    await reviewer.goto(deep.replace(/mission=[^&]+/,"mission=00000000-0000-0000-0000-000000000000"))
    await reviewer.getByRole("alert").first().waitFor()
    assert.equal(await reviewer.locator(".ix-selector").count(),0)
    await reviewer.goto(deep)
    await reviewer.getByText("Record C · 3 of 5").waitFor()
    console.log("P9 persistent mission, five reviews, stale C, targeted refresh, record lineage and missing mission passed")
  }
  await press("Switch to light theme")
  await reviewer.setViewportSize({width:390,height:844})
  assert.ok(await reviewer.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await shot("mobile")
  await nav("Agent trace")
  await engineer.getByText("Denied · suspended").waitFor()
  await click("Switch to light theme")
  await engineer.setViewportSize({width:390,height:844})
  assert.ok(await engineer.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await click("Open navigation")
  assert.ok(await engineer.locator(".nx-nav").evaluate(n=>n.scrollWidth<=n.clientWidth))
  await nav("Agent trace")
  await engineer.getByText("Denied · suspended").waitFor()
  await engineer.locator(".nx-sidebar").waitFor({state:"hidden"})
  await snap("mobile")
  await engineer.setViewportSize({width:1440,height:940})
  await nav("All missions")
  await engineer.getByText("Investigate stale subscription").waitFor()
  await owner.reload();
  await button(owner,"Team & access").click();
  const member=owner.locator("details").filter({hasText:"browser-engineer"}).first();
  await member.locator("summary").click();
  await member.getByLabel("Membership active").uncheck();
  await button(owner,"Save and revoke sessions").click();
  await owner.getByText(/browser-engineer.*Disabled/).waitFor();
  await owner.screenshot({path:".engines/managed-team.png",fullPage:true});
  // The session monitor can revoke access before a manual refresh. Require automatic clearing.
  await engineer.getByRole("heading",{name:"Organization sign-in"}).waitFor();
  assert.equal(await engineer.getByText("Investigate stale subscription").count(),0);
  await button(owner,"Sign out").click();
  await owner.getByText("Signed out.",{exact:true}).waitFor();
  assert.deepEqual(errors,[]);
  console.log("Managed HTTPS sign-in, role, invitation, resource setup, mission, revocation and logout passed");
} finally { await browser.close(); }
