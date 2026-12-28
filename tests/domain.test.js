import test from "node:test";
import assert from "node:assert/strict";
import { open } from "../domain.js";
const mission = {
  title: "Tier correction",
  repo: "workflo-ui",
  env: "Development",
};
test("approval requires accepted plan and checks, records read-back and rejects replay", () => {
  const db = open(":memory:", false);
  assert.throws(() => db.create({ ...mission, env: "unknown" }));
  let m = db.create(mission);
  const change = (action) => db.change({ ...m, action });
  assert.throws(() => change("Approve repair"));
  m = change("Accept plan");
  assert.throws(() => change("Approve repair"));
  m = change("Run checks");
  const result = change("Approve repair");
  assert.equal(result.status, "Verified");
  assert.throws(() => change("Approve repair"));
  assert.throws(() => db.change({ ...result, action: "Cancel" }));
  assert.deepEqual(
    db.events(m.id).map((e) => e.action),
    [
      "Mission created",
      "Accept plan",
      "Run checks",
      "Approve repair",
      "Repair executed",
      "Read-back",
    ],
  );
  db.close();
});
test("expired preview cannot execute and cancellation is terminal", (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: 100000000 });
  const db = open(":memory:", false);
  let m = db.create(mission);
  const step = (action) => (m = db.change({ ...m, action }));
  step("Accept plan");
  step("Run checks");
  t.mock.timers.tick(900000);
  assert.equal(step("Approve repair").status, "Stale preview");
  step("Run checks");
  step("Cancel");
  assert.throws(() => step("Approve repair"));
  db.close();
});
