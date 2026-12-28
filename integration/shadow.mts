// Test fixture only. No production endpoint or external credentials.
import { createFullPilotHarness } from "../.engines/handrail/tests/support/integration-harness.ts";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { once } from "node:events";

const h = await createFullPilotHarness("nexus-shadow");
const target = () => h.queryTarget("SELECT support_tier, version FROM customers WHERE customer_id = 'cus_101'");
const before = target();
try {
  assert.equal(before.length, 1);
  const created = await h.app.inject({
    method: "POST", url: "/v1/change-proposals",
    headers: { authorization: "Bearer " + h.agentToken, "idempotency-key": "nexus-shadow-01" },
    payload: {
      action_name: "customer.set_support_tier", action_version: 1,
      environment: "staging", mode: "shadow", reason: "Nexus read-only integration test",
      parameters: { customer_id: "cus_101", support_tier: "priority" }
    }
  });
  assert.equal(created.statusCode, 202);
  const proposal = created.json().proposal_id;
  assert.equal(await h.edge.pollOnce(), true);
  const path = "/v1/change-proposals/" + proposal;
  const details = await h.service.getProposalDetails(h.tenantAId, proposal);
  assert.equal(details.snapshot?.row_count, 1);
  assert.equal(details.proposal.mode, "shadow");
  // Dedicated synthetic tenant. Permit only inspections and the bounded shadow operation.
  const paths = new Set([path]);
  const server = createServer(async (req, res) => {
    const headers = { authorization: req.headers.authorization ?? "" };
    if (req.method === "GET" && req.url && (paths.has(req.url) || req.url==="/health")) {
      const result = await h.app.inject({method:"GET",url:req.url,headers});
      return res.writeHead(result.statusCode,{"Content-Type":"application/json"}).end(result.body);
    }
    if (req.method !== "POST" || req.url !== "/v1/change-proposals") return res.writeHead(404).end();
    let text="";
    for await (const chunk of req) text+=chunk;
    const payload=JSON.parse(text);
    if (payload.mode!=="shadow" || payload.environment!=="staging" ||
        payload.action_name!=="customer.set_support_tier" || payload.parameters.customer_id!=="cus_101")
      return res.writeHead(403).end();
    const result=await h.app.inject({method:"POST",url:req.url,headers:{...headers,
        "idempotency-key":String(req.headers["idempotency-key"])},payload});
    if(result.statusCode===202){
      const id=result.json().proposal_id;
      paths.add("/v1/change-proposals/"+id);
      assert.equal(await h.edge.pollOnce(),true);
      const detail=await h.service.getProposalDetails(h.tenantAId,id);
      assert.equal(detail.snapshot?.row_count,1);
      assert.equal(detail.proposal.mode,"shadow");
    }
    res.writeHead(result.statusCode,{"Content-Type":"application/json"}).end(result.body);
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const {port} = server.address() as import("node:net").AddressInfo;
  // Private pipe to the parent test process, never a log or persisted artifact.
  if (process.stdout.isTTY) throw Error("Requires integration test parent");
  process.stdout.write(JSON.stringify({port, proposal, tenant:h.tenantAId,
    environment:h.stagingEnvId, shadowToken:h.agentToken, token:h.readOnlyToken})+"\n");
  process.stdin.resume();
  await once(process.stdin, "end");
  server.close();
  assert.deepEqual(target(), before);
  assert.equal(h.cpDb.prepare("SELECT count(*) AS n FROM outbox_events WHERE task_type!='PREVIEW'").get().n, 0);
} finally {
  await h.cleanup();
}
