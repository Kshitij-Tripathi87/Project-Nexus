import { chromium } from "playwright";
import { spawn } from "node:child_process";
import assert from "node:assert/strict";
const child = spawn(process.execPath, ["server.js"], {
  env: { ...process.env, PORT: "4273", NEXUS_DB: ":memory:" },
  windowsHide: true,
});
let browser;
try {
  await new Promise((resolve, reject) => {
    child.stdout.once("data", resolve);
    child.once("exit", reject);
  });
  browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
  const page = await browser.newPage({
    viewport: { width: 1536, height: 1024 },
  });
  page.setDefaultTimeout(4000);
  page.on("pageerror", console.error);
  await page.goto("http://127.0.0.1:4273");
  await page.getByText("#1847", { exact: true }).first().waitFor();
  await page.screenshot({ path: "smoke.png" });
  for (const width of [1536, 1366, 1280, 390]) {
    await page.setViewportSize({ width, height: 900 });
    console.log(
      width,
      await page.evaluate(() => [
        document.body.scrollWidth,
        ...Array.from(
          document.querySelectorAll(".scroll"),
          (el) => el.scrollWidth - el.clientWidth,
        ),
      ]),
    );
    assert(await page.evaluate(() => document.body.scrollWidth <= innerWidth));
  }
  await page.getByLabel("Menu", { exact: true }).click();
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Missions");
  await click("New mission");
  await page.getByLabel("Mission title").fill("Signup tier check");
  for (const label of [
    "Create mission",
    "Accept plan",
    "Run checks",
    "Approve repair",
  ])
    await click(label);
  await page.getByText("Stored tier matches Pro.").waitFor();
  await page.reload();
  await page.locator("input").first().fill("Signup tier check");
  await page.getByText("Verified", { exact: true }).waitFor();
  console.log("Browser flow passed");
} finally {
  await browser?.close();
  child.kill();
}
