"""Unscored protocol follow-up, using the real pinned model on prior blocked cases."""

import hashlib
import json
import sys
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from workflo_worker_host.explore import MODELS, propose
from workflo_worker_host.retrieve import apply, retrieve

from integration.p27.prepare import snapshot
from nexus.canonical import digest, encode


def run(root, out):
    out.mkdir(mode=0o700, exist_ok=True)
    cases = json.loads((root / "cases.json").read_text())
    # Chosen in cohort order from the first two blocked larger-model attempts,
    # before any reference was opened. No change to primary benchmark grades.
    for case in [c for c in cases if c["id"] in {"requests-2", "flask-1"}]:
        files = snapshot(root, case)
        graph = retrieve(files, case["ticket"])
        pool = graph.pop("pool")
        payload = {"ticket": case["ticket"], "pool": pool, "protocol": "indexed-v1"}
        grant = {
            "scope": digest(case),
            "mode": "shadow",
            "model": case["model"],
            "expires": int(time.time()) + 305,
            "context": hashlib.sha256(
                json.dumps(payload, sort_keys=True).encode()
            ).hexdigest(),
        }
        body = {
            "case": case,
            "snapshot": digest(files),
            "mode": "shadow",
            "execution_allowed": False,
            "protocol": "indexed-v1",
            "model": MODELS[case["model"]],
            "graph": graph,
            "ranked": [{k: v for k, v in d.items() if k != "text"} for d in pool],
        }
        try:
            result = propose(root, grant, payload)
        except Exception as exc:  # noqa: BLE001
            body.update(outcome="BLOCKED", reason=type(exc).__name__)
        else:
            body.update(selected=result["selected"], calls=result["records"])
            try:
                body.update(
                    outcome="PROPOSED",
                    patch=apply(
                        files,
                        [d for d in pool if d["id"] in result["selected"]],
                        result["edits"],
                    ),
                )
            except (ValueError, TypeError, SyntaxError, IndexError) as exc:
                body.update(outcome="REJECTED", reason=str(exc)[:160])
        key = Ed25519PrivateKey.generate()
        doc = {
            "body": body,
            "public": key.public_key().public_bytes_raw().hex(),
            "signature": key.sign(encode(body).encode()).hex(),
        }
        with (out / (case["id"] + ".json")).open("x") as f:
            f.write(encode(doc) + "\n")
        print(case["id"], body["outcome"], body.get("reason", ""), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
