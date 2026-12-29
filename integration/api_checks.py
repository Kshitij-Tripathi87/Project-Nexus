import asyncio
import os
import secrets
from datetime import timedelta
from hashlib import sha256
from uuid import UUID, uuid4

import asyncpg
import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nexus.api import Config, Grant, build_api, now
from nexus.control import Conflict, Coordinator, Scope, digest, encode
from nexus.dispatch import TOOLS
from nexus.engines import ShadowPolicy
from nexus.events import sign
from nexus.observe import Rejected
from nexus.runtime import worker


async def exercise_api(binding, engines):
    scope = Scope(*(uuid4() for _ in range(4)))
    key = Ed25519PrivateKey.generate()
    sender = Ed25519PrivateKey.generate()
    tokens = {
        name: secrets.token_urlsafe(32) for name in ("reader", "engineer", "reviewer")
    }
    if os.getenv("NEXUS_BROWSER") == "pilot":
        from getpass import getpass

        secret = getpass(
            "Choose a disposable access token (16+ ASCII characters, no spaces): "
        )
        if (
            not secret.isascii()
            or not secret.isprintable()
            or " " in secret
            or len(secret) < 16
        ):
            raise ValueError("Invalid pilot token")
        tokens["reviewer"] = secret
    grants = {
        sha256(t.encode()).hexdigest(): Grant(
            actor=uuid4(),
            role=r,
            audience="nexus.v1",
            expires=now() + timedelta(hours=1),
            step_up_until=now() + timedelta(minutes=5),
        )
        for r, t in tokens.items()
    }
    policy = ShadowPolicy(
        source_commit="a" * 40,
        environment="staging",
        customer_id="cus_101",
        support_tier="priority",
    )
    async with asyncpg.create_pool(
        os.environ["NEXUS_TEST_DSN"], min_size=1, max_size=4
    ) as pool:
        c = Coordinator(pool, scope, uuid4(), engines, policy=policy)
        bid = await c.register(binding)
        config = Config(
            scope=scope,
            worker_id=c.actor,
            grants=grants,
            binding_id=bid,
            signing_id="local",
            dispatch_public_hex=key.public_key().public_bytes_raw().hex(),
            policy=policy,
        )
        c = worker(pool, config, engines, lambda: config)
        if os.getenv("NEXUS_ENGINE_DEMO"):
            from integration.browser import exercise_browser
            from integration.signup import disposable

            async with disposable() as execution:
                app = build_api(
                    pool,
                    config,
                    engines,
                    key,
                    {},
                    synthetic=True,
                    demo="engine_shadow",
                    execution=execution,
                )
                await exercise_browser(app, c, tokens, key, scope)
                async with c.transaction() as db:
                    assert (
                        await db.fetchval("SELECT count(*) FROM nexus.demo_customers")
                        == 0
                    )
                    assert (
                        await db.fetchval("SELECT count(*) FROM nexus.demo_receipts")
                        == 0
                    )
            return
        app = build_api(
            pool,
            config,
            engines,
            key,
            {("handrail", "edge"): sender.public_key()},
            synthetic=True,
        )
        if os.getenv("NEXUS_BROWSER") in ("test", "pilot"):
            from integration.browser import exercise_browser

            await exercise_browser(app, c, tokens, key, scope)
            return
        async with httpx.AsyncClient(
            base_url="http://test", transport=httpx.ASGITransport(app=app)
        ) as client:
            path = "/nexus/v1/missions"

            def headers(role="engineer", k="mission-01", v=1):
                return {
                    "Authorization": "Bearer " + tokens[role],
                    "Idempotency-Key": k,
                    "If-Match": f'"{v}"',
                }

            health = await client.get("/nexus/v1/health/engines", headers=headers())
            assert health.json()["data"] == {"workflo": True, "handrail": True}
            create = {
                "workspace_id": str(scope.workspace),
                "project_id": str(scope.project),
                "environment_id": str(scope.environment),
                "intent": "Check tier eligibility",
                "workflow_profile": "shadow.v1",
            }
            assert (await client.get(path)).status_code == 401
            assert (
                await client.post(path, json=create, headers=headers("reader"))
            ).status_code == 403
            assert (
                await client.post(
                    path,
                    json={**create, "tenant_id": str(scope.tenant)},
                    headers=headers(),
                )
            ).status_code == 422
            replies = await asyncio.gather(
                *(client.post(path, json=create, headers=headers()) for _ in range(2))
            )
            assert [r.status_code for r in replies] == [202, 202], [
                r.text for r in replies
            ]
            m = replies[0].json()["data"]
            assert replies[1].json()["data"] == m
            assert (
                await client.post(
                    path, json={**create, "intent": "Other"}, headers=headers()
                )
            ).status_code == 409
            mid = m["mission_id"]
            assert "idempotency_conflict" in (await c.detail(UUID(mid)))["attention"]
            async with c.transaction() as db:
                try:
                    async with db.transaction():
                        await db.execute(
                            """INSERT INTO nexus.missions(tenant,id,binding,request_key,intent,version,state)
                            VALUES($1,$2,$3,'foreign','outside',1,'awaiting_plan')""",
                            scope.tenant,
                            uuid4(),
                            uuid4(),
                        )
                except asyncpg.ForeignKeyViolationError:
                    pass
                else:
                    raise AssertionError("Unbound mission inserted")
            assert (
                await client.post(
                    path,
                    json=create,
                    headers={"Authorization": "Bearer " + tokens["engineer"]},
                )
            ).status_code == 422
            url = path + "/" + mid
            replan = await client.post(
                url + "/replan",
                json={"reason": "Review intent again"},
                headers=headers(),
            )
            assert replan.status_code == 202, replan.text
            revised = replan.json()["data"]
            assert revised["plan_digest"] != m["plan_digest"]
            accept = {
                "plan_version": 2,
                "plan_digest": revised["plan_digest"],
                "acceptance_reason": "Shadow only",
            }
            aurl = url + "/plan/accept"
            assert (
                await client.post(aurl, json=accept, headers=headers(v=2))
            ).status_code == 403
            assert (
                await client.post(aurl, json=accept, headers=headers("reviewer"))
            ).status_code == 409
            for _ in range(2):
                ok = await client.post(
                    aurl, json=accept, headers=headers("reviewer", v=2)
                )
                assert ok.status_code == 202, ok.text
            assert str(await c.run_once()) == mid
            detail = (await client.get(url, headers=headers("reader"))).json()["data"]
            assert detail["state"] == "observed", detail
            assert detail["aggregate_verdict"] == "unverified"
            wf = detail["engines"]["workflo"]
            hr = detail["engines"]["handrail"]
            assert wf["id"] != str(binding.mission) and wf["status"] == "completed"
            assert hr["id"] != str(binding.proposal) and hr["mode"] == "shadow"
            canvas = await client.get(url + "/workflow", headers=headers())
            assert canvas.json()["data"]["nodes"][1]["status"] == "PROPOSED"
            payload = {
                "event_type": "handrail.preview.ready",
                "native_id": hr["id"],
                "evidence_digest": "sha256:" + hr["preview_digest"],
            }
            body = {
                "source_engine": "handrail",
                "sequence": 1,
                "schema_version": "1.0",
                "audience": "nexus",
                "key_id": "edge",
                "event_id": str(uuid4()),
                "occurred_at": now().isoformat().replace("+00:00", "Z"),
                "tenant_id": str(scope.tenant),
                "mission_id": mid,
                "payload": payload,
                "payload_digest": digest(payload),
            }
            incoming = "/internal/v1/events"
            signed = sign(body, sender)
            assert (
                await client.post(incoming, json={**signed, "sequence": 2})
            ).status_code == 403
            assert (
                await client.post(incoming, json=sign({**body, "sequence": 2}, sender))
            ).status_code == 409
            for duplicate in (False, True):
                r = await client.post(incoming, json=signed)
                assert r.status_code == 200, r.text
                assert r.json()["data"]["duplicate"] == duplicate
            repeat = {**body, "event_id": str(uuid4())}
            assert (
                await client.post(incoming, json=sign(repeat, sender))
            ).status_code == 409
            assert (
                await client.post(
                    incoming, json=sign({**body, "key_id": "unknown"}, sender)
                )
            ).status_code == 403
            assert (
                await client.post(
                    incoming, json=sign({**body, "tenant_id": str(uuid4())}, sender)
                )
            ).status_code == 403
            assert (
                await client.post(
                    incoming,
                    json=sign({**body, "payload_digest": "sha256:" + "0" * 64}, sender),
                )
            ).status_code == 403
            cursor = 0
            while True:
                r = await client.get(
                    url + "/events",
                    params={"cursor": cursor, "limit": 2},
                    headers=headers(),
                )
                assert r.status_code == 200, r.text
                page = r.json()
                for event in page["data"]:
                    signature = bytes.fromhex(event.pop("signature"))
                    key.public_key().verify(signature, encode(event).encode())
                    cursor += 1
                    assert event["sequence"] == cursor
                if not page["meta"]["next_cursor"]:
                    break
            assert cursor == detail["version"] + 1
            print(
                "P1 evidence:",
                {
                    "inspection": wf["id"],
                    "proposal": hr["id"],
                    "verdict": detail["aggregate_verdict"],
                    "signed_events": cursor,
                },
            )
            replay = (await client.get(url + "/events", headers=headers())).json()[
                "data"
            ]
            assert len(replay) == cursor
            calls = [
                event for event in replay if event["event_type"].endswith("_requested")
            ]
            assert [event["event_type"] for event in calls] == [
                t + "_requested" for t in TOOLS
            ]
            assert [event["payload"]["call"] for event in calls] == [1, 2, 3, 4]
            assert all("previous_result_digest" in e["payload"] for e in calls[1:])
            assert len({e["payload"]["grant_digest"] for e in calls}) == 1
            assert "session" not in encode(replay)
            from nexus.audit import verify

            assert (await client.get(url + "/export")).status_code == 401
            snapshot = (
                await client.get(url + "/export", headers=headers("reader"))
            ).json()["data"]
            assert (
                verify(snapshot, key.public_key(), scope.tenant, UUID(mid), cursor)
                == snapshot["digest"]
            )
            assert "Shadow only" not in encode(snapshot)
            assert "Check tier eligibility" not in encode(snapshot)
            async with c.transaction() as db:
                entry = await db.fetchrow(
                    "SELECT * FROM nexus.exports WHERE id=$1",
                    UUID(snapshot["manifest"]["export_id"]),
                )
                assert entry["digest"] == snapshot["digest"]
                assert (
                    entry["actor"]
                    == grants[sha256(tokens["reader"].encode()).hexdigest()].actor
                )
                await db.execute(
                    "SELECT set_config('nexus.tenant',$1,true)", str(uuid4())
                )
                assert await db.fetchval("SELECT count(*) FROM nexus.exports") == 0
            assert (await client.get(url + "/events", headers=headers())).json()[
                "data"
            ] == replay
            second = await client.post(
                path, json=create, headers=headers(k="mission-02")
            )
            cancel = await client.post(
                path + "/" + second.json()["data"]["mission_id"] + "/cancel",
                json={"reason": "No longer needed"},
                headers=headers(),
            )
            assert cancel.json()["data"]["state"] == "cancelled"
            listing = await client.get(path + "?limit=1", headers=headers())
            nxt = listing.json()["meta"]["next_cursor"]
            tail = await client.get(path, params={"cursor": nxt}, headers=headers())
            assert (
                nxt
                and len(tail.json()["data"]) == 1
                and tail.json()["data"][0]["mission_id"] != nxt
            )
            assert await c.run_once() is None

            # Crash just after the durable send boundary. A fresh claimant must never resend.
            third = (
                await client.post(path, json=create, headers=headers(k="mission-03"))
            ).json()["data"]
            third_url = path + "/" + third["mission_id"]
            decision = {
                **accept,
                "plan_version": 1,
                "plan_digest": third["plan_digest"],
            }
            assert (
                await client.post(
                    third_url + "/plan/accept",
                    json=decision,
                    headers=headers("reviewer"),
                )
            ).status_code == 202
            lost, lease, _, shadow = await c.claim()
            assert shadow and str(lost) == third["mission_id"]
            with pytest.raises(Rejected):
                await c.checkpoint(lost, lease, "handrail", None)
            with pytest.raises(Conflict):
                await c.checkpoint(lost, uuid4(), "workflo", None)
            duplicate = await asyncio.gather(
                c.checkpoint(lost, lease, "workflo", None),
                c.checkpoint(lost, lease, "workflo", None),
                return_exceptions=True,
            )
            assert (
                duplicate.count(None) == 1
                and sum(isinstance(r, Rejected) for r in duplicate) == 1
            )
            async with c.transaction() as db:
                await db.execute(
                    "UPDATE nexus.outbox SET available_at=clock_timestamp() WHERE mission=$1",
                    lost,
                )
            assert await c.run_once() is None
            blocked = await c.detail(lost)
            assert blocked["state"] == "needs_review" and blocked["result"] is None
            assert blocked["attention"] == ["dispatch_blocked"]
            # Losing the original reviewer session during final readback invalidates the result.
            fourth = (
                await client.post(path, json=create, headers=headers(k="mission-04"))
            ).json()["data"]
            final_id = UUID(fourth["mission_id"])
            accepted = await client.post(
                path + "/" + str(final_id) + "/plan/accept",
                json={**decision, "plan_digest": fourth["plan_digest"]},
                headers=headers("reviewer"),
            )
            assert accepted.status_code == 202
            checks = 0

            def rotate():
                nonlocal checks
                checks += 1
                if checks <= 4:
                    return config
                moved = dict(config.grants)
                moved["b" * 64] = moved.pop(
                    sha256(tokens["reviewer"].encode()).hexdigest()
                )
                return config.model_copy(update={"grants": moved})

            assert await worker(pool, config, engines, rotate).run_once() == final_id
            denied = await c.detail(final_id)
            assert (
                checks == 5
                and denied["state"] == "needs_review"
                and denied["result"] is None
            )
            assert await c.run_once() is None
            # A signed event cannot reopen a closed mission.
            assert (
                await client.post(
                    url + "/cancel",
                    json={"reason": "late"},
                    headers=headers(k="late-cancel", v=cursor),
                )
            ).status_code == 409
            assert (await client.get(url, headers=headers())).json()["data"][
                "state"
            ] == "observed"
