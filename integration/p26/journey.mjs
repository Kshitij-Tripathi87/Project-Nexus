import { chromium } from "playwright";
import { readFileSync } from "node:fs";
const { url, token, ids } = JSON.parse(readFileSync(0, "utf8"));
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
});
try {
  for (const repo of Object.keys(ids)) {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 1300 },
    });
    page.setDefaultTimeout(12000);
    page.on("pageerror", (e) => console.error(e.message));
    await page.goto(url + "/console/");
    await page.getByLabel("Access token").fill(token);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page
      .getByText(
        repo === "click"
          ? /Group and command construction/
          : /InvalidRequirement tracebacks/,
      )
      .first()
      .click();
    await page
      .getByLabel("Mission sections")
      .getByText("Investigation")
      .click();
    const root = page.locator(".hist");
    await root.getByText("Investigate with Qwen").click();
    await root.locator("progress").waitFor();
    await root
      .getByText("Scoped match", { exact: true })
      .waitFor({ timeout: 260000 });
    await root.getByText("Both files match", { exact: false }).waitFor();
    if ((await root.locator("pre.old").count()) !== (repo === "click" ? 3 : 2))
      throw Error("incomplete diff");
    await page.screenshot({
      path: process.env.NEXUS_P26_HOME + "/" + repo + ".png",
    });
    const previous = root.getByRole("button", { name: /R1 · Revise/ });
    if (await previous.count()) {
      await previous.click();
      await root.getByText(/Default branch must|Keep the caught/).waitFor();
      console.log(repo, "rejected first revision visible");
    }
    await page.setViewportSize({ width: 390, height: 900 });
    if (
      await page.evaluate(
        () => document.documentElement.scrollWidth > innerWidth,
      )
    )
      throw Error("overflow");
    await page.close();
  }
} finally {
  await browser.close();
}
