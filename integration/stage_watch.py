"""Run under a separate observer identity. Publish signed status by atomic rename."""

import argparse
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from integration.external_staging import verify
from integration.tier_stage import FIX, GREEN, SUITE
from nexus.canonical import encode, sign
from nexus.stage_guard import TTL, subject


def compare(folder, facts, arn, now):
    route = facts["regression"]["routing"]
    result = verify(folder, now=now)
    c = json.loads((folder / "p14-external.json").read_text())["config"]
    if (
        c["FunctionArn"] != arn
        or c["Role"] != f"arn:aws:iam::{arn.split(':')[4]}:role/{result['function']}"
        or (route["fixed_commit"], route["staged_digest"], route["test_digest"])
        != (GREEN, FIX, SUITE)
        or any(
            result[k] != route["external"][k]
            for k in ("region", "function", "package_digest", "version", "checks")
        )
    ):
        raise ValueError("Staging drift")
    return result


def publish(folder, key, facts, result, stamp, generation, report=None):
    scope = subject(facts)
    body = {
        "subject": scope,
        "purpose": "nexus.stage.v1",
        "result": result,
        "observed": stamp,
        "generation": generation,
        "report": report,
    }
    path = folder / (scope.split(":")[1] + ".json")
    with tempfile.NamedTemporaryFile(dir=folder, mode="w", delete=False) as f:
        f.write(encode(sign(body, key)))
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("assessment", type=Path)
    p.add_argument("arn")
    p.add_argument("key", type=Path)
    p.add_argument("feed", type=Path)
    p.add_argument("--once", action="store_true")
    args = p.parse_args()
    if args.key.stat().st_mode & 0o077:
        p.error("Use a private key file with mode 0600")
    key = Ed25519PrivateKey.from_private_bytes(args.key.read_bytes())
    facts = json.loads(args.assessment.read_text())
    name, version = args.arn.split(":")[-2:]
    until = 0
    while True:
        stamp = int(time.time())
        if stamp >= until:
            generation = secrets.token_hex(16)
        report = None
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "capture"
            try:
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "integration.observe_lambda",
                        name,
                        version,
                        str(folder),
                    ],
                    check=True,
                    timeout=60,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                evidence = compare(folder, facts, args.arn, int(time.time()))
                stamp = evidence["observed_at"]
                report = evidence["report_digest"]
                result = "matched"
            except (
                OSError,
                subprocess.SubprocessError,
                ValueError,
                KeyError,
                TypeError,
            ):
                result = (
                    "drift"
                    if (folder / "p14-external.json").exists()
                    else "unavailable"
                )
        if result != "matched" or int(time.time()) >= until:
            generation = secrets.token_hex(16)
        until = stamp + TTL if result == "matched" else 0
        publish(args.feed, key, facts, result, stamp, generation, report)
        print(result, stamp, flush=True)
        if args.once:
            return int(result != "matched")
        time.sleep(45)


if __name__ == "__main__":
    sys.exit(main())
