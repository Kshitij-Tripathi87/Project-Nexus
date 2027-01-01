import { chromium } from "playwright";
import { readFileSync } from "node:fs";
const { token, url, ticket } = JSON.parse(readFileSync(0, "utf8"));
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1300 },
  });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.setDefaultTimeout(20000);
  await page.goto(url + "/console/");
  await page.getByLabel("Access token").fill(token);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByText(ticket).first().click();
  await page.getByLabel("Mission sections").getByText("Investigation").click();
  const root = page.locator(".diag");
  await root.getByText("Start investigation").click();
  await root.locator("progress").waitFor();
  await root.locator(".edge").first().click();
  await root.getByText("Signed receipt digest").waitFor({ timeout: 320000 });
  await page.screenshot({ path: process.env.NEXUS_P26_HOME + "/graph.png" });
  await page.setViewportSize({ width: 390, height: 890 });
  if (
    (await page.evaluate(
      () => document.documentElement.scrollWidth > innerWidth,
    )) ||
    errors.length
  )
    throw Error("rendering " + errors);
} finally {
  await browser.close();
}
