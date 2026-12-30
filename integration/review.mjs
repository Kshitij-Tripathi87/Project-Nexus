import { chromium } from "playwright";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const { url, engineer, reviewer } = JSON.parse(readFileSync(0, "utf8"));
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
});
const errors = [];
const click = (page, name) =>
  page.getByRole("button", { name, exact: true }).click();
async function login(token) {
  const p = await browser.newPage({ viewport: { width: 1440, height: 970 } });
  p.setDefaultTimeout(10000);
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(url);
  await p.getByLabel("Access token").fill(token);
  await click(p, "Sign in");
  await p.locator(".nx-nav").waitFor();
  return p;
}
try {
  const eng = await login(engineer);
  await click(eng, "New mission");
  await eng.getByLabel("Workflow").selectOption("shadow.v1");
  await eng
    .getByLabel("Defect summary")
    .fill("Restore priority support · synthetic preview");
  await click(eng, "Create mission");
  await eng.getByText("Plan · revision 1").waitFor();
  const rev = await login(reviewer);
  await rev.locator(".missionRow").first().click();
  await click(rev, "Accept plan");
  await rev.getByLabel("Reason").fill("Inspect one synthetic staging proposal");
  await rev
    .getByRole("dialog")
    .getByRole("button", { name: "Accept plan" })
    .click();
  await rev
    .getByRole("heading", { name: "Engine observations", exact: true })
    .waitFor({ timeout: 30000 });
  await rev.locator(".nx-nav").getByText("Approval inbox").click();
  await rev.getByText("cus_101", { exact: true }).waitFor();
  assert.equal(await rev.locator(".p4-change div").last().textContent(), "Proposedpriority");
  await rev.screenshot({ path: ".engines/p4-fresh.png", fullPage: true });
  const posts = [];
  rev.on("request", (r) => {
    if (r.method() !== "GET") posts.push(new URL(r.url()).pathname);
  });
  await click(rev, "Disagree");
  await click(rev, "Record feedback");
  await rev.getByText("Recorded", { exact: true }).waitFor();
  assert.equal(posts.length, 1);
  assert.match(posts[0], /\/shadow-review$/);
  await rev.screenshot({ path: ".engines/p4-disagree.png", fullPage: true });
  await rev.locator(".nx-nav").getByText("Governance audit").click();
  await rev.getByText("shadow reviewed", { exact: true }).waitFor();
  await rev.getByText("disagree", { exact: true }).waitFor();
  assert.deepEqual(errors, []);
  console.log(
    "Fresh simulated preview, independent disagreement and audit passed",
  );
} finally {
  await browser.close();
}
