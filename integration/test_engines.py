"""Exercises both pinned control planes using their own disposable fixtures."""

import asyncio
import json
import os
import subprocess
from pathlib import Path
from uuid import uuid4

import asyncpg
import httpx
import pytest
from app.core.config import settings
from conftest import _no_real_executor, _reset_rate_limits, token_test_material  # noqa: F401
from test_agent_missions import _mission, api, workspace  # noqa: F401

from nexus.control import Conflict, Coordinator, Scope
from nexus.observe import Binding, Unavailable, observe

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.asyncio
async def test_real_engine_observation(workspace, monkeypatch, tmp_path):  # noqa: F811
    monkeypatch.setattr(settings, "agent_evidence_dir", str(tmp_path))
    w = workspace
    parent = "/v2/runs/" + w.run_id

    async def run():
        response = await w.api.get(parent, params=w.query, headers=w.dev)
        assert response.status_code == 200
        return response.json()

    before = await run()
    created = await _mission(w, "nexus-inspect-1")
    assert created.status_code == 201
    mission = created.json()
    child = await asyncio.create_subprocess_exec(
        "node",
        "--import",
        "./.engines/handrail/tests/node_modules/tsx/dist/loader.mjs",
        "integration/shadow.mts",
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        env={
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in {
                "PATH",
                "PATHEXT",
                "SYSTEMROOT",
                "WINDIR",
                "COMSPEC",
                "HOME",
                "USERPROFILE",
                "APPDATA",
                "LOCALAPPDATA",
                "TMP",
                "TEMP",
            }
        },
    )
    try:
        info = json.loads(await asyncio.wait_for(child.stdout.readline(), 45))
        token = info.pop("token")
        shadow_token = info.pop("shadowToken")
        port = info.pop("port")
        binding = Binding(
            org=w.org, project=w.pid, run=w.run_id, mission=mission["id"], **info
        )
        async with httpx.AsyncClient(
            base_url=f"http://127.0.0.1:{port}", trust_env=False
        ) as hr:

            async def check(b):
                return await observe(
                    b, w.api, hr, w.dev["Authorization"].removeprefix("Bearer "), token
                )

            result = await check(binding)
            assert result.workflo.status == "completed"
            assert result.workflo.evidence.digest == mission["evidence"]["digest"]
            assert result.handrail.status == "PROPOSED"
            assert result.handrail.mode == "shadow"
            assert result.verdict == "unverified"
            assert "parameters" not in result.model_dump_json()
            assert "cus_101" not in result.model_dump_json()
            for key in ("run", "tenant", "environment"):
                with pytest.raises(Unavailable):
                    await check(binding.model_copy(update={key: uuid4()}))
            assert await run() == before
            engines = (w.api, hr, w.dev["Authorization"].removeprefix("Bearer "), token)
            await exercise_coordinator(binding, engines)
            from integration.api_checks import exercise_api

            await exercise_api(binding, (*engines[:3], shadow_token), expired_preview=True)
            assert await run() == before
            print(result.model_dump_json(indent=2))
    finally:
        child.stdin.close()
        assert await asyncio.wait_for(child.wait(), 20) == 0


async def exercise_coordinator(binding, engines):
    from dataclasses import replace

    from nexus.cli import execute, parser

    dsn = os.environ["NEXUS_TEST_DSN"]
    scope = Scope(uuid4(), uuid4(), uuid4(), uuid4())
    actor = uuid4()
    async with asyncpg.create_pool(dsn, min_size=1, max_size=3) as pool:
        c = Coordinator(pool, scope, actor, engines)
        key = await c.register(binding)
        assert await c.register(binding) == key
        created = await execute(
            c,
            parser().parse_args(
                ["create", str(key), "Read shadow preview", "--key", "first"]
            ),
        )
        mid = created["id"]
        assert await c.create(key, "Read shadow preview", "first") == mid
        with pytest.raises(Conflict):
            await c.create(key, "Different intent", "first")
        m = await c.detail(mid)
        assert m["state"] == "awaiting_plan"
        with pytest.raises(Conflict):
            await c.decide(mid, 1, "accept", "stale")
        assert await c.claim() is None
        accepted = await asyncio.gather(
            *(c.decide(mid, 1, "accept", m["digest"]) for _ in range(2)),
            return_exceptions=True,
        )
        assert (
            accepted.count(None) == 1
            and sum(isinstance(x, Conflict) for x in accepted) == 1
        )
        assert await pool.fetchval("SELECT count(*) FROM nexus.missions") == 0
        for other in (replace(scope, tenant=uuid4()), replace(scope, project=uuid4())):
            with pytest.raises(Conflict):
                await Coordinator(pool, other, actor, engines).detail(mid)
        async with c.transaction() as db:
            with pytest.raises(asyncpg.InsufficientPrivilegeError):
                async with db.transaction():
                    await db.execute("DELETE FROM nexus.events")
            with pytest.raises(asyncpg.InsufficientPrivilegeError):
                async with db.transaction():
                    await db.execute("UPDATE nexus.plans SET body='{}'")
        # Simulate a lost worker after its durable claim and before any HTTP calls.
        claims = await asyncio.gather(c.claim(), c.claim())
        assert claims.count(None) == 1
        async with c.transaction() as db:
            await db.execute(
                "UPDATE nexus.outbox SET available_at=clock_timestamp() WHERE mission=$1",
                mid,
            )
    async with asyncpg.create_pool(dsn, min_size=1, max_size=3) as pool:
        c = Coordinator(pool, scope, uuid4(), engines)
        processed = await execute(c, parser().parse_args(["work"]))
        assert processed["id"] == mid
        assert await c.run_once() is None
        m = await c.detail(mid)
        assert m["state"] == "observed" and m["result"]["verdict"] == "unverified"
        assert [e["seq"] for e in m["events"]] == [1, 2, 3, 4, 5]
        with pytest.raises(Conflict):
            await c.decide(mid, 5, "cancel")
        for case in ("cancel", "inflight", "failed", "revoked"):
            mid = await c.create(key, case, case)
            await c.decide(mid, 1, "accept", (await c.detail(mid))["digest"])
            if case == "cancel":
                await c.decide(mid, 2, "cancel")
                assert await c.claim() is None
            elif case == "inflight":

                async def stop_during_read(request, mid=mid):
                    await c.decide(mid, 3, "cancel")
                    return httpx.Response(503)

                async with httpx.AsyncClient(
                    base_url="https://fixture.invalid",
                    transport=httpx.MockTransport(stop_during_read),
                ) as stub:
                    worker = Coordinator(
                        pool, scope, actor, (stub, engines[1], "fixture", "fixture")
                    )
                    with pytest.raises(Conflict, match="no longer current"):
                        await worker.run_once()
            elif case == "failed":
                stub = httpx.AsyncClient(
                    base_url="https://fixture.invalid",
                    transport=httpx.MockTransport(lambda request: httpx.Response(503)),
                )
                offline = Coordinator(
                    pool, scope, actor, (stub, engines[1], "fixture", "fixture")
                )
                for _ in range(3):
                    assert await offline.run_once() == mid
                    async with c.transaction() as db:
                        await db.execute(
                            "UPDATE nexus.outbox SET available_at=clock_timestamp() WHERE mission=$1",
                            mid,
                        )
                await stub.aclose()
            else:
                await c.revoke(key)
                assert await c.claim() is None
                with pytest.raises(Conflict):
                    await c.create(key, "after revoke", "later")
            m = await c.detail(mid)
            assert m["state"] == (
                "cancelled" if case in ("cancel", "inflight") else "needs_review"
            )
            assert m["result"] is None
