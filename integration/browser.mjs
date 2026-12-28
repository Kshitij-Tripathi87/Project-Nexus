import { chromium } from "playwright";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const { url, reader, reviewer } = JSON.parse(readFileSync(0, "utf8"));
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
  await page.getByText("Synthetic pilot · No target writes").waitFor();
  await button("New mission").click();
  await page.keyboard.press("Escape");
  await page.getByRole("dialog").waitFor({ state: "hidden" });
  assert.ok(
    await button("New mission").evaluate((el) => el === document.activeElement),
  );
  await button("New mission").click();
  await page.getByLabel("Workflow").selectOption("shadow.v1");
  await page.getByLabel("Mission title").fill("Browser mission");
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
  await page.getByText("Engine observations").waitFor({ timeout: 30000 });
  await page.getByText("4 of 4 calls reserved").waitFor();
  await page.getByText("unverified", { exact: true }).waitFor();
  const download = page.waitForEvent("download");
  await button("Export evidence").click();
  await (await download).saveAs(".engines/browser-export.json");
  await page.screenshot({ path: ".engines/mission.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.screenshot({ path: ".engines/mobile.png", fullPage: true });
  await page.setViewportSize({ width: 1440, height: 940 });
  await page.locator("nav").getByText("Overview").click();
  await page.getByText("Mission history").waitFor();
  await page.screenshot({ path: ".engines/overview.png" });
  await page.route("**/nexus/v1/missions?*", (r) => r.abort());
  await button("Refresh").click();
  await page.getByRole("alert").waitFor();
  assert.ok(await button("New mission").isDisabled());
  await page.unrouteAll();
  await button("Refresh").click();
  await button("New mission").click();
  await page.getByLabel("Mission title").fill("Stop here");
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
  await page.reload();
  await page.getByLabel("Access token").waitFor();
  assert.equal(
    await page.evaluate(() => localStorage.length + sessionStorage.length),
    0,
  );
  assert.deepEqual(errors, []);
  console.log(
    "Chromium roles, revision, shadow observation, export, responsive width, outage, cancellation and reload passed",
  );
} finally {
  await browser.close();
}
