"""Synthetic, non-deploying workflow. Publish two durable, write-once checkpoints."""

import asyncio
import fcntl
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from integration.lambda_package import package_candidate
from integration.tier_stage import BASE, RED, pinned, sha
from nexus.audit import parse
from nexus.canonical import encode
from nexus.engineering import (
    ADAPTER,
    ENGINE,
    PLANNER,
    Evidence,
    inspect_change,
    read,
    scope_of,
    verify,
)

# Behavioral examples only. Independent QA has a separate test suite and input matrix.
CASES = [
    ["pro", "active", "priority"],
    ["enterprise", "active", "priority"],
    ["free", "active", "standard"],
    ["pro", "trial", "standard"],
    ["enterprise", "cancelled", "standard"],
]


def publish(path, data):
    folder = path.parent
    with tempfile.NamedTemporaryFile(dir=folder) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
        os.link(tmp.name, path)
    fd = os.open(folder, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def provision(home):
    """Disposable development keys for the local test only."""
    for role in ("proposer", "reviewer"):
        directory = home / role
        directory.mkdir(mode=0o700)
        key = Ed25519PrivateKey.generate()
        publish(directory / "key", key.private_bytes_raw())
        publish(home / (role + ".pub"), key.public_key().public_bytes_raw())


def open_store(home):
    return Evidence(
        home / "proofs",
        (home / "proposer.pub").read_bytes(),
        (home / "reviewer.pub").read_bytes(),
    )


def propose(worker, scope, deadline, key_path, multi=False):
    code = (worker / "worker/src/workflo_worker_host/engineering.py").read_bytes()
    if sha(code) != ENGINE:
        raise ValueError("unapproved engineering harness")
    original = pinned(RED, "tier.py", BASE).decode()
    request = {"files": {"tier.py": original}, "symbol": "route", "cases": CASES}
    started = time.time_ns() // 1000000
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "planner.py"
        if multi:
            launcher = (
                worker / "worker/src/workflo_worker_host/investigate.py"
            ).read_bytes()
            if sha(launcher) != PLANNER:
                raise ValueError("planner pin")
            adapter = (
                Path(__file__).resolve().parents[2]
                / "synthetic/support_tier/lambda_entry.py"
            ).read_bytes()
            if sha(adapter) != ADAPTER:
                raise ValueError("adapter pin")
            request = {
                "files": {"tier.py": original, "lambda_entry.py": adapter.decode()},
                "targets": {"route": CASES},
                "permissions": ["inspect", "plan"],
            }
            (path.parent / "engineering.py").write_bytes(code)
            path.write_bytes(launcher)
        else:
            path.write_bytes(code)
        result = subprocess.run(
            [sys.executable, "-ISB", str(path)],
            input=encode(request).encode(),
            env={},
            cwd=tmp,
            capture_output=True,
            timeout=5,
            check=True,
        )
    candidate = parse(result.stdout.decode())
    if multi:
        changes = candidate.pop("changes")
        if len(changes) != 1:
            raise ValueError("unexpected change set")
        investigation = {
            **candidate,
            "permissions": request["permissions"],
            "planner": PLANNER,
        }
        candidate = changes[0]
    artifact = sha(package_candidate(candidate["source"].encode()))
    body = {
        **({"investigation": investigation} if multi else {}),
        "purpose": "workflo.proposal.p21" if multi else "workflo.proposal.p20",
        "scope": scope,
        "engine": ENGINE,
        "file": candidate["file"],
        "original": original,
        "source": candidate["source"],
        "artifact": artifact,
        "trace": candidate["trace"],
        "issued": started,
        "expires": min(deadline, started + 900000),
    }
    key = Ed25519PrivateKey.from_private_bytes(key_path.read_bytes())
    return {"body": body, "signature": key.sign(encode(body).encode()).hex()}


def run(home, worker, config, mission, *, checkpoint_only=False, multi=False):
    if (
        os.geteuid() == 0
        or not config.enabled
        or mission["revoked"]
        or mission["state"] == "cancelled"
    ):
        raise PermissionError("ineligible for local rehearsal")
    store = open_store(home)
    if store.worker == store.qa:
        raise ValueError("shared QA key")
    scope = scope_of(config, mission)
    folder = store.path(scope)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (folder / "pending.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        first, final = folder / "proposal.json", folder / "bundle.json"
        deadline = int(mission["expires"].timestamp() * 1000)
        if deadline <= time.time_ns() // 1000000:
            raise ValueError("plan expired")
        if final.exists():
            verify(read(final), scope, store.worker, store.qa)
            return store
        if not first.exists():
            doc = propose(worker, scope, deadline, home / "proposer/key", multi)
            inspect_change(doc, store.worker, scope)
            publish(first, encode(doc).encode())
        change = read(first)
        inspect_change(change, store.worker, scope)
        if checkpoint_only:
            return store
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "integration.p20.qa",
                str(folder),
                store.worker.hex(),
                str(home / "reviewer/key"),
            ],
            input=encode(scope).encode(),
            env={"PATH": os.defpath},
            timeout=75,
            capture_output=True,
            check=True,
        )
        bundle = {"change": change, "qa": parse(proc.stdout.decode())}
        verify(bundle, scope, store.worker, store.qa)
        publish(final, encode(bundle).encode())
    return store


class Session:
    def __init__(self, home, worker):
        self.home, self.worker = home, worker

    async def attach(self, config, mission):
        return await asyncio.to_thread(run, self.home, self.worker, config, mission)

    def project(self, config, mission):
        return open_store(self.home).project(config, mission)
