// Disposable native staging. No live environment, approval endpoint or target write permission.
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { once } from "node:events";
import { DatabaseSync } from "node:sqlite";
import {
  createHash,
  generateKeyPairSync,
  randomBytes,
  randomUUID,
} from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

import { buildControlPlaneApp } from "@handrail/control-plane-api";

import {
  ActionRegistry,
  DEFAULT_CUSTOMER_SET_SUPPORT_TIER_YAML,
  signEnvelope,
} from "@handrail/action-contracts";
import { canonicalizeJson } from "@handrail/contracts";
import { createSqliteAdapter } from "@handrail/db-adapters";
import {
  EdgeGateway,
  EdgeLocalStore,
  type EdgeControlPlaneClient,
} from "@handrail/edge-gateway-core";
import type { PolicyRuleSetV2 } from "@handrail/policy";
import {
  ControlPlaneService,
  generateAgentToken,
  openControlPlaneSqlite,
  SqliteControlPlaneStore,
} from "@handrail/proposal-domain";

const ROOT = process.argv[2];
const dir = import.meta.dirname;
const secret = () => randomBytes(32).toString("hex");
const nowIso = new Date().toISOString();
const futureExp = new Date(Date.now() + 3600000).toISOString();
const keyPair = generateKeyPairSync("ed25519", {
  publicKeyEncoding: { type: "spki", format: "pem" },
  privateKeyEncoding: { type: "pkcs8", format: "pem" },
});
const kid = "nexus-disposable";
const [orgId, tenantId, environmentId, edgeId] = Array.from({ length: 4 }, () =>
  randomUUID(),
);
const edgeToken = secret();
const sql = (file: string) =>
  readFileSync(resolve(ROOT, "db", file + ".sql"), "utf8");
const cpDb = openControlPlaneSqlite(resolve(dir, "cp.sqlite"));
for (const name of [
  "001_control_plane",
  "002_backend_scale_and_harness",
  "003_production_identity_and_lifecycle",
  "004_billing_metering_and_subscriptions",
  "005_edge_credentials",
  "006_durable_notification_envelopes",
  "007_durable_billing_and_seat_caps",
  "008_evidence_v2_and_key_lifecycle",
  "009_checkpoint_outbox_and_anchors",
  "010_durable_restart_recovery",
  "011_integrations_registry",
  "012_alerts_and_incidents",
  "013_developer_role_and_session_revocation",
  "014_alert_signals_worker_health_and_tenant_fks",
])
  cpDb.exec(sql("sqlite/" + name));
const targetPath = resolve(dir, "customers.sqlite");
const seed = new DatabaseSync(targetPath);
seed.exec(sql("target/002_customers_sqlite"));
const affected = JSON.parse(readFileSync(resolve(dir, "affected.json"), "utf8"));
assert.deepEqual(Object.keys(affected), ["cus_101", "cus_102", "cus_103", "cus_104", "cus_105"]);
assert.ok(Object.values(affected).every(value => value === "standard"));
for (let i = 101; i <= 105; i++)
  seed
    .prepare(
      "INSERT INTO customers(customer_id,account_name,support_tier,email,phone,payment_reference,version,updated_at) VALUES(?,?,?,?,?,?,1,?)",
    )
    .run(
      "cus_" + i,
      "Staging " + i,
      affected["cus_" + i],
      i + "@example.invalid",
      "000" + i,
      "ref_" + i,
      nowIso,
    );
seed.close();
const data = new DatabaseSync(targetPath, { readOnly: true });
data.exec("PRAGMA query_only=ON");
const target = () =>
  data.prepare("SELECT * FROM customers ORDER BY customer_id").all();
const before = target();
assert.equal(before.length, 5);
cpDb
  .prepare(
    "INSERT INTO organizations(id,name,region,status,created_at) VALUES(?,?,?,'active',?)",
  )
  .run(orgId, "Nexus staging", "us-east-1", nowIso);
cpDb
  .prepare(
    "INSERT INTO tenants(id,organization_id,isolation_mode,retention_days,status,created_at) VALUES(?,?,'shared_rls',1,'active',?)",
  )
  .run(tenantId, orgId, nowIso);
cpDb
  .prepare(
    "INSERT INTO environments(id,tenant_id,name,write_enabled,kill_switch_state,updated_at) VALUES(?,?,'staging',0,0,?)",
  )
  .run(environmentId, tenantId, nowIso);
const mainTok = generateAgentToken("ag1");
const agentId = randomUUID();
const insertAgent = cpDb.prepare(
  `INSERT INTO agent_clients (id, tenant_id, environment_id, client_id, key_id, token_hash, audience, scopes_json, expires_at, revoked_at, created_at)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)`,
);
insertAgent.run(
  agentId,
  tenantId,
  environmentId,
  "support-agent-staging",
  mainTok.keyId,
  mainTok.tokenHash,
  "handrail-api",
  JSON.stringify(["read", "propose", "action:customer.set_support_tier"]),
  futureExp,
  nowIso,
);

const defaultDef = new ActionRegistry().registerYaml(
  DEFAULT_CUSTOMER_SET_SUPPORT_TIER_YAML,
);
assert.equal(defaultDef.limits.max_rows, 1);
const insertDef = cpDb.prepare(
  `INSERT INTO action_definitions (id, tenant_id, action_name, version, definition_json, max_rows, enabled, created_at)
     VALUES (?, ?, ?, ?, ?, ?, 1, ?)`,
);
insertDef.run(
  randomUUID(),
  tenantId,
  defaultDef.action,
  defaultDef.version,
  canonicalizeJson(defaultDef),
  defaultDef.limits.max_rows,
  nowIso,
);

function sha256Hex(v: unknown) {
  return createHash("sha256").update(canonicalizeJson(v), "utf8").digest("hex");
}
const envId = environmentId;
const rules: PolicyRuleSetV2 = {
  schema_version: 1,
  policy_id: "shadow-staging",
  version: 1,
  environment: "staging",
  valid_until: futureExp,
  default_decision: "deny",
  rules: [
    {
      action: defaultDef.action,
      allowed_environments: ["staging"],
      decision: "require_approval",
      approver_role: "reviewer",
      approval_ttl_seconds: 900,
    },
  ],
};
const unsignedRow = {
  id: randomUUID(),
  tenant_id: tenantId,
  environment_id: envId,
  version: 1,
  digest: sha256Hex(rules),
  rules,
  kid,
  valid_until: rules.valid_until,
  published_by: "system-seed",
  published_at: nowIso,
};
const sig = signEnvelope(unsignedRow, keyPair.privateKey);
cpDb
  .prepare(
    `INSERT INTO policy_versions (id, tenant_id, environment_id, version, digest, rules_json, signature, kid, valid_until, published_by, published_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
  )
  .run(
    unsignedRow.id,
    tenantId,
    envId,
    1,
    unsignedRow.digest,
    canonicalizeJson(rules),
    sig,
    kid,
    unsignedRow.valid_until,
    "system-seed",
    nowIso,
  );

const store = new SqliteControlPlaneStore(cpDb);
const service = new ControlPlaneService(
  store,
  {
    signingKid: kid,
    signingPrivateKeyPem: keyPair.privateKey,
    signingPublicKeyPem: keyPair.publicKey,
    expectedAudience: "handrail-api",
    allowLoopbackWebhooks: false,
    rateLimitMax: 500,
    rateLimitWindowMs: 60000,
  },
  () => new Date(),
);
await service.ensureSigningKeyRegistered();
const app = await buildControlPlaneApp({
  store,
  service,
  cookieSecret: secret(),
  csrfSecret: secret(),
  edgeTokensByToken: { [edgeToken]: { edgeId, tenantId, environmentId } },
  logger: false,
});
const origin = await app.listen({ host: "127.0.0.1", port: 0 });
const localStore = new EdgeLocalStore(resolve(dir, "edge.sqlite"));
try {
  const send = async (path: string, body?: unknown) => {
    const r = await fetch(origin + "/edge/v1/" + path, {
      method: body ? "POST" : "GET",
      headers: {
        authorization: "Bearer " + edgeToken,
        ...(body ? { "content-type": "application/json" } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!r.ok) throw Error("Edge " + path + " " + r.status);
    return r.status === 204 ? null : r.json();
  };
  const client: EdgeControlPlaneClient = {
    getKeys: () => send("keys"),
    fetchCurrentBundle: () =>
      send("policy-bundles/current", {
        tenant_id: tenantId,
        environment_id: environmentId,
      }),
    heartbeat: (p) => send("heartbeat", p),
    claimWork: (p) => send("work/claim", p),
    ackTask: (id, p) => send("tasks/" + encodeURIComponent(id) + "/ack", p),
    completeWork: (p) => send("work/complete", p),
  };
  const edge = new EdgeGateway({
    client,
    localStore,
    adapters: { crm_primary: createSqliteAdapter(data) },
    config: {
      edgeId,
      tenantId,
      environmentId,
      environmentName: "staging",
      shadowOnly: true,
      policyBundleMaxAgeSeconds: 300,
      preimageKeyId: "ephemeral",
      preimageKeysById: { ephemeral: randomBytes(32) },
    },
  });
  await edge.refreshBundle();
  const path = "/v1/change-proposals";
  const paths = new Set<string>();
  async function propose(
    customer: string,
    key: string,
    authorization: string,
    reason: string,
  ) {
    const r = await fetch(origin + path, {
      method: "POST",
      headers: {
        authorization,
        "idempotency-key": key,
        "content-type": "application/json",
      },
      body: JSON.stringify({
        action_name: "customer.set_support_tier",
        action_version: 1,
        environment: "staging",
        mode: "shadow",
        reason,
        parameters: { customer_id: customer, support_tier: "priority" },
      }),
    });
    assert.equal(r.status, 202);
    const result = await r.json();
    assert.equal(await edge.pollOnce(), true);
    paths.add(path + "/" + result.proposal_id);
    return result;
  }
  const sources = [];
  for (let i = 101; i <= 105; i++) {
    const customer = "cus_" + i;
    const r = await propose(
      customer,
      "p10-staging-" + i,
      "Bearer " + mainTok.token,
      "Read-only staging review",
    );
    sources.push({ proposal: r.proposal_id, customer });
  }
  const server = createServer(async (req, res) => {
    try {
      const authorization = req.headers.authorization || "";
      if (req.method === "GET" && req.url && paths.has(req.url)) {
        const r = await fetch(origin + req.url, { headers: { authorization } });
        res
          .writeHead(r.status, { "content-type": "application/json" })
          .end(await r.text());
        return;
      }
      if (req.method === "POST" && req.url === path) {
        let raw = "";
        for await (const chunk of req) {
          raw += chunk;
          if (raw.length > 4096) throw Error();
        }
        const p = JSON.parse(raw);
        assert.equal(p.mode, "shadow");
        assert.equal(p.environment, "staging");
        assert.equal(p.action_name, "customer.set_support_tier");
        assert.equal(p.action_version, 1);
        assert.deepEqual(p.parameters, {
          customer_id: "cus_101",
          support_tier: "priority",
        });
        const result = await propose(
          "cus_101",
          String(req.headers["idempotency-key"]),
          authorization,
          p.reason,
        );
        res
          .writeHead(202, { "content-type": "application/json" })
          .end(JSON.stringify(result));
        return;
      }
      res.writeHead(403).end();
    } catch {
      res.writeHead(503).end();
    }
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  if (process.stdout.isTTY) throw Error("Private pipe required");
  process.stdout.write(
    JSON.stringify({
      sources,
      port: (server.address() as any).port,
      tenant: tenantId,
      environment: environmentId,
      token: mainTok.token,
    }) + "\n",
  );
  process.stdin.resume();
  await once(process.stdin, "end");
  server.close();
  const after = target();
  assert.deepEqual(after, before);
  const nonPreview = cpDb
    .prepare("SELECT count(*) AS n FROM outbox_events WHERE task_type!='PREVIEW'")
    .get().n;
  assert.equal(nonPreview, 0);
  assert.equal(paths.size, 6);
  writeFileSync(resolve(dir, "shadow-readback.json"), JSON.stringify({
    mode: "disposable_shadow",
    previews: paths.size,
    rows: after.length,
    before_digest: sha256Hex(before),
    after_digest: sha256Hex(after),
    non_preview_tasks: nonPreview,
  }));
  console.error(
    "Handrail: 6 native previews, 5 unchanged target rows, 0 non-preview tasks",
  );
} finally {
  await app.close();
  localStore.close();
  data.close();
  cpDb.close();
}
