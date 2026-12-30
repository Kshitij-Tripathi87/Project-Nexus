import { chromium } from "playwright";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const { url, reader, reviewer, engineer } = JSON.parse(readFileSync(0, "utf8"));
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 940 },
  });
  page.setDefaultTimeout(12000);
  const errors = [];
  page.on("pageerror", (err) => errors.push(err.message));
  const button = (name) => page.getByRole("button", { name, exact: true });
  async function login(token) {
    await page.getByLabel("Access token").fill(token);
    await button("Sign in").click();
    await page.getByText("No missions yet.").waitFor();
  }
  await page.goto(url);
  await login(reader);
  assert.equal(await button("New mission").count(), 0);
  await button("Sign out").click();
  await login(reviewer);
  await page.getByText("SYNTHETIC ENVIRONMENT",{exact:true}).waitFor();
  await page.getByText("No customer writes · External inference off",{exact:true}).waitFor();
  await button("New mission").click();
  await page.keyboard.press("Escape");
  await page.getByRole("dialog").waitFor({ state: "hidden" });
  assert.ok(
    await button("New mission").evaluate((el) => el === document.activeElement),
  );
  await button("New mission").click();
  await page.getByLabel("Workflow").selectOption("shadow.v1");
  await page.getByLabel("Defect summary").fill("Browser mission");
  await button("Create mission").click();
  async function decide(name) {
    await button(name).click();
    await page.getByLabel("Reason").fill("Synthetic inspection only");
    await page.getByRole("dialog").getByRole("button", { name }).click();
  }
  await decide("Revise plan");
  await page.getByText("Plan · revision 2").waitFor();
  await page.getByText("0 of 4 calls reserved").waitFor();
  await decide("Accept plan");
  await page.getByRole("heading", {name:"Engine observations", exact:true}).waitFor({ timeout: 30000 });
  await page.getByText("4 of 4 calls reserved").waitFor();
  await page.getByText("unverified", { exact: true }).waitFor();
  const download = page.waitForEvent("download");
  await button("Export evidence").click();
  await (await download).saveAs(".engines/browser-export.json");
  await page.screenshot({ path: ".engines/mission.png", fullPage: true });
  await button("Inspect shadow preview").click();
  await page.getByText("cus_101", {exact:true}).waitFor();
  await page.getByText("standard", {exact:true}).waitFor();
  await page.getByText("priority", {exact:true}).waitFor();
  assert.ok(await button("Next").isDisabled());
  assert.ok(await button("Previous").isDisabled());
  assert.equal(await button("Record agreement").count(), 0);
  await page.screenshot({path:".engines/shadow-inspector.png", fullPage:true});
  await page.setViewportSize({ width: 390, height: 844 });
  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.screenshot({ path: ".engines/mobile.png", fullPage: true });
  await page.setViewportSize({ width: 1440, height: 940 });
  await page.locator(".nx-nav").getByText("Command Center").click();
  await page.getByText("Mission history").waitFor();
  await page.screenshot({ path: ".engines/overview.png" });
  await page.route("**/nexus/v1/missions?*", (r) => r.abort());
  await button("Refresh").click();
  await page.getByRole("alert").waitFor();
  assert.ok(await button("New mission").isDisabled());
  await page.unrouteAll();
  await button("Refresh").click();
  await button("New mission").click();
  await page.getByLabel("Defect summary").fill("Stop here");
  await button("Create mission").click();
  await button("Accept plan").waitFor();
  const id = (await page.locator(".heading p").textContent()).split(" ")[0];
  const revised = await page.request.post(
    new URL("/nexus/v1/missions/" + id + "/replan", url).href,
    {
      headers: {
        Authorization: "Bearer " + reviewer,
        "If-Match": '"1"',
        "Idempotency-Key": "concurrent-replan",
      },
      data: { reason: "Parallel review" },
    },
  );
  assert.equal(revised.status(), 202);
  await decide("Accept plan");
  await page.getByText(/STATE_CONFLICT/).waitFor();
  await button("Close").click();
  await button("Refresh").click();
  await page.getByText("Plan · revision 2").waitFor();
  await decide("Cancel mission");
  await page.locator(".badge.cancelled").waitFor();
  await page.locator(".nx-nav").getByText("All missions").click();
  await button("New mission").click();
  await page.getByLabel("Defect summary").fill("Wrong rollout");
  await button("Create mission").click();
  await button("Link GitHub evidence").click();
  for (const [name, value] of Object.entries({
    repository: "example/service", source_sha: "a".repeat(40), ci_run: "42",
    artifact_digest: "sha256:" + "a".repeat(64), deployment_id: "staging-3",
    runtime_digest: "sha256:" + "b".repeat(64),
  })) await page.locator('dialog input[name="' + name + '"]').fill(value);
  await page.getByLabel("CI result").selectOption("passed");
  await button("Save attestation").click();
  await page.getByText("CI passed").waitFor();
  await page.getByText("Deployment blocked", {exact:true}).waitFor();
  await page.locator(".nx-nav").getByText("All missions").click();
  await page.locator(".missionRow").first().getByText("Wrong rollout").waitFor();
  await page.screenshot({path: ".engines/intake.png"});
  await page.getByLabel("Search missions").fill("Wrong rollout");
  await page.locator(".missionRow button").click();
  await page.getByText(/Artifact mismatch\./).waitFor();
  await page.setViewportSize({width:390, height:844});
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.screenshot({path: ".engines/mismatch.png", fullPage:true});
  await page.setViewportSize({width:1440, height:940});
  for (let n = 2; n <= 5; n++) {
    await page.locator(".nx-nav").getByText("All missions").click();
    await button("New mission").click();
    await page.getByLabel("Workflow").selectOption("shadow.v1");
    await page.getByLabel("Defect summary").fill("Shadow inspection " + n);
    await button("Create mission").click();
    await decide("Accept plan");
    await page.getByRole("heading", {name:"Engine observations", exact:true}).waitFor({ timeout: 30000 });
  }
  await page.locator(".nx-nav").getByText("Shadow review").click();
  await page.locator(".missionRow").first().waitFor();
  await page.screenshot({path:".engines/inbox.png", fullPage:true});
  assert.deepEqual(await page.locator(".missionRow strong").allTextContents(), [
    "Shadow inspection 5","Shadow inspection 4","Shadow inspection 3","Shadow inspection 2","Browser mission"
  ]);
  await page.locator(".missionRow").first().click();
  const commands = [];
  page.on("request", req => { if (req.method() !== "GET") commands.push(req.method()); });
  for (const title of ["Shadow inspection 5", "Shadow inspection 4", "Shadow inspection 3",
    "Shadow inspection 2", "Browser mission"]) {
    await page.getByRole("heading", {name:title, exact:true}).waitFor();
    if (title !== "Browser mission") await button("Next").click();
  }
  assert.ok(await button("Next").isDisabled());
  await button("Previous").click();
  await page.getByRole("heading", {name:"Shadow inspection 2", exact:true}).waitFor();
  assert.deepEqual(commands, []);
  await page.screenshot({path:".engines/shadow-navigation.png", fullPage:true});
  await page.locator(".nx-nav").getByText("All missions").click();
  await page.getByLabel("Search missions").fill("");
  await page.getByRole("table", {name:"All missions"}).waitFor();
  await page.getByLabel("Search missions").fill("no matching defect 83");
  await page.getByText("No matching missions.").waitFor();
  await button("Clear filters").click();
  await button("New mission").click();
  await page.getByLabel("Defect summary").fill("Recover after lost response");
  const sent = [];
  await page.route("**/nexus/v1/missions", async route => {
    const req = route.request();
    sent.push([req.headers()["idempotency-key"],req.postData()]);
    const committed = await route.fetch();
    assert.equal(committed.status(),202);
    await route.abort("failed");
  });
  await button("Create mission").click();
  await page.getByRole("dialog").getByRole("alert").waitFor();
  assert.equal(sent.length,2);
  assert.deepEqual(sent[0],sent[1]);
  await page.unrouteAll();
  await page.reload();
  await page.getByLabel("Access token").fill(reviewer);
  await button("Sign in").click();
  await page.getByRole("heading",{name:"Recover after lost response"}).waitFor();
  await page.locator(".nx-nav").getByText("All missions").click();
  await page.getByText("8 missions",{exact:true}).waitFor();
  for (const title of ["Ninth issue","Tenth issue","Eleventh issue"]) {
    await button("New mission").click();
    await page.getByLabel("Defect summary").fill(title);
    await button("Create mission").click();
    await page.getByRole("heading",{name:title}).waitFor();
    await page.locator(".nx-nav").getByText("All missions").click();
  }
  await page.getByText("11 missions",{exact:true}).waitFor();
  assert.equal(await page.locator("tbody tr").count(),10);
  await page.screenshot({path:".engines/history.png", fullPage:true});
  await page.route("**/nexus/v1/missions?*", route => route.abort());
  await button("Refresh").click();
  await page.getByText(/Displayed data may be stale/).waitFor();
  assert.equal(await page.locator("tbody tr").count(),10);
  await page.unrouteAll();
  await button("Retry").click();
  await page.getByRole("alert").waitFor({state:"hidden"});
  await button("Next page").click();
  await page.locator("tbody").getByText("Browser mission").waitFor();
  assert.equal(await page.locator("tbody tr").count(),1);
  await button("Previous page").click();
  await page.locator("tbody").getByText("Eleventh issue").waitFor();
  await button("Created").click();
  await page.locator("tbody tr").first().getByText("Browser mission").waitFor();
  await page.getByLabel("Filter by stage").selectOption("cancelled");
  await page.getByText("1 mission",{exact:true}).waitFor();
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  assert.ok(await page.locator(".nx-nav").evaluate(el => el.scrollWidth <= el.clientWidth));
  await page.screenshot({path:".engines/history-mobile.png", fullPage:true});
  await page.route("**/nexus/v1/missions?*", route => route.fulfill({
    status:403,json:{error:{code:"HISTORY_SCOPE_REVOKED"}}
  }));
  await button("Refresh").click();
  await page.getByLabel("Access token").waitFor();
  assert.equal(await page.locator("tbody tr").count(),0);
  await page.unrouteAll();
  await page.reload();
  await page.getByLabel("Access token").waitFor();
  assert.equal(
    await page.evaluate(() => Object.keys(localStorage).filter(k=>k!=="nexus-theme" || !["dark","light"].includes(localStorage.getItem(k))).length + sessionStorage.length),
    0,
  );
  await page.setViewportSize({width:1440,height:940});
  await page.getByLabel("Access token").fill(engineer);
  await button("Sign in").click();
  const navigate = name=>page.locator(".nx-nav").getByText(name,{exact:true}).click();
  await navigate("Policies & guardrails");
  await button("New policy").click();
  await page.getByLabel("Name",{exact:true}).fill("Shadow evidence");
  for(const field of ["Workflo inspection","Handrail preview"])await page.getByLabel(field).check();
  await button("Publish policy").click();
  await page.getByLabel("Test capability").waitFor();
  await navigate("Agent registry");
  await button("Register agent").click();
  await page.getByLabel("Name",{exact:true}).fill("Incident inspector");
  for(const field of ["Workflo inspection","Handrail preview"])await page.getByLabel(field).check();
  await button("Save registration").click();
  await button("Suspend").waitFor();
  await navigate("Agent runs");
  for (const [cap,expected] of [["workflo.read","completed"],["handrail.preview.read","PROPOSED"]]){
    await button("New inspection").click();
    const mission=page.locator("select[name=mission_id]");
    const option=mission.locator("option").filter({hasText:"Browser mission"});
    await mission.selectOption(await option.getAttribute("value"));
    await page.locator("select[name=capability]").selectOption(cap);
    await button("Run inspection").click();
    await page.locator(".gv-step").getByText(expected,{exact:true}).waitFor();
    await page.screenshot({path:".engines/p2-"+cap.split(".")[0]+".png",fullPage:true});
    await button("Open trace").click();
    await page.getByText("Observed · "+expected).waitFor();
    await page.getByText("Grant consumed",{exact:true}).waitFor();
    await page.screenshot({path:".engines/p3-"+cap.split(".")[0]+".png",fullPage:true});
    await navigate("Agent runs");
  }
  await navigate("Approval inbox")
  await page.getByText("Preview expired. Obtain a fresh preview.").waitFor()
  assert.equal(await page.locator(".p4 .gv-row").count(),5)
  for(let i=0;i<5;i++){
    if(i)await button("Next record").click()
    await page.getByText("Preview expired. Obtain a fresh preview.").waitFor()
    assert.equal(await button("Agree").count(),0)
    if(i===2)await page.screenshot({path:".engines/p4-inbox.png",fullPage:true})
  }
  await navigate("Evidence intelligence")
  await page.getByText("PROPOSED",{exact:true}).waitFor()
  await page.screenshot({path:".engines/p4-evidence.png",fullPage:true})
  await page.locator(".p4 .gv-row").filter({hasText:"workflo.read"}).click()
  await page.getByText("completed",{exact:true}).waitFor()
  await page.screenshot({path:".engines/p4-workflo.png",fullPage:true})
  await page.locator(".p4").getByRole("button",{name:"Incident graph"}).click();
  await page.locator(".dl-node").getByText("PROPOSED",{exact:true}).waitFor();
  await page.locator(".dl-node").getByText("completed",{exact:true}).waitFor();
  await page.screenshot({path:".engines/p5-engines.png",fullPage:true});
  assert.deepEqual(errors, []);
  console.log(
    "Chromium roles, shadow observation, export, mobile, 11-row paging, retry, lost response, reload and scope-loss checks passed",
  );
} finally {
  await browser.close();
}
