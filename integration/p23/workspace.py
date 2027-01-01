"""One automatic revision per plan, signed separately and never self-approved."""

import time

from workflo_worker_host.advisory import Advisory, search
from workflo_worker_host.repair_lab import prepare, snapshot

from integration.p22.lab import CASES, INTENT, Lab
from nexus.canonical import digest, encode
from nexus.engineering import scope_of

TEMPLATES = {
    "Document how trial accounts are handled.": "document-trial",
    "Check the destination before the plan.": "destination-first",
}


class Workspace(Lab):
    def __init__(self, home, repo, local_scope=None, policy=None):
        super().__init__(home, repo, local_scope)
        self.llm = Advisory(policy)
        with self.q.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS activity(
                seq INTEGER PRIMARY KEY, root TEXT, job TEXT, role TEXT, message TEXT, stamp INTEGER)""")

    def record(self, root, key, role, message):
        with self.q.transaction() as db:
            db.execute(
                "INSERT INTO activity(root,job,role,message,stamp) VALUES(?,?,?,?,?)",
                (root, key, role, message, time.time_ns() // 1000000),
            )

    def events(self, config, m, after):
        if (
            m["revoked"]
            or m["state"] == "cancelled"
            or not config.enabled
            or m["expires"].timestamp() <= time.time()
        ):
            return []
        root = digest(scope_of(config, m))
        with self.q.transaction() as db:
            if not db.execute(
                "SELECT 1 FROM plans WHERE scope=? AND state!='cancelled' AND deadline>?",
                (root, int(time.time() * 1000)),
            ).fetchone():
                return []
            rows = db.execute(
                """SELECT seq,job,role,message,stamp FROM activity WHERE root=? AND seq>? ORDER BY seq LIMIT 64""",
                (root, after),
            ).fetchall()
        return [
            {
                "id": seq,
                "revision": 1 if job == root else 2,
                "role": role,
                "message": msg,
                "at": stamp,
            }
            for seq, job, role, msg, stamp in rows
        ]

    def examine(self, key, job):
        scope = job["scope"]
        root = scope.get("root", key)
        revision = scope.get("instruction")
        self.record(
            root,
            key,
            "Planner",
            "Recheck reviewer instruction"
            if revision
            else "Trace domestic shipping charges",
        )
        self.record(root, key, "Investigator", "Read the pinned Git tree")
        report = prepare(
            self.repo,
            self.commit,
            "synthetic/dispatch",
            {"shipping_fee": CASES},
            key,
            INTENT,
            self.gateway,
            revision=revision,
        )
        sources = snapshot(self.repo, self.commit, "synthetic/dispatch")
        (change,) = report["changes"]
        self.record(
            root,
            key,
            "Investigator",
            f"{len(sources)} files · {len(report['references'])} direct caller",
        )
        try:
            focus = self.llm.recommend(key, len(sources), len(report["references"]))
        except PermissionError:
            focus = "disabled"
        except RuntimeError:
            focus = "unavailable"
        self.record(root, key, "Model gateway", focus)
        matches = search(report["index"], report["references"], INTENT)
        if not any(x["path"] == change["file"] for x in matches):
            raise ValueError("no matching source")
        self.record(
            root,
            key,
            "Patch author",
            "Prepared " + change["file"] + " · " + change["candidate"][:10],
        )
        self.record(
            root, key, "Critic", "Only the target return changed in the syntax tree"
        )
        report.update(sources=sources, focus=focus, context=matches)
        self.record(root, key, "QA", "Submitted for independent static verification")
        return report

    def handle(self, key, data):
        from nexus.audit import parse

        scope = parse(data.decode())["scope"]
        root = scope.get("root", key)
        try:
            output = super().handle(key, data)
        except (OSError, RuntimeError, ValueError, KeyError, TypeError):
            self.record(root, key, "Worker", "Analysis stopped")
            raise
        self.record(root, key, "QA", "Returned signed comparison")
        return output

    def instruction(self, note):
        return TEMPLATES.get(note)

    def next_scope(self, scope, receipt, note, actor):
        return {
            **scope,
            "root": digest(scope),
            "parent": receipt,
            "instruction": self.instruction(note),
            "reviewer": actor,
        }

    def after_feedback(self, db, scope, review, deadline):
        child = self.next_scope(scope, review[0], review[3], review[1])
        key = digest(child)
        payload = encode(
            {"scope": child, "commit": self.commit, "expires": deadline}
        ).encode()
        db.execute(
            "INSERT OR IGNORE INTO plans(scope,deadline) VALUES(?,?)", (key, deadline)
        )
        db.execute(
            "INSERT OR IGNORE INTO tasks(scope,payload) VALUES(?,?)", (key, payload)
        )

    def _inspect(self, config, m, decision):
        if (
            decision
            and decision.action == "revise"
            and not self.instruction(decision.note)
        ):
            return None
        first = super()._inspect(config, m, None)
        if not first or not first.get("report"):
            return first
        if decision and decision.receipt == first["receipt"]:
            return super()._inspect(config, m, decision)
        prior = first.get("decision")
        first.update(revision=1, templates=list(TEMPLATES))
        if not prior or prior["action"] != "revise":
            return first
        if decision and decision.action == "revise":
            return None
        scope = self.next_scope(
            scope_of(config, m), first["receipt"], prior["note"], prior["actor"]
        )
        current = super()._inspect(config, m, decision, child=scope)
        current.update(
            revision=2, parent=first["receipt"], instruction=prior["note"], templates=[]
        )
        if current.get("report"):
            current["previous"] = first["report"]["changes"][0]["source"]
            current["previous_files"] = {
                c["file"]: c["source"] for c in first["report"]["changes"]
            }
        return current

    def find(self, config, mission, query):
        current = self.inspect(config, mission)
        report = (current or {}).get("report")
        return search(report["index"], report["references"], query) if report else []
