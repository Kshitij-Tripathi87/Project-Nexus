import { chromium } from "playwright";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const { url, token, folder, repeat, linked } = JSON.parse(
  readFileSync(0, "utf8"),
);
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
});
try {
  const page = await browser.newPage();
  page.setDefaultTimeout(linked ? 55000 : 6000);
  page.on("pageerror", (e) => console.error(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400) console.error(r.url(), r.status());
  });
  const click = async (name) => {
    await page.getByRole("button", { name, exact: true }).click();
    await page.locator('article[aria-busy="false"]').waitFor();
  };
  const capture = async (name) => {
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    await page.screenshot({
      path: folder + "/" + name + ".png",
      fullPage: true,
    });
  };
  const base = new URL("/nexus/v1/demo", url).href;
  const headers = { Authorization: "Bearer " + token };
  const history = async () =>
    (await (await page.request.get(base, { headers })).json()).data;
  const latest = async () =>
    (
      await (
        await page.request.get(base + "/" + (await history())[0].id, {
          headers,
        })
      ).json()
    ).data;
  assert.equal((await page.request.get(base)).status(), 401);
  if (!repeat) {
    const options = {
      headers: { ...headers, "Idempotency-Key": crypto.randomUUID() },
      data: { scenario: "normal" },
    };
    const [first, second] = await Promise.all([
      page.request.post(base, options),
      page.request.post(base, options),
    ]);
    assert.equal(
      (await first.json()).data.mission,
      (await second.json()).data.mission,
    );
    assert.equal((await history()).length, 1);
    assert.equal(
      (
        await page.request.post(base, {
          ...options,
          data: { scenario: "stale" },
        })
      ).status(),
      409,
    );
    const m = await latest();
    const post = (action) =>
      page.request.post(base + "/" + m.mission, {
        headers: { ...headers, "Idempotency-Key": crypto.randomUUID() },
        data: { version: 1, action, binding: m.digest },
      });
    assert.equal((await post("cancel")).status(), 200);
    assert.equal((await post("accept")).status(), 409);
  }
  await page.goto(url);
  await page.getByLabel("Access token").fill(token);
  await click("Sign in");
  if (!repeat) {
    for (const [i, scenario] of ["normal", "stale", "lost_ack"].entries()) {
      await page.setViewportSize({ width: [1440, 1280, 1024][i], height: 920 });
      await page.getByLabel("Scenario").selectOption(scenario);
      await click("Create mission");
      if (i === 0) await capture("plan");
      const m = await latest();
      const post = async (action, binding, version = 1) =>
        page.request.post(base + "/" + m.mission, {
          headers: { ...headers, "Idempotency-Key": crypto.randomUUID() },
          data: { version, action, binding },
        });
      assert.equal((await post("check", m.digest)).status(), 409);
      assert.equal(
        (await post("accept", "sha256:" + "0".repeat(64))).status(),
        409,
      );
      await click("Accept plan");
      assert.equal((await post("accept", m.digest)).status(), 409);
      if (linked)
        await page
          .getByText("Shadow evidence received", { exact: true })
          .waitFor({ timeout: 25000 });
      await click("Run regression");
      if (i === 0) {
        await click("Plan & QA");
        await capture("qa");
        await click("Actions");
      }
      const view = await latest();
      if (linked) {
        assert.equal(view.report.assurance, "development_worker");
        assert.deepEqual(
          view.report.workflo.map((x) => [x.passed, x.failed, x.exit]),
          [
            [1, 1, 1],
            [2, 0, 0],
          ],
        );
        assert.equal(
          new Set(view.rows.map((x) => x.preview.native.proposal)).size,
          5,
        );
        assert.equal(
          new Set(view.rows.map((x) => x.preview.native.tenant)).size,
          1,
        );
        assert.equal(view.shadow.result.workflo.status, "completed");
        assert.equal(view.shadow.result.handrail.mode, "shadow");
        assert.equal(view.shadow.result.handrail.status, "PROPOSED");
        assert.match(
          view.shadow.result.handrail.preview_digest,
          /^[a-f0-9]{64}$/,
        );
        assert.equal(view.shadow.plan.mission, m.plan.fixture.shadow.mission);
        assert.deepEqual(view.events[2].detail.shadow, view.shadow.result);
      }
      assert.equal(view.report.qa, "pass");
      assert.equal(
        (await post("apply", view.rows[0].digest, view.version)).status(),
        409,
      );
      assert.equal(
        (await post("approve", m.digest, view.version)).status(),
        409,
      );
      for (const c of "ABCDE") await click("Approve " + c);
      for (const c of scenario === "normal" ? "ABCDE" : "ABC")
        await click("Apply " + c);
      const result = await latest();
      if (linked) {
        assert.equal(
          result.events.filter(
            (e) =>
              e.kind === "row_approved" &&
              e.detail.handrail.status === "APPROVED",
          ).length,
          5,
        );
        for (const row of result.rows.filter(
          (r) => r.effect === "readback_verified",
        )) {
          assert.equal(
            row.result.handrail.proposal,
            row.preview.native.proposal,
          );
          assert.equal(row.result.handrail.status, "APPLIED");
          assert(row.result.handrail.effect_digest);
        }
      }
      assert.equal(
        result.state,
        ["demo_complete", "needs_review", "queued"][i],
      );
      assert.deepEqual(
        result.rows.map((x) => x.effect),
        [
          ...Array(i ? 2 : 5).fill("readback_verified"),
          ...(i
            ? [i === 1 ? "row_stale" : "unknown_effect", "pending", "pending"]
            : []),
        ],
      );
      await capture(scenario);
      if (i === 2) {
        assert.equal(
          (await post("apply", view.rows[2].digest, result.version)).status(),
          409,
        );
        if (!linked) break;
        await click("Reconcile C");
        await click("Apply D");
        await click("Apply E");
        const repaired = await latest();
        assert.equal(repaired.state, "demo_complete");
        assert(repaired.rows[2].result.reconciled);
        assert.equal(
          new Set(repaired.rows.map((x) => x.result.receipt)).size,
          5,
        );
        await capture("reconciled");
      }
      const download = page.waitForEvent("download");
      await click("Export evidence");
      await (await download).saveAs(folder + "/" + scenario + ".json");
      await click("Missions");
    }
    if (linked) {
      await click("Create mission");
      await click("Accept plan");
      await page
        .getByText("Shadow evidence received", { exact: true })
        .waitFor();
      await click("Run regression");
      await click("Reject");
      const rejected = await latest();
      assert.equal(rejected.state, "needs_review");
      assert.equal(rejected.events.at(-1).detail.handrail.status, "REJECTED");
      assert(rejected.rows.every((r) => !r.approval));
      const denied = await page.request.post(base + "/" + rejected.mission, {
        headers: { ...headers, "Idempotency-Key": crypto.randomUUID() },
        data: {
          action: "apply",
          binding: rejected.rows[0].digest,
          version: rejected.version,
        },
      });
      assert.equal(denied.status(), 409);
    }
  } else {
    assert.equal((await history()).length, 4);
    await page.getByRole("button", { name: /BUG-101.*lost_ack/ }).click();
    await click("Reconcile C");
    await click("Apply D");
    await click("Apply E");
    const m = await latest();
    assert.equal(m.state, "demo_complete");
    assert(m.rows[2].result.reconciled);
    assert.equal(new Set(m.rows.map((x) => x.result.receipt)).size, 5);
    await click("Agent trace");
    await capture("reconciled");
    const download = page.waitForEvent("download");
    await click("Export evidence");
    await (await download).saveAs(folder + "/reconciled.json");
    console.log("Normal, stale, lost ACK, restart and reconciliation passed");
  }
} finally {
  await browser.close();
}
