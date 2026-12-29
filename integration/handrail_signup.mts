// Private test pipe. Only Handrail's own in-memory pilot identities and temporary databases.
import assert from "node:assert/strict";
import { createInterface } from "node:readline";
import { createFullPilotHarness } from "../.engines/handrail/tests/support/integration-harness.ts";

if (process.stdin.isTTY || process.stdout.isTTY)
  throw Error("Requires test parent");
const sessions = new Map();
const letters = "ABCDE";
async function prepare({ mission, scenario, plan, reviewer }) {
  assert.match(mission, /^[a-f0-9-]{36}$/);
  assert.match(plan, /^sha256:[a-f0-9]{64}$/);
  assert(["normal", "stale", "lost_ack"].includes(scenario));
  const prior = sessions.get(mission);
  if (prior) {
    assert.equal(prior.plan, plan);
    assert.equal(prior.reviewer, reviewer);
    return prior.rows;
  }
  assert(sessions.size < 12);
  const h = await createFullPilotHarness("nexus-" + mission);
  try {
    const agent = { authorization: "Bearer " + h.agentToken };
    const session = await h.loginAndCsrf("reviewer");
    const human = {
      cookie: session.cookieHeader,
      "x-csrf-token": session.csrfToken,
    };
    const rows = [];
    for (const customer of letters) {
      const id = "cus_demo_" + customer;
      // Fixture provisioning only. The application has no target handle.
      h.execTarget(
        "INSERT INTO customers SELECT ?,account_name,support_tier,email,phone,payment_reference,version,updated_at FROM customers WHERE customer_id='cus_101'",
        [id],
      );
      const res = await h.app.inject({
        method: "POST",
        url: "/v1/change-proposals",
        headers: { ...agent, "idempotency-key": mission + "-" + customer },
        payload: {
          mode: "live",
          action_name: "customer.set_support_tier",
          action_version: 1,
          environment: "staging",
          parameters: { customer_id: id, support_tier: "priority" },
          reason: "BUG-101 " + mission + " " + plan,
        },
      });
      assert.equal(res.statusCode, 202);
      const proposal = res.json().proposal_id;
      assert(await h.edge.pollOnce());
      const { proposal: p, snapshot } = await h.service.getProposalDetails(
        h.tenantAId,
        proposal,
      );
      assert.equal(p.mode, "live");
      assert.equal(snapshot?.row_count, 1);
      assert.equal(snapshot.redacted_diff[0].before.support_tier, "standard");
      assert.equal(snapshot.redacted_diff[0].after.support_tier, "priority");
      assert.match(p.preview_digest, /^[a-f0-9]{64}$/);
      const current = h.queryTarget(
        "SELECT support_tier,version FROM customers WHERE customer_id=?",
        [id],
      )[0];
      assert.equal(current.support_tier, "standard");
      rows.push({
        customer,
        id,
        proposal,
        tenant: h.tenantAId,
        environment: h.stagingEnvId,
        preview_digest: p.preview_digest,
        policy_version: p.policy_version,
        tier: current.support_tier,
        revision: current.version,
      });
    }
    sessions.set(mission, {
      plan,
      reviewer,
      h,
      agent,
      human,
      scenario,
      rows,
      attempted: new Set(),
      next: 0,
    });
    return rows;
  } catch (e) {
    await h.cleanup();
    throw e;
  }
}

async function handle(msg) {
  if (msg.op === "prepare") return prepare(msg);
  const s = sessions.get(msg.mission);
  assert(s && s.plan === msg.plan && s.reviewer === msg.reviewer);
  const { h, agent, human, rows } = s;
  const row = rows.find((r) => r.customer === msg.customer);
  assert(
    row &&
      row.preview_digest === msg.preview_digest &&
      row.proposal === msg.proposal,
  );
  const url = "/v1/change-proposals/" + row.proposal;
  const details = async () =>
    (await h.service.getProposalDetails(h.tenantAId, row.proposal)).proposal;
  const p = await details();
  assert.equal(p.preview_digest, row.preview_digest);
  assert.equal(p.policy_version, row.policy_version);
  if (msg.op === "approve" || msg.op === "reject") {
    const expected = msg.op === "approve" ? "APPROVED" : "REJECTED";
    if (p.status !== expected) {
      const decision = await h.app.inject({
        method: "POST",
        url: url + "/" + msg.op,
        headers: human,
        payload: {
          reason: "Individual BUG-101 review " + msg.reviewer,
          ...(msg.op === "approve"
            ? {
                policy_version: row.policy_version,
                preview_digest: row.preview_digest,
              }
            : {}),
        },
      });
      assert.equal(decision.statusCode, 200);
    }
    assert.equal((await details()).status, expected);
    return { status: expected, proposal: row.proposal };
  }
  if (msg.op === "apply") {
    if (s.attempted.has(row.proposal)) return { status: "UNKNOWN_EFFECT" };
    assert.equal(letters[s.next], msg.customer);
    assert.equal(p.status, "APPROVED");
    for (const next of rows.slice(s.next))
      assert.equal(
        (await h.service.getProposalDetails(h.tenantAId, next.proposal))
          .proposal.status,
        "APPROVED",
      );
    s.attempted.add(row.proposal);
    if (s.scenario === "stale" && row.customer === "C") {
      // Inject an independent version change on the disposable fixture.
      h.execTarget(
        "UPDATE customers SET version=version+1 WHERE customer_id=?",
        [row.id],
      );
    }
    const res = await h.app.inject({
      method: "POST",
      url: url + "/apply",
      headers: agent,
    });
    assert.equal(res.statusCode, 202);
    assert(await h.edge.pollOnce());
    if (s.scenario === "lost_ack" && row.customer === "C")
      return { status: "UNKNOWN_EFFECT" };
  } else assert.equal(msg.op, "readback");
  const final = await details();
  const receipts = h.queryTarget(
    "SELECT receipt_id,affected_count,effect_digest,policy_version,action_version FROM handrail_execution_receipt WHERE proposal_id=? AND kind='apply'",
    [row.proposal],
  );
  const current = h.queryTarget(
    "SELECT support_tier,version FROM customers WHERE customer_id=?",
    [row.id],
  )[0];
  if (final.status === "STALE") {
    assert.equal(receipts.length, 0);
    assert.equal(current.support_tier, "standard");
    assert.equal(current.version, row.revision + 1);
    for (const untouched of rows.slice(s.next + 1)) {
      assert.deepEqual(
        h
          .queryTarget(
            "SELECT support_tier,version FROM customers WHERE customer_id=?",
            [untouched.id],
          )
          .map((r) => [r.support_tier, r.version]),
        [["standard", 1]],
      );
    }
    return {
      status: "STALE",
      proposal: row.proposal,
      observed_version: current.version,
    };
  }
  assert.equal(final.status, "APPLIED");
  assert.equal(receipts.length, 1);
  const receipt = receipts[0];
  assert.equal(receipt.affected_count, 1);
  assert.equal(receipt.policy_version, row.policy_version);
  assert.equal(receipt.action_version, 1);
  assert.equal(current.support_tier, "priority");
  assert.equal(current.version, row.revision + 1);
  const history = await h.app.inject({
    method: "GET",
    url: url + "/events",
    headers: agent,
  });
  assert.equal(history.json().chain_valid.valid, true);
  if (letters[s.next] === row.customer) s.next++;
  return {
    status: "APPLIED",
    receipt: receipt.receipt_id,
    proposal: row.proposal,
    effect_digest: receipt.effect_digest,
    tier: current.support_tier,
    revision: current.version,
  };
}
try {
  for await (const line of createInterface({ input: process.stdin })) {
    try {
      process.stdout.write(
        JSON.stringify({ ok: true, value: await handle(JSON.parse(line)) }) +
          "\n",
      );
    } catch (e) {
      console.error(
        "Handrail fixture rejected",
        String(e.stack)
          .split("\n")
          .find((l) => l.includes("handrail_signup.mts:")),
      );
      process.stdout.write('{"ok":false}\n');
    }
  }
} finally {
  for (const s of sessions.values()) await s.h.cleanup();
}
