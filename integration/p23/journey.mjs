import { chromium } from "playwright";
import { readFileSync } from "node:fs";
const { url, token } = JSON.parse(readFileSync(0, "utf8"));
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
});
const page = await browser.newPage();
page.setDefaultTimeout(8000);
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
async function capture(name, width, height) {
  await page.setViewportSize({ width, height });
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(200);
  if (
    await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)
  )
    throw Error("layout overflow");
  await page.screenshot({
    path: process.env.P19_SCREEN_DIR + "/" + name + ".png",
  });
}
try {
  await page.goto(url + "/console/");
  await page.getByLabel("Access token").fill(token);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page
    .getByText("Plus subscribers are charged for domestic shipping")
    .first()
    .click();
  const nav = page.getByLabel("Mission sections");
  await nav.getByText("Investigation").click();
  const root = page.locator(".cw");
  await root.getByText("Returned signed comparison").waitFor();
  await root.getByLabel("Search repository").fill("postage cost");
  await root.getByText("Direct caller").waitFor();
  await root.getByText("checkout.py", { exact: false }).first().click();
  await root.getByText("Committed source").waitFor();
  await capture("Search", 1440, 1180);
  await root.getByLabel("Search repository").fill("");
  await root.getByRole("button", { name: "fees.py", exact: true }).click();
  await root.getByRole("button", { name: "Revise", exact: true }).click();
  await capture("Investigation", 1440, 1180);
  await root.getByRole("button", { name: "Generate revision" }).click();
  await root.getByRole("button", { name: "Compare original" }).waitFor();
  await root.getByText("Returned signed comparison").waitFor();
  if ((await page.locator(".cw-events>div").count()) !== 8)
    throw Error("event count");
  await capture("Revision", 1440, 1180);
  await capture("Mobile", 390, 2660);
  await root.getByRole("button", { name: "Compare original" }).click();
  await root.getByRole("button", { name: "Compare R1" }).waitFor();
  await nav.getByText("Evidence").click();
  if ((await page.locator(".cw-table>div").count()) !== 13)
    throw Error("QA matrix");
  await page.setViewportSize({ width: 1440, height: 1190 });
  await root.getByRole("button", { name: "Endorse", exact: true }).click();
  await root.getByLabel("Review note").fill("Checked the revision.");
  await root.getByRole("button", { name: "Record feedback" }).click();
  await root.getByText("Endorsed", { exact: true }).waitFor();
  await capture("Evidence", 1440, 1240);
  if (errors.length) throw Error(errors.join(","));
  console.log(
    "Authenticated Chromium: concept search, caller, diff, revision, QA, desktop and mobile stream passed",
  );
} catch (e) {
  console.error((await page.locator("body").innerText()).slice(0, 1100));
  throw e;
} finally {
  await browser.close();
}
