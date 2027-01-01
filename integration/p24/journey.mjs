import { chromium } from "playwright";
import { readFileSync } from "node:fs";
const { url, token, note } = JSON.parse(readFileSync(0, "utf8"));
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
    .getByText("Plus members pay shipping and lose refund credit")
    .first()
    .click();
  const nav = page.getByLabel("Mission sections");
  await nav.getByText("Investigation").click();
  const root = page.locator(".cw");
  await root.getByText("Returned signed comparison").waitFor();
  await root.getByLabel("Search repository").fill("freight and reimbursement");
  await root
    .getByText(/Cosine/)
    .first()
    .waitFor();
  await root.getByRole("button", { name: /credits.py/ }).click();
  await root
    .getByText(/def refund_credit/)
    .first()
    .waitFor();
  await capture("Search", 1440, 1210);
  await root.getByLabel("Search repository").fill("");
  await root.getByRole("button", { name: "fees.py", exact: true }).click();
  await root.getByRole("button", { name: "Revise", exact: true }).click();
  await root.getByLabel("Revision instruction").fill(note);
  await capture("Investigation", 1440, 1180);
  await root.getByRole("button", { name: "Generate revision" }).click();
  await root.getByRole("button", { name: "Compare original" }).waitFor();
  await root.getByText("Returned signed comparison").waitFor();
  if ((await page.locator(".cw-events>div").count()) !== 8)
    throw Error("event count");
  await root.getByRole("button", { name: "credits.py", exact: true }).click();
  await root
    .getByText(/if destination ==/)
    .first()
    .waitFor();
  await capture("Revision", 1440, 1240);
  await capture("Mobile", 390, 2660);
  await root.getByRole("button", { name: "Compare original" }).click();
  await root.getByRole("button", { name: "Compare R1" }).waitFor();
  await nav.getByText("Evidence").click();
  await root.getByRole("button", { name: "All 40 cases" }).click();
  if ((await page.locator(".cw-table>div").count()) !== 41)
    throw Error("QA matrix");
  await root.getByRole("button", { name: "Only changes" }).click();
  await page.setViewportSize({ width: 1440, height: 1190 });
  await root.getByRole("button", { name: "Endorse", exact: true }).click();
  await root
    .getByLabel("Review note")
    .fill("Reviewed both fee and credit rules.");
  await root.getByRole("button", { name: "Record feedback" }).click();
  await root.getByText("Endorsed", { exact: true }).waitFor();
  await capture("Evidence", 1440, 1240);
  if (errors.length) throw Error(errors.join(","));
  console.log(
    "Authenticated Chromium: embedding search, two files, diff, revision, QA, desktop and mobile stream passed",
  );
} catch (e) {
  console.error((await page.locator("body").innerText()).slice(0, 1100));
  throw e;
} finally {
  await browser.close();
}
