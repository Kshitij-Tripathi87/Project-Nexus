"""Snapshot-only worker. Reference fixes are never requested here."""

import hashlib
import json
import sys
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from workflo_worker_host.diagnose import bounded, index, windows
from workflo_worker_host.durable import Jobs, now
from workflo_worker_host.patch_model import MODELS, request

from integration.p27.prepare import snapshot
from nexus.canonical import digest, encode


def investigate(root, job, scope, keep):
    case = job["case"]
    files = snapshot(root, case)
    graph = index(files, case["ticket"])
    contexts = windows(files, graph)
    result = {
        "scope": scope,
        "base": case["base"],
        "repo": case["repo"],
        "snapshot": digest(files),
        "ticket": case["ticket"],
        "graph": graph,
        "mode": "shadow",
        "execution_allowed": False,
        "model": MODELS[job["size"]],
    }
    if not contexts:
        return {**result, "outcome": "NO_MATCH"}
    keep({"phase": "inference", "graph": graph})
    context = {"ticket": case["ticket"], "windows": contexts}
    grant = {
        "scope": scope,
        "model": job["size"],
        "mode": "shadow",
        "expires": int(time.time()) + 310,
        "context": hashlib.sha256(
            json.dumps(context, sort_keys=True).encode()
        ).hexdigest(),
    }
    answer = request(root, scope, grant, context, keep)
    result.update(
        tokens=answer["tokens"],
        prompt=answer["prompt"],
        response=digest(answer["text"]),
    )
    try:
        edits = json.loads(answer["text"])
        patch = bounded(files, contexts, edits)
    except (SyntaxError, ValueError, TypeError, IndexError) as e:
        reason = "Edit outside allowed limits"
        if isinstance(e, json.JSONDecodeError):
            reason = "Incomplete model response"
        elif isinstance(e, SyntaxError):
            reason = "Invalid Python syntax"
        elif str(e) in {
            "non-statement",
            "no structural change",
            "outside context or stale",
            "overlap",
            "size or controls",
            "unchanged",
        }:
            reason = str(e)
        return {**result, "outcome": "REJECTED", "reason": reason}
    return {**result, "outcome": "PROPOSED", "patch": patch}


def work(queue, root, scope):
    generation = queue.claim(scope, seconds=60)
    job = queue.read(scope)["job"]

    def keep(progress=None):
        queue.renew(scope, generation, progress)

    keep({"phase": "indexing"})
    try:
        result = investigate(root, job, scope, keep)
    except PermissionError:
        raise
    except Exception as exc:  # noqa: BLE001 - failed inference must be recorded
        result = {
            "outcome": "BLOCKED",
            "reason": type(exc).__name__,
            "scope": scope,
            "execution_allowed": False,
        }
    key = Ed25519PrivateKey.generate()
    bundle = {
        "body": result,
        "signature": key.sign(encode(result).encode()).hex(),
        "public": key.public_key().public_bytes_raw().hex(),
    }
    queue.finish(scope, generation, encode(bundle))


def submit(queue, case, scope, size="1.5B"):
    queue.submit(scope, {"case": case, "mode": "shadow", "size": size}, now() + 1800000)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    output = Path(sys.argv[2])
    output.mkdir(mode=0o700, exist_ok=True)
    queue = Jobs(output / "jobs.sqlite")
    cases = json.loads((root / "cases.json").read_text())
    for case in cases:
        submit(queue, case, digest(case))
    for scope in queue.pending():
        work(queue, root, scope)
    for case in cases:
        row = queue.read(digest(case))
        if row["state"] != "complete":
            raise ValueError("unfinished")
        with (output / (case["repo"] + ".json")).open("x") as f:
            f.write(encode(row["receipt"]))
