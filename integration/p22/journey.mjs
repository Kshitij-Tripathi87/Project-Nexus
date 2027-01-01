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
    .getByText("Plus subscribers are charged for domestic shipping")
    .first()
    .click();
  const nav = page.getByLabel("Mission sections");
  await nav.getByText("Investigation").click();
  await page.getByRole("button", { name: "checkout.py" }).click();
  await page.getByLabel("Review note").fill(note);
  await page.getByRole("button", { name: "Request revision" }).click();
  await capture("Investigation", 1440, 1150);
  await capture("Mobile", 390, 1890);
  await page.getByRole("button", { name: "Record feedback" }).click();
  await page.getByText("Revision requested", { exact: true }).waitFor();
  await nav.getByText("Evidence").click();
  if ((await page.locator(".rl-row").count()) !== 13) throw Error("matrix");
  await capture("Evidence", 1440, 1160);
  await capture("Evidence-Mobile", 390, 1830);
  if (errors.length) throw Error(errors.join(","));
  console.log(
    "Authenticated browser: inspected caller, requested revision, verified 12 QA rows on desktop and mobile",
  );
} finally {
  await browser.close();
}
