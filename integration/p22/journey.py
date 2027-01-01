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

from integration.p22.lab import INTENT, Lab
from nexus.api import Grant, build_api
from nexus.canonical import digest, encode
from nexus.engineering import scope_of


async def exercise_lab(pool, config, c, reader):
    home = Path(os.environ["NEXUS_P22_HOME"]).resolve()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    neural = os.getenv("NEXUS_P24") == "1"
    if neural:
        from integration.p24.benefits import Benefits
    mid = await c.create(
        config.binding_id,
        Benefits.intent if neural else INTENT,
        "dispatch-p24" if neural else "dispatch-p22",
    )
    mission = await c.detail(mid)
    scope = digest(scope_of(config, mission))
    repo = Path.cwd()
    if neural:
        profile = Benefits
    elif os.getenv("NEXUS_P23") == "1":
        from integration.p23.workspace import Workspace

        profile = Workspace
    else:
        profile = Lab
    profile(home, repo).submit(config, mission)
    lab = profile(home, repo, local_scope=scope)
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
    lab.thread.start()
    try:
        for _ in range(200):
            if server.started and lab.q.status(scope)["state"] in (
                "complete",
                "failed",
            ):
                break
            await asyncio.sleep(0.05)
        state = lab.q.status(scope)
        assert state["state"] == "complete", state
        async with httpx.AsyncClient(base_url=url, trust_env=False) as client:
            path = "/nexus/v1/missions/" + str(mid)

            def auth(t):
                return {"Authorization": "Bearer " + t}

            assert (await client.get(path)).status_code == 401
            response = await client.get(path, headers=auth(reader))
            response.raise_for_status()
            data = response.json()["data"]
            proof = data["repair_lab"]
            assert proof["state"] == "ready" and proof["execution_allowed"] is False
            if neural:
                assert (
                    sorted(proof["report"]["ranking"]) == ["credits.py", "fees.py"]
                    and len(proof["rows"]) == 40
                )
            else:
                assert (
                    proof["report"]["ranking"][0] == "fees.py"
                    and len(proof["rows"]) == 12
                )
            assert data["assessment"]["qa"] == "unproven"
            print(
                f"Background worker resumed persisted job. Three files indexed, {len(proof['rows'])} static QA cases, release QA still unproven."
            )
            feedback = path + "/repair-feedback"
            body = {
                "receipt": proof["receipt"],
                "action": "revise",
                "note": "Document how trial accounts are handled.",
            }
            for t in [reader, owner, stale]:
                assert (
                    await client.post(feedback, headers=auth(t), json=body)
                ).status_code == 403
            for fields, code in [
                ({"receipt": "0" * 64}, 409),
                ({"action": "execute"}, 422),
            ]:
                assert (
                    await client.post(
                        feedback, headers=auth(token), json={**body, **fields}
                    )
                ).status_code == code
            print(
                "Rejected reader, author, expired step-up, stale receipt and execution request."
            )
            if profile != Lab:
                if neural:
                    from integration.p24.check import qualify
                else:
                    from integration.p23.check import qualify

                if not os.getenv("P22_INTERACTIVE"):
                    await qualify(
                        client,
                        path,
                        auth(token),
                        url,
                        token,
                        body,
                        lab,
                        config,
                        mission,
                    )
                    return
            if os.getenv("P22_INTERACTIVE") == "1":
                from integration.p20.run import publish

                path_token = home / "reviewer.token"
                publish(path_token, token.encode())
                try:
                    print(
                        f"Local console {url}/console/ · temporary reviewer token file {path_token}",
                        flush=True,
                    )
                    for _ in range(540):
                        if lab.inspect(config, mission).get("decision"):
                            print(
                                "Feedback recorded. Console will close in 30 seconds.",
                                flush=True,
                            )
                            await asyncio.sleep(30)
                            break
                        await asyncio.sleep(1)
                finally:
                    path_token.unlink(missing_ok=True)
                return
            if os.getenv("P19_SCREEN_DIR"):
                child = await asyncio.create_subprocess_exec(
                    "node",
                    "integration/p22/journey.mjs",
                    stdin=asyncio.subprocess.PIPE,
                    env={
                        k: os.environ[k]
                        for k in ("PATH", "HOME", "P19_SCREEN_DIR", "CHROME_PATH")
                        if k in os.environ
                    },
                )
                await child.communicate(
                    encode({"url": url, "token": token, "note": body["note"]}).encode()
                )
                assert child.returncode == 0
                assert (
                    Lab(home, repo).inspect(config, mission)["decision"]["action"]
                    == "revise"
                )
            for action, code in [("revise", 200), ("revise", 200), ("endorse", 409)]:
                resp = await client.post(
                    feedback, headers=auth(token), json={**body, "action": action}
                )
                assert resp.status_code == code, resp.text
            assert (
                Lab(home, repo).inspect(config, mission)["decision"]["action"]
                == "revise"
            )
            assert (await c.detail(mid))["version"] == mission["version"]
            print(
                "Feedback persisted. Idempotent replay passed, conflicting feedback denied, mission version unchanged."
            )
    finally:
        lab.stop.set()
        await asyncio.to_thread(lab.thread.join, 12)
        server.should_exit = True
        await task
