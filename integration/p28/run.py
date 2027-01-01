"""Public-snapshot qualification. Seal all results, including errors."""

import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from workflo_worker_host.explore import MODELS, propose
from workflo_worker_host.retrieve import apply, retrieve

from integration.p27.prepare import snapshot
from nexus.canonical import digest, encode


def evaluate(root, model_root, case):
    files = snapshot(root, case)
    graph = retrieve(files, case["ticket"])
    pool = graph.pop("pool")
    body = {
        "case": case,
        "snapshot": digest(files),
        "mode": "shadow",
        "execution_allowed": False,
        "model": MODELS[case["model"]],
        "graph": graph,
        "ranked": [{k: v for k, v in d.items() if k != "text"} for d in pool],
        "selected": [],
    }
    payload = {"ticket": case["ticket"], "pool": pool}
    grant = {
        "scope": digest(case),
        "mode": "shadow",
        "model": case["model"],
        "expires": int(time.time()) + 305,
        "context": hashlib.sha256(
            json.dumps(payload, sort_keys=True).encode()
        ).hexdigest(),
    }
    try:
        result = propose(model_root, grant, payload)
    except Exception as exc:  # noqa: BLE001
        return {**body, "outcome": "BLOCKED", "reason": type(exc).__name__}
    body.update(selected=result["selected"], calls=result["records"])
    try:
        patch = apply(
            files, [d for d in pool if d["id"] in result["selected"]], result["edits"]
        )
    except (SyntaxError, ValueError, TypeError, IndexError) as exc:
        return {**body, "outcome": "REJECTED", "reason": str(exc)[:160]}
    return {**body, "outcome": "PROPOSED", "patch": patch}


def run(root, model_root, out, size):
    out.mkdir(mode=0o700, exist_ok=True)
    cases = [
        c for c in json.loads((root / "cases.json").read_text()) if c["model"] == size
    ]

    def one(case):
        dest = out / (case["id"] + ".json")
        if dest.exists():
            raise ValueError("already sealed")
        try:
            body = evaluate(root, model_root, case)
        except Exception as exc:  # noqa: BLE001
            body = {
                "case": case,
                "mode": "shadow",
                "execution_allowed": False,
                "outcome": "BLOCKED",
                "reason": type(exc).__name__,
            }
        key = Ed25519PrivateKey.generate()
        doc = {
            "body": body,
            "signature": key.sign(encode(body).encode()).hex(),
            "public": key.public_key().public_bytes_raw().hex(),
        }
        with dest.open("x") as f:
            f.write(encode(doc) + "\n")
        print(case["id"], body["outcome"], body.get("reason", ""), flush=True)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one, cases))


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
