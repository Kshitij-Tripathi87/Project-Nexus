"""QA subprocess. Accept only the independently pinned synthetic workload."""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from integration.lambda_package import package_candidate
from integration.p19.qa_rehearsal import run_case
from integration.tier_stage import RED, SUITE, pinned, serve, sha
from nexus.canonical import digest, encode
from nexus.engineering import inspect_change, read


def review(directory, scope, worker, secret):
    doc = read(directory / "proposal.json")
    body = inspect_change(doc, worker, scope)
    if body["expires"] <= time.time_ns() // 1000000:
        raise ValueError("expired proposal")
    suite = pinned(RED, "tests/test_tier.py", SUITE)
    before = package_candidate(body["original"].encode())
    after = package_candidate(body["source"].encode())
    if sha(after) != body["artifact"]:
        raise ValueError("package mismatch")
    events = []

    def event(tool, detail):
        events.append({"at": time.time_ns() // 1000000, "tool": tool, "detail": detail})

    red = run_case(before, suite, True).decode()
    event("baseline", "Active Pro failed as expected · 7 of 8 passed")
    green = run_case(after, suite, False).decode()
    event("regression", "8 of 8 regression checks passed")
    if "investigation" in body:
        from integration.p21.differential import compare

        paired = compare(before, after)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # tier.py uses Path(__file__) to hash itself, so unpack only the two pinned members.
        import io
        import zipfile

        with zipfile.ZipFile(io.BytesIO(after)) as archive:
            for name in ("tier.py", "lambda_entry.py"):
                (root / name).write_bytes(archive.read(name))
        with serve(root / "tier.py", sha(body["source"].encode())) as api:
            for plan in ("free", "pro", "enterprise"):
                for state in ("active", "trial", "cancelled"):
                    result = api.get(f"/route/{plan}/{state}").raise_for_status().json()
                    expected = (
                        "priority"
                        if (plan, state)
                        in {("pro", "active"), ("enterprise", "active")}
                        else "standard"
                    )
                    if result != {"support_tier": expected}:
                        raise ValueError("incorrect routing")
            if (
                api.get("/route/unknown/active").status_code != 400
                or api.get("/route/free/unknown").status_code != 400
            ):
                raise ValueError("incorrect rejection")
    event("matrix", "9 subscription combinations and 2 invalid requests passed")
    key = Ed25519PrivateKey.from_private_bytes(secret.read_bytes())
    if key.public_key().public_bytes_raw() == worker:
        raise ValueError("shared authority")
    event("attest", "QA evidence bound to the package and proposal")
    outcome = {
        **({"paired": paired} if "investigation" in body else {}),
        "purpose": "nexus.qa.p21" if "investigation" in body else "nexus.qa.p20",
        "proposal": digest(doc),
        "suite": SUITE,
        "before": red,
        "after": green,
        "matrix": 11,
        "artifact": sha(after),
        "trace": events,
    }
    return {"body": outcome, "signature": key.sign(encode(outcome).encode()).hex()}


if __name__ == "__main__":
    if os.geteuid() == 0:
        raise SystemExit("non-root only")
    print(
        encode(
            review(
                Path(sys.argv[1]),
                json.load(sys.stdin),
                bytes.fromhex(sys.argv[2]),
                Path(sys.argv[3]),
            )
        )
    )
