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
  await page.getByText("Inspect patch and signed evidence").click();
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 960 });
    await page.waitForTimeout(200);
    await page.screenshot({
      path: process.env.P19_SCREEN_DIR + "/p19-" + width + ".png",
      fullPage: true,
    });
    if (
      await page.evaluate(
        () => document.documentElement.scrollWidth > innerWidth,
      )
    )
      throw Error("overflow");
  }
  console.log("Authenticated desktop and mobile evidence view passed");
} catch (e) {
  console.error((await page.locator("body").innerText()).slice(-640));
  throw e;
} finally {
  await browser.close();
}
