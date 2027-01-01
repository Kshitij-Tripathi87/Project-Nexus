"""Opt-in local lab. Never attached to production or managed sessions."""

import os
import subprocess
import sys
import threading
import time
from hashlib import sha256

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from workflo_worker_host.repair_lab import Dispatcher, Gateway, prepare

from integration.p20.run import provision
from integration.p22.judge import check
from nexus.audit import parse
from nexus.canonical import digest, encode
from nexus.engineering import scope_of, signed

INTENT = "Plus subscribers are charged for domestic shipping"
CASES = [
    ["plus", "domestic", "waived"],
    ["business", "domestic", "waived"],
    ["free", "domestic", "charged"],
    ["business", "foreign", "charged"],
]


class Lab:
    intent = INTENT
    profile = "synthetic/dispatch"

    def __init__(self, home, repo, local_scope=None):
        if os.geteuid() == 0 or home.stat().st_mode & 0o077:
            raise PermissionError("private development home required")
        self.repo = repo
        self.home = home
        if not (home / "proposer.pub").exists():
            provision(home)
        self.worker = (home / "proposer.pub").read_bytes()
        self.qa = (home / "reviewer.pub").read_bytes()
        if self.worker == self.qa:
            raise PermissionError("shared signing key")
        self.commit = (
            subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"])
            .decode()
            .strip()
        )
        self.gateway = Gateway(local_scope)
        self.q = Dispatcher(home / "shadow.db")
        with self.q.transaction() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS reviews(job TEXT PRIMARY KEY, receipt TEXT, actor TEXT, decision TEXT, note TEXT, recorded INTEGER)"
            )
        self.stop = threading.Event()
        self.thread = threading.Thread(
            target=self.q.serve, args=(self.handle, self.stop), daemon=True
        )

    def submit(self, config, m):
        if (
            not config.enabled
            or m["intent"] != self.intent
            or m["revoked"]
            or m["state"] == "cancelled"
        ):
            raise PermissionError("ineligible")
        scope = scope_of(config, m)
        deadline = min(
            int(m["expires"].timestamp() * 1000),
            int(m["events"][0]["created_at"].timestamp() * 1000) + 900000,
        )
        self.q.submit(
            digest(scope),
            encode(
                {"scope": scope, "commit": self.commit, "expires": deadline}
            ).encode(),
            deadline,
        )

    def examine(self, key, job):
        return prepare(
            self.repo,
            self.commit,
            "synthetic/dispatch",
            {"shipping_fee": CASES},
            key,
            INTENT,
            self.gateway,
        )

    def handle(self, key, data):
        job = parse(data.decode())
        if key != digest(job["scope"]) or job["commit"] != self.commit:
            raise ValueError("wrong assignment")
        report = self.examine(key, job)
        body = {"purpose": "shipping.static.v1", "job": job, "report": report}
        signer = Ed25519PrivateKey.from_private_bytes(
            (self.home / "proposer/key").read_bytes()
        )
        change = {"body": body, "signature": signer.sign(encode(body).encode()).hex()}
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "integration.p22.judge",
                self.worker.hex(),
                str(self.home / "reviewer/key"),
            ],
            input=encode(change).encode(),
            env={"PATH": os.defpath},
            cwd=self.repo,
            capture_output=True,
            check=True,
            timeout=10,
        )
        return encode({"proposal": change, "qa": parse(proc.stdout.decode())}).encode()

    def inspect(self, config, m, decision=None):
        try:
            return self._inspect(config, m, decision)
        except (
            InvalidSignature,
            KeyError,
            ValueError,
            TypeError,
            SyntaxError,
            AttributeError,
        ):
            return {"state": "unavailable", "execution_allowed": False}

    def after_feedback(self, db, scope, review, deadline):
        pass

    def _inspect(self, config, m, decision, *, child=None):
        if m["intent"] != self.intent:
            return None
        blocked = {"state": "unavailable", "execution_allowed": False}
        if m["revoked"] or m["state"] == "cancelled" or not config.enabled:
            return blocked
        scope = child or scope_of(config, m)
        key = digest(scope)
        with self.q.transaction() as db:
            row = db.execute(
                "SELECT state,deadline,receipt,result,generation FROM plans JOIN tasks USING(scope) WHERE scope=?",
                (key,),
            ).fetchone()
            if (
                not row
                or row[1] <= time.time() * 1000
                or row[1] > int(m["expires"].timestamp() * 1000)
            ):
                return blocked
            state, deadline, receipt, raw, generation = row
            if state != "complete":
                return {**blocked, "state": state}
            if sha256(raw).hexdigest() != receipt:
                return blocked
            doc = parse(raw.decode())
            proposal = signed(doc["proposal"], self.worker)
            qa = signed(doc["qa"], self.qa)
            if (
                proposal["purpose"] != "shipping.static.v1"
                or proposal["job"]
                != {"scope": scope, "expires": deadline, "commit": self.commit}
                or proposal["report"]["commit"] != self.commit
                or proposal["report"]["root"] != self.profile
                or qa
                != {
                    "purpose": "static-qa.v1",
                    "proposal": digest(doc["proposal"]),
                    "rows": check(proposal),
                }
            ):
                return blocked
            if decision:
                if decision.receipt != receipt or deadline <= time.time() * 1000:
                    return blocked
                db.execute(
                    "INSERT OR IGNORE INTO reviews VALUES(?,?,?,?,?,?)",
                    (
                        key,
                        receipt,
                        decision.actor,
                        decision.action,
                        decision.note,
                        int(time.time()),
                    ),
                )
            review = db.execute(
                "SELECT receipt,actor,decision,note,recorded FROM reviews WHERE job=?",
                (key,),
            ).fetchone()
            if decision and review and review[0] == receipt and review[2] == "revise":
                self.after_feedback(db, scope, review, deadline)
            if review and review[0] != receipt:
                return blocked
            return {
                "state": "reviewed" if review else "ready",
                "receipt": receipt,
                "expires": deadline,
                "execution_allowed": False,
                "decision": dict(
                    zip(
                        ("receipt", "actor", "action", "note", "recorded"),
                        review,
                        strict=True,
                    )
                )
                if review
                else None,
                "generation": generation,
                "report": proposal["report"],
                "rows": qa["rows"],
            }
