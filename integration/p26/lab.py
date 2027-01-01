"""Explicitly enabled historical lab. Only pinned, public Git blobs."""

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from workflo_worker_host.local_coder import MODEL
from workflo_worker_host.localize import generate, locate

from integration.p26.source import CASES, tree
from nexus.canonical import digest, encode
from nexus.engineering import scope_of, signed


class History:
    def __init__(self, home):
        self.home = home
        self.root = Path(os.environ["P26_ROOT"]).resolve()
        self.lock = threading.Lock()
        self.jobs = {}
        self.threads = []
        self.serial = threading.Lock()

    def register(self, config, mission, repo):
        scope = digest(scope_of(config, mission))
        self.jobs[scope] = {
            "repo": repo,
            "state": "idle",
            "attempts": [],
            "sites": [],
            "profile": "history",
            "execution_allowed": False,
            "external_inference": False,
            "model": MODEL,
            "base": CASES[repo][0],
        }

    def inspect(self, config, mission, decision=None):
        if decision is not None or mission["revoked"]:
            return None
        with self.lock:
            return self.jobs.get(digest(scope_of(config, mission)))

    def start_history(self, config, mission, actor):
        scope = digest(scope_of(config, mission))
        with self.lock:
            if scope not in self.jobs or mission["revoked"]:
                return False
            if self.jobs[scope]["state"] != "idle":
                return True
            self.jobs[scope] = {**self.jobs[scope], "state": "queued"}
            t = threading.Thread(target=self.run, args=(scope, actor), daemon=True)
            self.threads.append(t)
            t.start()
            return True

    def update(self, scope, **fields):
        with self.lock:
            self.jobs[scope] = {**self.jobs[scope], **fields}

    def run(self, scope, actor):
        try:
            with self.serial:
                self.process(scope, actor)
        except Exception as exc:  # noqa: BLE001 - terminal fail-closed worker boundary
            self.update(scope, state="blocked", error=type(exc).__name__)
            import traceback

            traceback.print_exc()

    def process(self, scope, actor):
        repo = self.jobs[scope]["repo"]
        base, prefix, ticket = CASES[repo]
        self.update(scope, state="indexing")
        files = tree(self.root, repo, base, prefix)
        hits = locate(files, ticket)
        self.update(
            scope,
            sites=[{"path": p, "line": n, "score": s} for s, p, n, *_ in hits],
            modules=len(files),
        )
        author = Ed25519PrivateKey.generate()
        pub = author.public_key().public_bytes_raw().hex()
        dest = self.home / scope.split(":")[1]
        dest.mkdir(mode=0o700)
        import tempfile

        with tempfile.TemporaryDirectory() as private:
            key = Path(private) / "key"
            cmd = [sys.executable, "-m", "integration.p26.judge", str(key)]
            subprocess.run(cmd, check=True, timeout=10)
            qa = key.with_suffix(".pub").read_bytes()
            if qa.hex() == pub:
                raise ValueError("shared keys")
            expires = int(time.time()) + 280
            feedback = "Check all related sites."
            attempts = []
            rejected = []
            parent = None
            for i in range(1, 4):
                self.update(scope, state="generating", iteration=i)
                context = hashlib.sha256(
                    json.dumps([ticket, hits, feedback]).encode()
                ).hexdigest()
                grant = {
                    "scope": scope,
                    "mode": "shadow",
                    "model": MODEL,
                    "expires": expires,
                    "context": context,
                }
                proposal = generate(
                    self.root / "runtime/bin/python",
                    self.root / "model.gguf",
                    grant,
                    scope,
                    ticket,
                    hits,
                    feedback,
                )
                self.update(scope, state="evaluating")
                body = {
                    **grant,
                    "iteration": i,
                    "actor": actor,
                    "repo": repo,
                    "base": base,
                    "snapshot": digest(files),
                    "parent": parent,
                    "proposal": proposal,
                    "execution_allowed": False,
                }
                doc = {
                    "body": body,
                    "signature": author.sign(encode(body).encode()).hex(),
                }
                response = subprocess.run(
                    [*cmd, str(self.root), repo, scope, pub],
                    input=encode(doc),
                    capture_output=True,
                    text=True,
                    timeout=20,
                    check=True,
                )
                verdict = json.loads(response.stdout)
                review = signed(verdict, qa)
                if review["proposal"] != digest(doc) or time.time() >= expires:
                    raise ValueError("stale review")
                bundle = {
                    "proposal": doc,
                    "review": verdict,
                    "author": pub,
                    "qa": qa.hex(),
                }
                parent = digest(bundle)
                with (dest / f"{i}.json").open("x") as f:
                    f.write(encode(bundle))
                attempts = [
                    *attempts,
                    dict(
                        **proposal,
                        **{k: v for k, v in review.items() if k != "proposal"},
                        receipt=parent,
                    ),
                ]
                self.update(scope, attempts=attempts)
                if review["outcome"] == "MATCH":
                    self.update(scope, state="matched")
                    return
                rejected.append(proposal["fragment"])
                if len(rejected) >= 2 and hits[0][3] == "cause":
                    break
                feedback = {"reason": review["reason"], "rejected": rejected}
            self.update(scope, state="needs_review")
