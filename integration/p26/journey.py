"""Exercise local development using real scoped PostgreSQL, worker, QA and browser."""

import asyncio
import os
import secrets
import socket
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import httpx
import uvicorn
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.staticfiles import StaticFiles

from integration.p26.lab import History
from integration.p26.source import CASES
from nexus.api import Grant, build_api
from nexus.canonical import encode


async def exercise(pool, config, c, reader):
    home = Path(os.environ["NEXUS_P26_HOME"])
    general = bool(os.getenv("P27_ROOT"))
    if general:
        from integration.p27.lab import CASES as public
        from integration.p27.lab import Workspace

        lab = Workspace(home)
        tickets = {name: case["ticket"] for name, case in public.items()}
    else:
        lab = History(home)
        tickets = {name: case[2] for name, case in CASES.items()}
    ids = {}
    for repo, ticket in tickets.items():
        mid = await c.create(config.binding_id, ticket, "p26-" + repo)
        ids[repo] = str(mid)
        mission = await c.detail(mid)
        lab.register(config, mission, repo)
    expires = datetime.now(UTC) + timedelta(minutes=10)

    def reviewer(actor, until):
        token = secrets.token_hex(32)
        config.grants[sha256(token.encode()).hexdigest()] = Grant(
            actor=actor,
            audience="nexus.v1",
            role="reviewer",
            expires=expires,
            step_up_until=until,
        )
        return token

    owner = reviewer(mission["events"][0]["actor"], expires)
    stale = reviewer(uuid4(), datetime.now(UTC) - timedelta(seconds=1))
    token = reviewer(uuid4(), expires)
    signer = Ed25519PrivateKey.generate()
    try:
        build_api(pool, config, (), signer, {}, repair_lab=lab)
    except ValueError:
        pass
    else:
        raise AssertionError("lab outside synthetic mode")
    app = build_api(pool, config, (), signer, {}, synthetic=True, repair_lab=lab)
    app.mount("/console", StaticFiles(directory="dist/console", html=True))
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = "http://127.0.0.1:" + str(sock.getsockname()[1])
    server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False))
    task = asyncio.create_task(server.serve(sockets=[sock]))
    if general:
        lab.thread.start()
    try:
        while not server.started:
            await asyncio.sleep(0.05)
        async with httpx.AsyncClient(base_url=url, trust_env=False) as client:
            path = "/nexus/v1/missions/" + str(mid) + "/historical-repair"

            def auth(t):
                return {"Authorization": "Bearer " + t}

            assert (await client.post(path, json={})).status_code == 401
            for t in (owner, reader, stale):
                assert (
                    await client.post(path, headers=auth(t), json={})
                ).status_code == 403
            assert (
                await client.post(path, headers=auth(token), json={"execute": True})
            ).status_code == 422
            if os.getenv("P26_INTERACTIVE") == "1":
                from integration.p20.run import publish

                dest = home / "reviewer.token"
                publish(dest, token.encode())
                print("Local review", url + "/console/", dest, flush=True)
                try:
                    await asyncio.sleep(540)
                finally:
                    dest.unlink(missing_ok=True)
                return
            if general:
                from integration.p27.browser import qualify

                await qualify(client, ids, tickets, lab, token, url, auth, reader)
                return
            proc = await asyncio.create_subprocess_exec(
                "node",
                "integration/p26/journey.mjs",
                stdin=asyncio.subprocess.PIPE,
                env={
                    k: os.environ[k]
                    for k in ("HOME", "PATH", "CHROME_PATH", "NEXUS_P26_HOME")
                },
            )
            await proc.communicate(
                encode({"token": token, "url": url, "ids": ids}).encode()
            )
            assert proc.returncode == 0
            assert (
                await client.post(path, headers=auth(token), json={})
            ).status_code == 200
            assert len(lab.threads) == 2
            for repo, mid in ids.items():
                resp = await client.get(
                    "/nexus/v1/missions/" + mid, headers=auth(reader)
                )
                data = resp.json()["data"]
                proof = data["repair_lab"]
                assert (
                    proof["state"] == "matched" and proof["execution_allowed"] is False
                )
                assert data["assessment"]["qa"] == "unproven"
                print(
                    repo,
                    proof["modules"],
                    "modules",
                    len(proof["sites"]),
                    "sites",
                    [(a["fragment"], a["outcome"]) for a in proof["attempts"]],
                )
            print(
                "Rejected anonymous, owner, reader, expired step-up and execute override. Duplicate dispatch reused."
            )
    finally:
        if general:
            lab.stop.set()
        server.should_exit = True
        await task
