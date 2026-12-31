import { chromium } from "playwright";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const { url, token, mid } = JSON.parse(readFileSync(0, "utf8"));
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
});
try {
  const page = await browser.newPage({
    viewport: { width: 1480, height: 1000 },
    timezoneId: "Asia/Kolkata",
  });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.setDefaultTimeout(7500);
  const button = (name) => page.getByRole("button", { name, exact: true });
  const tab = (name) =>
    page.locator(".ix-tabs").getByRole("button", { name, exact: true }).click();
  const shot = async (name) => {
    await page.evaluate(async () => {
      await document.fonts.ready;
      window.scrollTo(0, 0);
    });
    assert.ok(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      name,
    );
    await page.screenshot({
      path: ".engines/p14-" + name + ".png",
      fullPage: true,
      animations: "disabled",
    });
  };
  await page.goto(new URL("/console/", url).href);
  await page.getByLabel("Access token").fill(token);
  await button("Sign in").click();
  const title = page
    .locator("tbody")
    .getByText("Check priority routing for paid accounts");
  await title.waitFor();
  await shot("missions");
  await title.click();
  await page.locator(".ix-focus").waitFor();
  assert.ok(
    await page
      .locator(".ix-tabs")
      .evaluate((n) => n.scrollWidth <= n.clientWidth),
    "desktop tabs clipped",
  );
  assert.ok(page.url().includes(mid));
  const verification = page.getByRole("region", {
    name: "Verification status",
  });
  await verification.getByText("6 tests passed").waitFor();
  await verification.getByText("Unconfirmed", { exact: true }).waitFor();
  const proof = page.getByRole("region", { name: "Support-tier regression" });
  await proof.getByText("8 of 8 passed").waitFor();
  await proof.getByText("1 failed · 7 passed").waitFor();
  await proof.getByText("AWS package matched · v1").waitFor();
  assert.equal(
    await proof
      .locator(".tier-heading")
      .evaluate((el) => getComputedStyle(el).backgroundColor),
    "rgba(0, 0, 0, 0)",
  );
  await shot("overview");
  await verification.getByText("Workflo deployment provider").click();
  await verification.getByRole("status").waitFor();
  await shot("assurance");
  await verification.getByText("Workflo deployment provider").click();
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("mobile-overview");
  await page.setViewportSize({ width: 1480, height: 1000 });
  await tab("Investigation");
  await proof.getByText("test_active_pro").waitFor();
  await shot("inspection");
  await tab("Delivery");
  await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
  assert.ok(
    await page
      .locator(".nx-identifier button:visible")
      .first()
      .evaluate((el) => el.offsetWidth <= 32),
  );
  await page.locator(".nx-identifier button:visible").first().click();
  assert.equal(
    await page.evaluate(() => navigator.clipboard.readText()),
    await page.locator(".nx-identifier span:visible").first().textContent(),
  );
  await page
    .locator(".nx-identifier button svg.lucide-check")
    .waitFor({ state: "hidden" });
  await shot("delivery");
  await tab("Record review");
  for (let i = 1; i <= 5; i++) {
    await page
      .getByText("Record " + "ABCDE"[i - 1] + " · " + i + " of 5")
      .waitFor();
    if (i === 3) await shot("review");
    await button("Agree with preview").click();
    await page.locator(".ix-head strong.ix-agree").waitFor();
    if (i < 5) await button("Next record").click();
  }
  await shot("reviewed");
  await tab("Evidence");
  await page.getByText("Evidence lineage · Record E").waitFor();
  await shot("lineage");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("mobile");
  await page.setViewportSize({ width: 1480, height: 1000 });
  await tab("Timeline");
  await shot("timeline");
  await button("Switch to light theme").click();
  await tab("Overview");
  await shot("light");
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
