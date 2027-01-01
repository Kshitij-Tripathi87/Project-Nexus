"""Exercise checkpoint recovery and independent readback on the real development mission."""

import asyncio
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from integration.p20.run import Session, provision, run
from nexus.canonical import encode
from nexus.engineering import Evidence, scope_of


async def exercise(config, mission, worker):
    multi = bool(os.getenv("NEXUS_P21_HOME"))
    home = Path(os.getenv("NEXUS_P21_HOME") or os.environ["NEXUS_P20_HOME"]).resolve()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not (home / "proposer.pub").exists():
        provision(home)
    scope = scope_of(config, mission)
    session = Session
    if multi:
        from integration.p21.session import Session as Scheduled

        session = Scheduled
        queued = session(home, worker)
        key = queued.enqueue(config, mission)
        assert queued.queue.claim(key, 1) == 1
    initial = await asyncio.to_thread(
        run, home, worker, config, mission, checkpoint_only=True, multi=multi
    )
    root = initial.path(scope)
    first = (root / "proposal.json").read_bytes()
    assert not (root / "bundle.json").exists()
    if multi:
        assert queued.project(config, mission)["state"] == "unavailable"
        await asyncio.sleep(1.05)
    rehearsal = session(home, worker)
    store = await rehearsal.attach(config, mission)
    assert first == (root / "proposal.json").read_bytes()
    final = root / "bundle.json"
    original = final.read_bytes()
    await session(home, worker).attach(config, mission)
    assert original == final.read_bytes()
    if multi:
        proof = rehearsal.project(config, mission)
        assert proof["job"]["generation"] == 2 and proof["job"]["state"] == "complete"
        assert (
            not proof["execution_allowed"] and len(proof["investigation"]["files"]) == 2
        )
        print(
            "Expired lease recovered at generation 2. Verified two files and one caller. Duplicate receipt unchanged."
        )
    await asyncio.to_thread(
        subprocess.run,
        [sys.executable, "-B", "-m", "integration.p20.check", str(home)],
        env={"PATH": os.defpath},
        input=encode(scope).encode(),
        check=True,
        timeout=10,
    )
    assert store.project(config, mission)["state"] == "rehearsed"
    assert (
        store.project(
            config, {**mission, "expires": datetime.now(UTC) - timedelta(seconds=1)}
        )["state"]
        == "expired"
    )
    assert store.project(config, {**mission, "revoked": True})["state"] == "unavailable"
    assert (
        store.project(config, {**mission, "state": "cancelled"})["state"]
        == "unavailable"
    )
    assert store.project(config, {**mission, "digest": "changed"}) is None
    assert (
        Evidence(store.directory, store.worker, store.worker).project(config, mission)[
            "state"
        ]
        == "unavailable"
    )
    for old in (b"test_active_pro", b"inspect", b"enterprise"):
        damaged = original.replace(old, b"tampered", 1)
        assert damaged != original
        scratch = home / "negative"
        other = Evidence(scratch, store.worker, store.qa)
        other.path(scope).mkdir(parents=True, exist_ok=True)
        (other.path(scope) / "bundle.json").write_bytes(damaged)
        assert other.project(config, mission)["state"] == "unavailable"
    print(
        "Checkpoint resume, duplicate delivery, offline reopen, expiry, revocation, scope and three tamper checks passed"
    )
    return rehearsal
