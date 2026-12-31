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
from nexus.observe import Binding, Rejected
from nexus.runtime import worker


async def exercise_api(binding, engines, *, expired_preview=False, set_revision=None):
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
        if os.getenv("NEXUS_BROWSER") in ("test", "pilot", "review"):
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
            # Commit an update after the snapshot starts, before mission detail reads it.
            async with c.transaction(snapshot=True) as snapshot:
                async with c.transaction() as writer:
                    await writer.execute("UPDATE nexus.missions SET state=state WHERE id=$1", UUID(mid))
                reader = Coordinator(pool, scope, c.actor, engines, db=snapshot)
                assert (await reader.detail(UUID(mid), snapshot=True))["version"] == m["version"]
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

            async def governance(route, body):
                response = await client.post(
                    "/nexus/v1/" + route, json=body, headers=headers(k=str(uuid4()))
                )
                assert response.status_code == 200, response.text
                return response.json()["data"]

            observer = {
                "name": "Engine status",
                "version": "1.0.0",
                "capabilities": ["workflo.read", "handrail.preview.read"],
            }
            rule = await governance("policies", observer)
            agent = await governance("agents", {**observer, "policy_id": rule["id"]})
            for cap, engine in zip(observer["capabilities"], (wf, hr), strict=True):
                query = {"agent_id": agent["id"], "mission_id": mid, "capability": cap}
                permit = await governance("execution-grants", query)
                snapshot = await governance(
                    "agent-runs", {**query, "grant_id": permit["id"]}
                )
                assert snapshot["status"] == "observed"
                assert snapshot["trace"] == [{"source": cap, "value": engine["status"]}]
                assert snapshot["plan_digest"] == detail["plan_digest"]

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
            legacy = (await client.get(path + "?limit=1", headers=headers())).json()
            ids = sorted([mid, second.json()["data"]["mission_id"]])
            assert legacy["meta"]["next_cursor"] == ids[0]
            last = await client.get(path, params={"cursor": ids[0]}, headers=headers())
            assert [r["mission_id"] for r in last.json()["data"]] == ids[1:]
            listing = await client.get(
                path + "?order=created_desc&limit=1", headers=headers()
            )
            nxt = listing.json()["meta"]["next_cursor"]
            assert nxt.startswith("h1.")
            assert (
                listing.json()["data"][0]["mission_id"]
                == second.json()["data"]["mission_id"]
            )
            for invalid in (
                {"cursor": nxt + "x"},
                {"cursor": nxt, "q": "Other"},
                {"cursor": nxt, "order": "created_asc"},
                {"cursor": ids[0]},
            ):
                assert (
                    await client.get(
                        path,
                        params={"order": "created_desc", **invalid},
                        headers=headers(),
                    )
                ).status_code == 422
            lookup = path + "/intake"
            assert (await client.get(lookup, headers=headers())).json()["data"][
                "mission_id"
            ] == mid
            assert (await client.get(lookup, headers=headers("reviewer"))).json()[
                "data"
            ] is None
            assert listing.json()["data"][0]["owner_id"] == str(
                grants[sha256(tokens["engineer"].encode()).hexdigest()].actor
            )
            assert (
                await client.get(
                    path, params={"cursor": str(uuid4())}, headers=headers()
                )
            ).status_code == 404
            tail = await client.get(
                path, params={"order": "created_desc", "cursor": nxt}, headers=headers()
            )
            assert (
                nxt
                and len(tail.json()["data"]) == 1
                and tail.json()["data"][0]["mission_id"] == mid
            )
            assert await c.run_once() is None

            # Crash just after the durable send boundary. A fresh claimant must never resend.
            third = (
                await client.post(path, json=create, headers=headers(k="mission-03"))
            ).json()["data"]
            third_url = path + "/" + third["mission_id"]
            report = {
                "repository": "example/service",
                "source_sha": "a" * 40,
                "ci_run": "123",
                "ci_result": "passed",
                "artifact_digest": "sha256:" + "a" * 64,
                "deployment_id": "rollout-2",
                "runtime_digest": "sha256:" + "b" * 64,
                "health": "healthy",
            }
            draft = (
                await client.post(
                    path,
                    headers=headers(k="new-draft"),
                    json={k: v for k, v in create.items() if k != "workflow_profile"},
                )
            ).json()["data"]
            draft_url = path + "/" + draft["mission_id"]
            link = draft_url + "/investigation"
            assert (
                await client.post(link, json=report, headers=headers("reader"))
            ).status_code == 403
            for bad in (
                {"source_sha": "main"},
                {"approved": True},
                {"repository": "../x"},
            ):
                assert (
                    await client.post(link, json={**report, **bad}, headers=headers())
                ).status_code == 422
            saved = await client.post(link, json=report, headers=headers())
            assert saved.status_code == 202
            assert (await client.post(link, json=report, headers=headers())).json()[
                "data"
            ] == saved.json()["data"]
            assert (
                await client.post(link, json=report, headers=headers(k="stale-link"))
            ).status_code == 409
            reopened = (await client.get(draft_url, headers=headers())).json()["data"]
            assert reopened["investigation"]["blocker"] == "artifact_mismatch"
            assert reopened["state"] == "awaiting_plan"
            bad_source = await client.post(
                third_url + "/investigation",
                json={**report, "source_sha": "b" * 40},
                headers=headers(k="wrong-source"),
            )
            assert bad_source.status_code == 409
            doc = (await client.get(draft_url + "/export", headers=headers())).json()[
                "data"
            ]
            assert verify(
                doc, key.public_key(), scope.tenant, UUID(draft["mission_id"]), 2
            )
            assert doc["manifest"]["investigations"][-1] == reopened["investigation"]
            assert (
                await client.get(path + "?order=created_desc", headers=headers())
            ).json()["data"][0]["blocker"] == "artifact_mismatch"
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
            # Same project/environment UUIDs and summary, isolated Nexus tenant.
            # Use independent native identifiers in this database-only fixture.
            if set_revision:
                await exercise_history(client, headers, c, bid, scope, path)
                await check_history_plan(c, config, key)
                foreign_scope = Scope(
                    uuid4(), uuid4(), scope.project, scope.environment
                )
                foreign = Coordinator(pool, foreign_scope, uuid4(), ())
                other_binding = uuid4()
                async with foreign.transaction() as db:
                    separate = Binding(
                        **{name: uuid4() for name in Binding.model_fields}
                    )
                    await db.execute(
                        """INSERT INTO nexus.bindings
                        (tenant,id,workspace,project,environment,refs,digest)
                        VALUES($1,$2,$3,$4,$5,$6,$7)""",
                        foreign_scope.tenant,
                        other_binding,
                        foreign_scope.workspace,
                        scope.project,
                        scope.environment,
                        separate.model_dump_json(),
                        digest(separate.model_dump(mode="json")),
                    )
                foreign_id = str(
                    await foreign.create(other_binding, create["intent"], "foreign")
                )
                await foreign.create(
                    other_binding, "Other private defect", "other-foreign"
                )
                isolation = config.model_copy(
                    update={"scope": foreign_scope, "binding_id": other_binding}
                )
                other_app = build_api(pool, isolation, engines, key, {}, synthetic=True)
                async with httpx.AsyncClient(
                    base_url="http://test", transport=httpx.ASGITransport(app=other_app)
                ) as other:
                    params = {"order": "created_desc", "limit": 1}
                    foreign_page = (
                        await other.get(path, params=params, headers=headers())
                    ).json()
                    assert foreign_page["meta"]["total"] == 2
                    foreign_cursor = foreign_page["meta"]["next_cursor"]
                    assert foreign_cursor
                    params["cursor"] = foreign_cursor
                    assert (
                        await client.get(path, params=params, headers=headers())
                    ).status_code == 422
                    assert (await other.get(path, params=params)).status_code == 401
                    assert (
                        await other.get(path + "/intake", headers=headers())
                    ).json()["data"] is None
                    removed = isolation.model_copy(update={"grants": {}})
                    revoked = build_api(pool, removed, engines, key, {}, synthetic=True)
                    async with httpx.AsyncClient(
                        base_url="http://test",
                        transport=httpx.ASGITransport(app=revoked),
                    ) as former:
                        assert (
                            await former.get(path, params=params, headers=headers())
                        ).status_code == 401
                    await foreign.revoke(other_binding)
                    assert (
                        await other.get(path, params=params, headers=headers())
                    ).status_code == 403
                hidden = await client.get(
                    path,
                    params={"order": "created_desc", "q": "Other private defect"},
                    headers=headers(),
                )
                assert (
                    hidden.json()["data"] == [] and hidden.json()["meta"]["total"] == 0
                )
                listed = (await client.get(path, headers=headers())).json()["data"]
                assert all(row["mission_id"] != foreign_id for row in listed)
                for endpoint in (
                    "/" + foreign_id,
                    "/" + foreign_id + "/export",
                    "?cursor=" + foreign_id,
                ):
                    assert (
                        await client.get(path + endpoint, headers=headers())
                    ).status_code == 404
            review_url = url + "/shadow-review"
            inbox = (
                await client.get(
                    "/nexus/v1/approval-inbox", headers=headers("reviewer")
                )
            ).json()["data"]
            assert any(row["id"] == mid for row in inbox)
            review = {"decision": "agree", "preview_digest": hr["preview_digest"]}
            assert (
                await client.post(review_url, json=review, headers=headers(v=cursor))
            ).status_code == 403
            wrong = {**review, "preview_digest": "0" * 64}
            assert (
                await client.post(
                    review_url, json=wrong, headers=headers("reviewer", v=cursor)
                )
            ).status_code == 409
            if set_revision:
                set_revision(2)
                stale = await client.post(
                    review_url,
                    json=review,
                    headers=headers("reviewer", k="changed-preview", v=cursor),
                )
                assert stale.status_code == 409
                set_revision(1)
            response = await client.post(
                review_url, json=review, headers=headers("reviewer", v=cursor)
            )
            assert "cus_101" not in encode(snapshot)
            assert "review_target" not in detail
            inspector = (await client.get(url, headers=headers("reviewer"))).json()[
                "data"
            ]
            assert inspector["review_target"] == policy.customer_id
            assessed = inspector["assessment"]
            assert assessed["authority"] == "shadow_only" and not assessed["execution_allowed"]
            assert assessed["feedback_current"] is (not expired_preview)
            assert assessed["handrail_id"] == hr["id"]
            assert assessed["workflo_id"] == detail["engines"]["workflo"]["id"]
            if expired_preview:
                assert response.status_code == 409, response.text
            else:
                assert response.status_code == 202, response.text
                assert response.json()["data"]["shadow_review"]["decision"] == "agree"
                assert (
                    await client.post(
                        review_url,
                        json=review,
                        headers=headers("reviewer", k="duplicate-review", v=cursor + 1),
                    )
                ).status_code == 409
                assert await c.run_once() is None
                reviewed = (
                    await client.get(url + "/export", headers=headers())
                ).json()["data"]
                assert verify(
                    reviewed, key.public_key(), scope.tenant, UUID(mid), cursor + 1
                )
                assert reviewed["manifest"]["shadow_review"]["decision"] == "agree"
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


async def exercise_history(client, headers, c, bid, scope, path):
    from datetime import UTC, datetime

    stamp = datetime(2020, 1, 2, tzinfo=UTC)
    ids = sorted([uuid4() for _ in range(4)], reverse=True)
    async with c.transaction() as db:
        for i, uid in enumerate(ids):
            await db.execute(
                """INSERT INTO nexus.missions
                (tenant,id,binding,request_key,intent,version,state)
                VALUES($1,$2,$3,$4,'Cursor fixture',1,'cancelled')""",
                scope.tenant,
                uid,
                bid,
                str(uid),
            )
            if i < 3:
                await db.execute(
                    """INSERT INTO nexus.events(tenant,mission,seq,actor,kind,detail,created_at)
                    VALUES($1,$2,1,$3,'plan_proposed','{}',$4)""",
                    scope.tenant,
                    uid,
                    c.actor,
                    stamp,
                )
    params = {"order": "created_desc", "limit": 1, "q": "Cursor fixture"}
    seen = []
    for i in range(4):
        page = (await client.get(path, params=params, headers=headers())).json()
        (row,) = page["data"]
        seen.append(UUID(row["mission_id"]))
        assert (row["created_at"] is None) == (i == 3)
        if i == 0:
            assert page["meta"]["total"] == 4
            added = await c.create(bid, "Cursor fixture", "insert-between-pages")
            async with c.transaction() as db:
                await db.execute(
                    """INSERT INTO nexus.events(tenant,mission,seq,actor,kind,detail)
                    VALUES($1,$2,2,$3,'cancelled','{}')""",
                    scope.tenant,
                    ids[1],
                    c.actor,
                )
                await db.execute(
                    "UPDATE nexus.missions SET version=2 WHERE id=$1", ids[1]
                )
        if i == 1:
            assert row["last_activity_at"] > row["created_at"]
        params["cursor"] = page["meta"]["next_cursor"]
    assert seen == ids and not params["cursor"]
    fresh = (
        await client.get(
            path,
            params={"order": "created_desc", "q": "Cursor fixture"},
            headers=headers(),
        )
    ).json()
    assert [UUID(row["mission_id"]) for row in fresh["data"]] == [added, *ids]


async def check_history_plan(c, config, key):
    """Exercise the exact scoped SQL on a disposable population. Keep no seed rows."""
    import json

    from nexus.history import read_page

    async with c.transaction() as db:
        seed = db.transaction()
        await seed.start()
        try:
            await db.execute(
                """WITH seeded AS (
              INSERT INTO nexus.missions(tenant,id,binding,request_key,intent,version,state)
              SELECT $1,gen_random_uuid(),$2,'scale-'||n,'Volume test',1,'cancelled'
              FROM generate_series(1,2048) n RETURNING tenant,id)
              INSERT INTO nexus.events(tenant,mission,seq,actor,kind,detail)
              SELECT tenant,id,1,$3,'plan_proposed','{}' FROM seeded""",
                config.scope.tenant,
                config.binding_id,
                c.actor,
            )

            class Planner:
                fetchval = db.fetchval

                async def fetch(self, sql, *args):
                    plan = json.loads(
                        await db.fetchval(
                            "EXPLAIN (ANALYZE, FORMAT JSON, TIMING OFF) " + sql, *args
                        )
                    )[0]["Plan"]
                    assert plan["Actual Rows"] == 11
                    return await db.fetch(sql, *args)

            rows, cursor, total = await read_page(
                Planner(), config, key, "created_desc", None, 10, "", ""
            )
            assert len(rows) == 10 and cursor and total >= 2048
        finally:
            await seed.rollback()
