"""Non-root rehearsal on a fresh local PostgreSQL cluster only. No engine simulation."""

import asyncio
import os
import secrets
import socket
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import asyncpg
import httpx
import uvicorn
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.staticfiles import StaticFiles

from integration.p19.propose import Rehearsal
from integration.recovery import migrate
from nexus.api import Config, Grant, build_api
from nexus.canonical import encode
from nexus.control import Coordinator, Scope
from nexus.proposal import ProofStore


async def run():
    dsn = os.environ["P19_DSN"]
    from urllib.parse import urlsplit

    if urlsplit(dsn).hostname != "127.0.0.1" or os.environ.get("P19_DISPOSABLE") != "1":
        raise ValueError("Use a dedicated disposable loopback cluster")
    admin = await asyncpg.connect(dsn)
    password = secrets.token_hex(20)
    if await admin.fetchval("SELECT to_regrole('nexus_runtime') IS NOT NULL"):
        raise ValueError("Use a fresh cluster")
    await admin.execute(
        f"CREATE ROLE nexus_runtime LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD '{password}'"
    )
    await migrate(admin)
    await admin.close()
    pool = await asyncpg.create_pool(
        dsn, user="nexus_runtime", password=password, min_size=1, max_size=4
    )
    scope = Scope(*[uuid4() for _ in range(4)])
    mid_binding = uuid4()
    token = secrets.token_hex(32)
    actor = uuid4()
    grants = {
        sha256(token.encode()).hexdigest(): Grant(
            actor=actor,
            audience="nexus.v1",
            role="reader",
            expires=datetime.now(UTC) + timedelta(minutes=15),
        )
    }
    config = Config(
        scope=scope,
        binding_id=mid_binding,
        worker_id=uuid4(),
        signing_id="lab",
        grants=grants,
    )
    c = Coordinator(pool, scope, actor, (), bound=mid_binding)
    async with c.transaction() as db:
        assert not await db.fetchval(
            "select rolbypassrls or rolsuper from pg_roles where rolname=current_user"
        )
        await db.execute(
            "INSERT INTO nexus.bindings VALUES($1,$2,$3,$4,$5,'{}','local-only',NULL)",
            scope.tenant,
            mid_binding,
            scope.workspace,
            scope.project,
            scope.environment,
        )
    if (os.getenv("P26_ROOT") or os.getenv("P27_ROOT")) and os.getenv("NEXUS_P26_HOME"):
        from integration.p26.journey import exercise
        try:
            await exercise(pool, config, c, token)
        finally:
            await pool.close()
        return
    if os.getenv("NEXUS_P22_HOME"):
        from integration.p22.journey import exercise_lab
        try:
            await exercise_lab(pool, config, c, token)
        finally:
            await pool.close()
        return
    mid = await c.create(
        mid_binding, "Active Pro accounts receive standard support", "development-p19"
    )
    mission = await c.detail(mid)
    if os.getenv("NEXUS_P20_HOME") or os.getenv("NEXUS_P21_HOME"):
        from integration.p20.qualification import exercise

        rehearsal = await exercise(config, mission, Path(os.environ["WORKFLO_ROOT"]))
        try:
            build_api(
                pool,
                config,
                (),
                Ed25519PrivateKey.generate(),
                {},
                proposal_store=rehearsal,
            )
        except ValueError as exc:
            assert "synthetic" in str(exc)
        else:
            raise AssertionError("non-synthetic intake accepted")

    else:
        rehearsal = Rehearsal(Path(os.environ["WORKFLO_ROOT"]))
        store = await rehearsal.attach(config, mission)
        folder = store.directory
        worker = store.worker
        try:
            build_api(
                pool, config, (), Ed25519PrivateKey.generate(), {}, proposal_store=store
            )
        except ValueError as exc:
            assert "synthetic" in str(exc)
        else:
            raise AssertionError("non-synthetic intake accepted")

        assert (
            store.project(
                config, {**mission, "expires": datetime.now(UTC) - timedelta(seconds=1)}
            )["state"]
            == "expired"
        )
        assert store.project(config, mission)["state"] == "rehearsed"
        for mutation in (
            {"revoked": True},
            {"digest": "changed"},
            {"state": "cancelled"},
        ):
            assert (
                store.project(config, {**mission, **mutation})["state"] == "unavailable"
            )
        assert (
            ProofStore(folder, worker, worker).project(config, mission)["state"]
            == "unavailable"
        )
        assert (
            store.project(config.model_copy(update={"binding_id": uuid4()}), mission)[
                "state"
            ]
            == "unavailable"
        )
        blob = folder / (str(mid) + ".json")
        raw = blob.read_bytes()
        blob.write_bytes(raw.replace(b"test_active_pro", b"test_active_bad"))
        assert store.project(config, mission)["state"] == "unavailable"
        blob.write_bytes(raw)
    app = build_api(
        pool,
        config,
        (),
        Ed25519PrivateKey.generate(),
        {},
        synthetic=True,
        proposal_store=rehearsal,
    )
    app.mount("/console", StaticFiles(directory="dist/console", html=True))
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = "http://127.0.0.1:" + str(sock.getsockname()[1])
    server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False))
    task = asyncio.create_task(server.serve(sockets=[sock]))
    try:
        for _ in range(100):
            if server.started:
                break
            await asyncio.sleep(0.02)
        async with httpx.AsyncClient(base_url=url, trust_env=False) as client:
            path = "/nexus/v1/missions/" + str(mid)
            assert (await client.get(path)).status_code == 401
            client.headers["Authorization"] = "Bearer " + token
            r = await client.get(path)
            r.raise_for_status()
            data = r.json()["data"]
            if os.getenv("NEXUS_P21_HOME"):
                proof = data["proposal_proof"]
                assert not proof["execution_allowed"]
                nodes = {node["id"]: node for node in proof["graph"]}
                assert nodes["qa"]["parents"] == ["artifact", "suite"]
                assert (
                    nodes["runtime"]["status"] == nodes["review"]["status"] == "Missing"
                )
                assert nodes["qa"]["digest"] == proof["job"]["receipt"]
                assert len(proof["paired"]["after"]) == 11
                print(
                    "Only pro/active changed across 11 paired HTTP cases. Graph binds QA and leaves deployment and Handrail missing."
                )
            assert (
                data["proposal_proof"]["state"] == "rehearsed"
                and data["assessment"]["qa"] == "unproven"
            )
            print(
                "Authenticated mission, plan, key, tamper and revocation checks passed",
                flush=True,
            )
        if os.getenv("P19_SCREEN_DIR"):
            child = await asyncio.create_subprocess_exec(
                "node",
                "integration/p21/journey.mjs"
                if os.getenv("NEXUS_P21_HOME")
                else "integration/p20/journey.mjs"
                if os.getenv("NEXUS_P20_HOME")
                else "integration/p19/journey.mjs",
                stdin=asyncio.subprocess.PIPE,
                env={
                    k: os.environ[k]
                    for k in ("PATH", "HOME", "P19_SCREEN_DIR", "CHROME_PATH")
                    if k in os.environ
                },
            )
            await child.communicate(encode({"url": url, "token": token}).encode())
            assert child.returncode == 0
        if os.getenv("NEXUS_P21_HOME"):
            from integration.p21.session import Session

            other = await c.create(
                mid_binding, "Check Active Pro regression again", "p21-fresh-run"
            )
            second = await c.detail(other)
            await rehearsal.attach(config, second)
            reopened = Session(rehearsal.home, rehearsal.worker)
            proof = reopened.project(config, second)
            assert proof["job"]["generation"] == 1
            assert proof["review"] != reopened.project(config, mission)["review"]
            reopened.queue.cancel(proof["job"]["id"])
            async with httpx.AsyncClient(base_url=url, trust_env=False) as client:
                client.headers["Authorization"] = "Bearer " + token
                response = await client.get("/nexus/v1/missions/" + str(other))
                response.raise_for_status()
                assert response.json()["data"]["proposal_proof"] == {
                    "state": "unavailable",
                    "execution_allowed": False,
                }
                assert (await client.get(path)).json()["data"]["proposal_proof"][
                    "state"
                ] == "rehearsed"
            print(
                "Fresh job completed on first lease. Cancellation hid the second receipt and preserved the first mission."
            )
    finally:
        server.should_exit = True
        await task
        await pool.close()


if __name__ == "__main__":
    asyncio.run(run())
