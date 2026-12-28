import { DatabaseSync } from "node:sqlite";
export const repos = [
  "workflo-ui",
  "platform-api",
  "core-services",
  "billing-service",
  "auth-service",
  "payments-service",
  "webhooks",
  "security",
];
export const envs = ["Development", "Staging", "Production"];
const titles = [
  "Fix signup tier bug",
  "Repair customer data",
  "Update config",
  "Data reconciliation",
  "Hotfix API issue",
  "Payments service update",
  "Fix webhook retry logic",
  "Security policy update",
];
const states = [
  "In progress",
  "Pending approval",
  "In progress",
  "Needs review",
  "Failed",
  "Verified",
  "Reconciled",
  "Verified",
  "Stale preview",
  "Failed",
  "Plan review",
  "In progress",
  "Pending approval",
];
const day = 86400000;
const fail = (message) => {
  throw Error(message);
};
export function open(path = "workspace.sqlite", seed = true) {
  const db = new DatabaseSync(path);
  db.exec(
    "CREATE TABLE IF NOT EXISTS missions(id INTEGER PRIMARY KEY, body TEXT); CREATE TABLE IF NOT EXISTS events(mid INTEGER, version INTEGER, body TEXT, PRIMARY KEY(mid,version)); CREATE TABLE IF NOT EXISTS fixture(mid INTEGER PRIMARY KEY, tier TEXT)",
  );
  const unpack = (r) => JSON.parse(r.body);
  function transaction(fn) {
    db.exec("BEGIN IMMEDIATE");
    try {
      const result = fn();
      db.exec("COMMIT");
      return result;
    } catch (e) {
      db.exec("ROLLBACK");
      throw e;
    }
  }
  function save(m, action, detail, at = Date.now()) {
    m.version++;
    m.updated = at;
    db.prepare("INSERT OR REPLACE INTO missions VALUES (?,?)").run(
      m.id,
      JSON.stringify(m),
    );
    db.prepare("INSERT INTO events VALUES (?,?,?)").run(
      m.id,
      m.version,
      JSON.stringify({
        at,
        action,
        detail,
        status: m.status,
        version: m.version,
      }),
    );
    return m;
  }
  function add(
    id,
    title,
    repo,
    env,
    status,
    at,
    agent = "Nexus",
    sample = false,
  ) {
    db.prepare("INSERT INTO fixture VALUES (?,?)").run(id, "Free");
    return save(
      { id, title, repo, env, status, created: at, version: 0, agent, sample },
      sample ? "Demo snapshot" : "Mission created",
      sample
        ? "Illustrative history only. No external operations."
        : "Local tier correction scenario selected.",
      at,
    );
  }
  if (seed && !db.prepare("SELECT id FROM missions LIMIT 1").get())
    transaction(() => {
      const now = Date.now();
      for (let i = 0; i < 1250; i++) {
        const k = i % 8;
        const status =
          states[i] ??
          (i < 29 ? "In progress" : i % 9 === 0 ? "Reconciled" : "Verified");
        add(
          1847 - i,
          titles[k],
          repos[k],
          i % 4 === 1 ? "Staging" : i % 7 === 6 ? "Development" : "Production",
          status,
          now -
            (i < 29
              ? (i + 1) * 180000
              : day *
                (1 +
                  ((Math.imul(i * i + 37 * i, 2654435761) >>> 0) / 4294967296) *
                    82)),
          k % 3 ? "Nexus" : "Vanessa",
          true,
        );
      }
    });
  function list() {
    return db
      .prepare("SELECT body FROM missions ORDER BY id DESC")
      .all()
      .map(unpack);
  }
  function events(id) {
    return db
      .prepare("SELECT body FROM events WHERE mid=? ORDER BY version")
      .all(id)
      .map(unpack);
  }
  function create({ title, repo, env }) {
    if (
      typeof title !== "string" ||
      !title.trim() ||
      title.length > 100 ||
      !repos.includes(repo) ||
      !envs.includes(env)
    )
      fail("Invalid mission");
    return transaction(() =>
      add(
        db.prepare("SELECT coalesce(max(id),0)+1 id FROM missions").get().id,
        title.trim(),
        repo,
        env,
        "Plan review",
        Date.now(),
      ),
    );
  }
  function change({ id, version, action }) {
    return transaction(() => {
      if (!Number.isSafeInteger(id)) fail("Invalid ID");
      const row = db.prepare("SELECT body FROM missions WHERE id=?").get(id);
      if (!row) fail("Unknown mission");
      const m = unpack(row);
      if (version !== m.version)
        fail("Mission changed. Review the latest version.");
      const read = () =>
        db.prepare("SELECT tier FROM fixture WHERE mid=?").get(id).tier;
      const step = (status, detail) => {
        m.status = status;
        return save(m, action, detail);
      };
      if (["Verified", "Cancelled", "Reconciled"].includes(m.status))
        fail("Closed mission");
      if (action === "Cancel") return step("Cancelled", "Local run stopped.");
      if (action === "Accept plan" && m.status === "Plan review")
        return step(
          "In progress",
          "Inspect the isolated customer record and propose a tier correction.",
        );
      if (
        m.status === "Pending approval" &&
        (m.expires ?? m.created + 900000) <= Date.now() &&
        action === "Run checks"
      )
        m.status = "Stale preview";
      if (
        action === "Run checks" &&
        ["In progress", "Failed", "Needs review", "Stale preview"].includes(
          m.status,
        )
      ) {
        if (read() !== "Free")
          return step("Needs review", "Unexpected initial tier.");
        m.expires = Date.now() + 900000;
        return step(
          "Pending approval",
          "Read fixture tier Free. Expected Pro. Preview valid for 15 minutes.",
        );
      }
      if (action === "Approve repair" && m.status === "Pending approval") {
        if (
          (m.expires ?? m.created + 900000) <= Date.now() ||
          read() !== "Free"
        )
          return step("Stale preview", "Refresh the preview before approving.");
        step(
          "Approved",
          "Local operator approved Free → Pro for fixture " + id,
        );
        db.prepare(
          "UPDATE fixture SET tier='Pro' WHERE mid=? AND tier='Free'",
        ).run(id);
        action = "Repair executed";
        step("Checking", "Updated one local record.");
        action = "Read-back";
        return read() === "Pro"
          ? step("Verified", "Stored tier matches Pro.")
          : step("Needs review", "Tier mismatch.");
      }
      fail("Action unavailable");
    });
  }
  return { list, events, create, change, close: () => db.close() };
}
