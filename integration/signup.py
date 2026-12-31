"""Nexus integration fixture. Owns only temporary workers and private pipes."""

import asyncio
import json
import os
import sys
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

from integration.workflo_signup import plan_inputs
from nexus.canonical import sign
from nexus.control import Conflict

ROOT = Path(__file__).resolve().parents[1]


def environment():
    return {
        k: v
        for k, v in os.environ.items()
        if k.upper()
        in {
            "PATH",
            "PATHEXT",
            "SYSTEMROOT",
            "WINDIR",
            "COMSPEC",
            "TEMP",
            "TMP",
            "LANG",
            "SYSTEMDRIVE",
        }
    }


def require(ok):
    if not ok:
        raise Conflict("Disposable execution failed")


async def regression(m, signer):
    with tempfile.TemporaryDirectory() as home:
        return await run_worker(m, signer, home)


async def run_worker(m, signer, home):
    proc = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "integration.workflo_signup",
        cwd=ROOT,
        env={
            **environment(),
            "USERPROFILE": home,
            "HOME": home,
            "APPDATA": home,
            "LOCALAPPDATA": home,
        },
        stdout=asyncio.subprocess.PIPE,
    )
    try:
        raw, _ = await asyncio.wait_for(proc.communicate(), 40)
        require(proc.returncode == 0)
        before, after = json.loads(raw)
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
    plan = m["plan"]["fixture"]
    for name, result in (("baseline", before), ("candidate", after)):
        require(result["source"] == plan[name] and result["tests"] == plan["tests"])
    passed = all(
        [
            before["exit"] == 1,
            before["passed"] == before["failed"] == 1,
            after["exit"] == after["failed"] == 0,
            after["passed"] == 2,
            [x["actual"] for x in before["cases"]] == ["standard", "standard"],
            [x["actual"] for x in after["cases"]] == ["priority", "standard"],
        ]
    )
    return sign(
        {
            "mission": str(m["id"]),
            "plan": m["digest"],
            "baseline": before["cases"],
            "candidate": after["cases"],
            "workflo": [before, after],
            "assurance": "development_worker",
            "qa": "pass" if passed else "fail",
            "isolation": "unqualified",
        },
        signer,
    )


class Disposable:
    inputs = staticmethod(plan_inputs)
    regression = staticmethod(regression)

    def __init__(self, proc):
        self.proc = proc
        self.lock = asyncio.Lock()
        self.broken = False

    async def call(self, m, reviewer, op, p=None):
        msg = {
            "mission": str(m["id"]),
            "plan": m["digest"],
            "reviewer": str(reviewer.actor),
            "scenario": m["plan"]["fixture"]["scenario"],
            "op": op,
        }
        if p:
            msg.update(
                customer=p["customer"],
                proposal=p["native"]["proposal"],
                preview_digest=p["native"]["preview_digest"],
            )
        async with self.lock:
            require(not self.broken)
            self.broken = True
            self.proc.stdin.write(json.dumps(msg).encode() + b"\n")
            await self.proc.stdin.drain()
            raw = await asyncio.wait_for(self.proc.stdout.readline(), 10)
            require(raw)
            result = json.loads(raw)
            self.broken = False
        require(result["ok"])
        value = result["value"]
        if op == "prepare":
            require([r["customer"] for r in value] == list("ABCDE"))
            require(len({UUID(r["proposal"]) for r in value}) == 5)
            require(
                len({(UUID(r["tenant"]), UUID(r["environment"])) for r in value}) == 1
            )
            for r in value:
                require(
                    r["id"] == "cus_demo_" + r["customer"]
                    and r["tier"] == "standard"
                    and r["revision"] == 1
                    and len(r["preview_digest"]) == 64
                )
        elif op in ("approve", "reject"):
            require(
                value["proposal"] == msg["proposal"]
                and value["status"] == ("APPROVED" if op == "approve" else "REJECTED")
            )
        elif value["status"] == "APPLIED":
            require(
                value["proposal"] == msg["proposal"]
                and value["tier"] == "priority"
                and value["revision"] == p["revision"] + 1
                and value["receipt"]
                and value["effect_digest"]
            )
        else:
            require(value["status"] in ("STALE", "UNKNOWN_EFFECT"))
        return value


@asynccontextmanager
async def disposable():
    proc = await asyncio.create_subprocess_exec(
        "node",
        "--import",
        "./.engines/handrail/tests/node_modules/tsx/dist/loader.mjs",
        "integration/handrail_signup.mts",
        cwd=ROOT,
        env=environment(),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
    )
    try:
        yield Disposable(proc)
    finally:
        proc.stdin.close()
        try:
            require(await asyncio.wait_for(proc.wait(), 20) == 0)
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
