"""Infrastructure-only retry of blocked cases before references open."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from integration.p28.run import evaluate
from nexus.canonical import encode


def retry(root, small, large, initial, out):
    out.mkdir(mode=0o700, exist_ok=True)
    cases = json.loads((root / "cases.json").read_text())

    def one(case):
        src = initial / (case["id"] + ".json")
        if not src.exists():
            return
        original = json.loads(src.read_text())
        if original["body"]["outcome"] != "BLOCKED" or original["body"][
            "reason"
        ] not in {"CalledProcessError", "TimeoutExpired"}:
            return
        dest = out / (case["id"] + ".json")
        if dest.exists():
            return
        try:
            body = evaluate(root, small if case["model"] == "1.5B" else large, case)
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
            "public": key.public_key().public_bytes_raw().hex(),
            "signature": key.sign(encode(body).encode()).hex(),
        }
        with dest.open("x") as f:
            f.write(encode(doc) + "\n")
        print(case["id"], body["outcome"], body.get("reason", ""), flush=True)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, cases))


if __name__ == "__main__":
    retry(*map(Path, sys.argv[1:]))
