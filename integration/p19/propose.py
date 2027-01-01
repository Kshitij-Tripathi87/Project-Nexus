"""Local non-root rehearsal. Pass only original bytes to the pinned Workflo transform."""

import asyncio
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from integration.lambda_package import package_candidate
from integration.p19.qa_rehearsal import run_case
from integration.tier_stage import BASE, RED, SUITE, pinned, sha
from nexus.canonical import digest, encode
from nexus.proposal import ARTIFACT, GENERATOR, ProofStore, scope_of


def review(job):
    # This process gets the exact packages and test suite, never the proposer key.
    if os.geteuid() == 0:
        raise PermissionError("run as non-root")
    package = bytes.fromhex(job["package"])
    change = job["change"]
    if sha(package) != ARTIFACT or change["body"]["artifact"] != sha(package):
        raise ValueError("unexpected candidate")
    with zipfile.ZipFile(io.BytesIO(package)) as z:
        if sha(z.read("tier.py")) != change["body"]["candidate"]:
            raise ValueError("source mismatch")
    suite = bytes.fromhex(job["suite"])
    reports = {
        "before": run_case(bytes.fromhex(job["base"]), suite, True).decode(),
        "after": run_case(package, suite, False).decode(),
    }
    key = Ed25519PrivateKey.generate()
    body = {
        "purpose": "shadow.replay.v1",
        "change": digest(change),
        "artifact": sha(package),
        "suite": sha(suite),
        "failed": "test_active_pro",
        "passed": 8,
        "issued": int(time.time()),
        "reports": digest(reports),
    }
    return {
        "reports": reports,
        "qa": {"body": body, "signature": key.sign(encode(body).encode()).hex()},
        "public": key.public_key().public_bytes_raw().hex(),
    }


def produce(worker, config, mission, folder):
    if os.geteuid() == 0:
        raise PermissionError("run as non-root")
    original = pinned(RED, "tier.py", BASE)
    script = (
        worker / "worker/src/workflo_worker_host/routing_proposal.py"
    ).read_bytes()
    if sha(script) != GENERATOR:
        raise ValueError("unexpected generator")
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "proposal.py"
        target.write_bytes(script)
        started = int(time.time())
        source = subprocess.run(
            [sys.executable, "-IS", str(target), "pro", "enterprise"],
            input=original,
            cwd=tmp,
            env={},
            timeout=5,
            check=True,
            capture_output=True,
        ).stdout
    package = package_candidate(source)
    key = Ed25519PrivateKey.generate()
    body = {
        "purpose": "shadow.proposal.v1",
        "scope": scope_of(config, mission),
        "original": sha(original),
        "generator": sha(script),
        "candidate": sha(source),
        "artifact": sha(package),
        "issued": started,
        "expires": min(started + 900, int(mission["expires"].timestamp())),
    }
    change = {"body": body, "signature": key.sign(encode(body).encode()).hex()}
    job = {
        "change": change,
        "package": package.hex(),
        "suite": pinned(RED, "tests/test_tier.py", SUITE).hex(),
        "base": package_candidate(original).hex(),
    }
    child = subprocess.run(
        [sys.executable, "-B", "-m", "integration.p19.propose"],
        env={"PATH": os.defpath},
        input=encode(job).encode(),
        capture_output=True,
        check=True,
        timeout=70,
    )
    result = json.loads(child.stdout)
    trust = (key.public_key().public_bytes_raw(), bytes.fromhex(result.pop("public")))
    with (folder / (str(mission["id"]) + ".json")).open("x") as out:
        out.write(encode({"change": change, **result}))
    return trust


class Rehearsal:
    """One local synthetic mission. Ephemeral keys are outside the sidecar."""

    def __init__(self, worker):
        self.worker = worker
        self.temp = tempfile.TemporaryDirectory()
        self.store = None

    async def attach(self, config, mission):
        folder = Path(self.temp.name)
        keys = await asyncio.to_thread(produce, self.worker, config, mission, folder)
        self.store = ProofStore(folder, *keys)
        return self.store

    def project(self, config, mission):
        return self.store.project(config, mission) if self.store else None


if __name__ == "__main__":
    print(encode(review(json.load(sys.stdin))))
