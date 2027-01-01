import { chromium } from "playwright";
import { readFileSync } from "node:fs";
const { url, token } = JSON.parse(readFileSync(0, "utf8"));
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
});
const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
page.setDefaultTimeout(6000);
page.on("pageerror", (e) => console.error(e.message));
try {
  await page.goto(url + "/console/");
  await page.getByLabel("Access token").fill(token);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page
    .getByText("Active Pro accounts receive standard support")
    .first()
    .click();
  await page.getByText("Change verification", { exact: true }).waitFor();
  await page.getByText("Investigation", { exact: true }).first().click();
  await page.getByRole("button", { name: "Full file" }).click();
  await page.getByText("import hashlib", { exact: true }).waitFor();
  await page.getByRole("button", { name: "Changes only" }).click();
  await page.getByText("4 alternatives").click();
  await page.getByText("plan + pro · 0 mismatches").waitFor();
  await page.getByText("Signed evidence", { exact: true }).first().click();
  await page.locator(".er-receipt code").nth(4).waitFor();
  await page.locator(".er-receipt summary").click();
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: width === 1440 ? 1140 : 2020 });
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(200);
    if (
      await page
        .locator(".er-count")
        .evaluateAll((nodes) =>
          nodes.some(
            (el) => el.scrollWidth > el.clientWidth + 1 || el.offsetHeight > 25,
          ),
        )
    )
      throw Error("QA count clipping");
    await page.screenshot({
      path: process.env.P19_SCREEN_DIR + "/p21-" + width + ".png",
      fullPage: false,
    });
    if (
      await page.evaluate(
        () => document.documentElement.scrollWidth > innerWidth,
      )
    )
      throw Error("overflow");
  }
  await page.setViewportSize({ width: 1440, height: 1060 });
  await page
    .locator("nav")
    .getByText("Evidence", { exact: true })
    .last()
    .click();
  const graph = page.locator(".lg-root");
  await graph.getByText("QA receipt", { exact: true }).last().waitFor();
  await graph.locator(".lg-map").getByText("Deployment").click();
  await graph.getByText(/Deployment observer required/).waitFor();
  await graph.getByText("All 11 cases").click();
  if ((await graph.locator(".lg-result").count()) !== 11)
    throw Error("missing comparisons");
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.setViewportSize({ width: 1440, height: 1380 });
  await page.screenshot({ path: process.env.P19_SCREEN_DIR + "/cases.png" });
  await graph.getByText("Changes only").click();
  await graph.locator(".lg-map").getByText("QA receipt").click();
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: width === 1440 ? 1060 : 1500 });
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(200);
    if (
      await page.evaluate(
        () => document.documentElement.scrollWidth > innerWidth,
      )
    )
      throw Error("graph overflow");
    await page.screenshot({
      path: process.env.P19_SCREEN_DIR + "/graph-" + width + ".png",
    });
  }
  console.log(
    "Graph navigation, missing proof and all eleven paired outcomes passed",
  );
  console.log("Authenticated desktop and mobile evidence view passed");
} catch (e) {
  console.error((await page.locator("body").innerText()).slice(-640));
  throw e;
} finally {
  await browser.close();
}
