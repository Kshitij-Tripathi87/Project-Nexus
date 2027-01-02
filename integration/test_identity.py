"""Disposable two-realm security qualification. No vendor or customer connections."""

import json
import os
import time
from contextlib import AsyncExitStack
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import asyncpg
import httpx
import jwt
import pytest
import pytest_asyncio
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa

from nexus.control import Coordinator, Scope
from nexus.federation import Managed, Realm, Site, challenge, hashed
from nexus.identity import Authority, provision, scoped
from nexus.managed import managed_api
from nexus.observe import Binding

ORIGIN = "https://console.test"
MISSIONS = "/nexus/v1/missions"


class Provider:
    def __init__(self):
        self.codes = {}
        self.rotate()

    def rotate(self):
        self.kid = str(uuid4())
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def authorize(self, url, subject, fault=""):
        params = parse_qs(urlsplit(url).query)
        code = str(uuid4())
        self.codes[code] = (params, subject, fault)
        return (
            params["redirect_uri"][0] + "?state=" + params["state"][0] + "&code=" + code
        )

    def reply(self, req):
        if req.url.path == "/keys":
            jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(self.key.public_key()))
            return httpx.Response(200, json={"keys": [dict(jwk, kid=self.kid)]})
        assert req.url.path == "/token"
        form = parse_qs(req.content.decode())
        params, subject, fault = self.codes.pop(form["code"][0])
        assert form["redirect_uri"] == params["redirect_uri"]
        assert challenge(form["code_verifier"][0]) == params["code_challenge"][0]
        assert params["code_challenge_method"] == ["S256"]
        now = int(time.time())
        claims = {
            "iss": "https://id.test",
            "sub": subject,
            "aud": params["client_id"][0],
            "nonce": params["nonce"][0],
            "iat": now,
            "exp": now + 1800,
            "auth_time": now,
            "acr": "high",
            "amr": ["mfa"],
            "email": "same@example.invalid",
        }
        if fault in ("iss", "nonce", "aud"):
            claims[fault] = "wrong"
        if fault == "expired":
            claims["exp"] = now - 60
        if fault == "old":
            claims["auth_time"] = now - 301
        token = jwt.encode(
            claims,
            rsa.generate_private_key(public_exponent=65537, key_size=2048)
            if fault == "signature"
            else self.key,
            algorithm="RS256",
            headers={"kid": self.kid},
        )
        return httpx.Response(
            200, json={"id_token": "bad" if fault == "malformed" else token}
        )


def native(refs, requests, sources=(), fixture=None):
    def reply(req):
        requests.append(req.method)
        assert req.method == "GET"
        for i, source in enumerate(sources, 1):
            if req.url.path == "/v1/change-proposals/" + str(source["proposal"]):
                rev = fixture.versions[i]
                return httpx.Response(
                    200,
                    json={
                        "proposal": {
                            "id": str(source["proposal"]),
                            "tenant_id": str(refs.tenant),
                            "environment_id": str(refs.environment),
                            "mode": "shadow",
                            "status": "PROPOSED",
                            "revision": rev,
                            "action_name": "customer.set_support_tier",
                            "action_version": 1,
                            "preview_digest": f"{i * 100 + rev:064x}",
                            "reconciliation_required": False,
                            "parameters": {
                                "customer_id": source["customer"],
                                "support_tier": "priority",
                            },
                            "policy_version": 3,
                            "expires_at": fixture.end,
                        },
                        "snapshot": {
                            "proposal_id": str(source["proposal"]),
                            "tenant_id": str(refs.tenant),
                            "row_count": 1,
                            "created_at": fixture.start,
                            "redacted_diff": [
                                {
                                    "before": {"support_tier": "standard"},
                                    "after": {"support_tier": "priority"},
                                }
                            ],
                        },
                    },
                )
        if req.url.host == "wf":
            return httpx.Response(
                200,
                json={
                    "id": str(refs.mission),
                    "run_id": str(refs.run),
                    "mission_type": "admission_consistency_v1",
                    "status": "completed",
                    "evidence": {"digest": None},
                },
            )
        return httpx.Response(
            200,
            json={
                "proposal": {
                    "id": str(refs.proposal),
                    "tenant_id": str(refs.tenant),
                    "environment_id": str(refs.environment),
                    "mode": "shadow",
                    "status": "PROPOSED",
                    "revision": 1,
                    "action_name": "customer.set_support_tier",
                    "action_version": 1,
                    "preview_digest": None,
                    "reconciliation_required": False,
                }
            },
        )

    return httpx.MockTransport(reply)


@pytest_asyncio.fixture
async def tenant_pair(monkeypatch, request):
    from integration.delivery_fixture import Fixture

    delivery_fixture = Fixture(
        monkeypatch, os.getenv("NEXUS_TEST_PUBLIC_GITHUB") == "1"
    )
    if (
        request.node.name.startswith(("test_integration_app", "test_managed_browser"))
        and os.getenv("NEXUS_TEST_PUBLIC_GITHUB") != "1"
    ):
        from integration.delivery_fixture import AppFixture

        delivery_fixture = AppFixture(monkeypatch)
    if "NEXUS_TEST_DSN" not in os.environ:
        pytest.skip("Use integration/run_pg.py --nexus")
    async with AsyncExitStack() as stack:
        pool = await stack.enter_async_context(
            asyncpg.create_pool(os.environ["NEXUS_TEST_DSN"], min_size=1, max_size=1)
        )
        provider = Provider()
        client = await stack.enter_async_context(
            httpx.AsyncClient(transport=httpx.MockTransport(provider.reply))
        )
        clients = {}
        signer = ed25519.Ed25519PrivateKey.generate()
        shadow = request.node.name.startswith(
            ("test_delivery[shadow", "test_managed_browser", "test_record_set")
        )
        from datetime import UTC, datetime, timedelta

        from nexus.engines import ShadowPolicy

        delivery_fixture.versions = {i: 1 for i in range(1, 6)}
        delivery_fixture.start = (datetime.now(UTC) - timedelta(minutes=5)).isoformat()
        delivery_fixture.end = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
        realms = []
        requests = []
        for slug in ("red", "blue"):
            key = "NEXUS_" + slug.upper()
            monkeypatch.setenv(key, "local-test")
            scope = Scope(*(uuid4() for _ in range(4)))
            refs = Binding(**{k: uuid4() for k in Binding.model_fields})
            sources = (
                [
                    {"proposal": uuid4(), "customer": "cus_demo_" + letter}
                    for letter in "ABCDE"
                ]
                if shadow and slug == "red"
                else []
            )
            engines = tuple(
                [
                    await stack.enter_async_context(
                        httpx.AsyncClient(
                            base_url="https://" + host,
                            transport=native(refs, requests, sources, delivery_fixture),
                        )
                    )
                    for host in ("wf", "hr")
                ]
                + ["wf", "hr"]
            )
            clients[key] = engines
            worker = uuid4()
            binding = await Coordinator(pool, scope, worker, engines).register(refs)
            site = Site(
                review_sources=sources,
                policy=ShadowPolicy(
                    source_commit="a" * 40,
                    customer_id="cus_demo",
                    environment="staging",
                    support_tier="priority",
                )
                if shadow
                else None,
                dispatch_public_hex=signer.public_key().public_bytes_raw().hex()
                if shadow
                else None,
                github=delivery_fixture.source,
                github_app=getattr(delivery_fixture, "app", None)
                if slug == "red"
                else None,
                scope=scope,
                binding_id=binding,
                worker_id=worker,
                engine_prefix=key,
                workspace_name="Operations",
                project_name="Identical",
                environment_name="Stage",
                signing_id="fixture",
            )
            r = Realm(
                slug=slug,
                tenant=scope.tenant,
                name=slug,
                issuer="https://id.test",
                authorization_endpoint="https://id.test/authorize",
                token_endpoint="https://id.test/token",
                jwks_uri="https://id.test/keys",
                client_id=slug,
                secret_env=key,
                owner_subject="owner-" + slug,
                mfa_acr="high",
                scim_hash=hashed(slug * 16),
                sites=(site,),
            )
            realms.append(r)
            await provision(pool, r)
            await provision(pool, r)
        config = Managed(origin=ORIGIN, realms=realms)
        app = managed_api(pool, config, clients, signer, client, console=False)

        async def browser():
            return await stack.enter_async_context(
                httpx.AsyncClient(
                    base_url=ORIGIN, transport=httpx.ASGITransport(app=app)
                )
            )

        async def login(slug, sub, fault="", expected=303):
            c = await browser()
            res = await c.get("/identity/login/" + slug)
            link = provider.authorize(res.headers["location"], sub, fault)
            result = await c.get(link)
            assert result.status_code == expected, result.text
            if expected == 303:
                assert (
                    "HttpOnly" in result.headers["set-cookie"]
                    and "Secure" in result.headers["set-cookie"]
                )
                state = (await c.get("/identity/session")).json()
                c.headers.update({"Origin": ORIGIN, "X-Nexus-CSRF": state["csrf"]})
            return c

        yield (
            pool,
            config,
            login,
            browser,
            provider,
            requests,
            clients,
            signer,
            client,
            delivery_fixture,
        )


async def invite(owner, subject, role):
    state = (await owner.get("/identity/session")).json()
    res = await owner.post(
        "/identity/invitations",
        json={"environment": state["environment"], "role": role, "subject": subject},
    )
    assert res.status_code == 201, res.text


async def create(c, scope, key=None, profile="observe.v1"):
    return await c.post(
        MISSIONS,
        json={
            "workspace_id": str(scope.workspace),
            "project_id": str(scope.project),
            "environment_id": str(scope.environment),
            "intent": "Identical incident",
            "workflow_profile": profile,
        },
        headers={"Idempotency-Key": key or str(uuid4())},
    )


@pytest.mark.asyncio
async def test_oidc_negatives(tenant_pair):
    pool, cfg, login, browser, provider, *_ = tenant_pair
    c = await browser()
    start = await c.get("/identity/login/red")
    callback = provider.authorize(start.headers["location"], "owner-red")
    assert (await c.get(callback.replace("state=", "state=bad"))).status_code == 400
    assert (await (await browser()).get(callback)).status_code == 400
    assert (await c.get(callback)).status_code == 303
    assert (await c.get(callback)).status_code == 400
    for fault in ("nonce", "iss", "aud", "expired", "malformed", "signature"):
        await login("red", "owner-red", fault, 401)
    await login("blue", "owner-red", expected=403)
    old = await login("red", "owner-red", "old")
    assert (await old.get("/identity/team")).status_code == 403
    provider.rotate()
    owner = await login("red", "owner-red")
    assert (await owner.get("/identity/team")).status_code == 200
    assert (
        await owner.post("/identity/logout", headers={"x-nexus-csrf": "forged"})
    ).status_code == 403
    assert (await owner.post("/identity/logout")).status_code == 200
    assert (await owner.get("/identity/session")).status_code == 401
    async with scoped(pool, cfg.realms[0]) as db:
        await db.execute(
            "UPDATE nexus.sessions SET revoked=clock_timestamp() WHERE revoked IS NULL"
        )
    assert (await old.get(MISSIONS)).status_code == 401


@pytest.mark.asyncio
async def test_two_realms(tenant_pair):
    pool, cfg, login, _browser, _provider, requests, *_ = tenant_pair
    from nexus.identity import require_legacy

    a, b = cfg.realms
    with pytest.raises(ValueError, match="Managed tenant"):
        await require_legacy(pool, a.sites[0].scope)
    owner = await login("red", "owner-red")
    second = await login("blue", "owner-blue")
    await invite(owner, "developer", "engineer")
    await invite(second, "developer", "reader")
    engineer = await login("red", "developer")
    reader = await login("blue", "developer")
    reader.headers.update(
        {"X-Tenant": str(a.tenant), "X-Role": "owner", "X-Actor": "owner-red"}
    )
    assert (await reader.get("/identity/team")).status_code == 403
    assert (await create(reader, b.sites[0].scope)).status_code == 403
    assert (await create(engineer, b.sites[0].scope)).status_code == 404
    for _ in range(2):
        res = await create(engineer, a.sites[0].scope)
        assert res.status_code == 202, res.text
    mid = res.json()["data"]["mission_id"]
    assert (await engineer.get(MISSIONS + "/" + mid + "/export")).status_code == 200
    for suffix in ("", "/events", "/export", "/workflow"):
        assert (await reader.get(MISSIONS + "/" + mid + suffix)).status_code == 404
    params = {"order": "created_desc", "q": "Identical", "limit": 1}
    first = (await engineer.get(MISSIONS, params=params)).json()
    assert first["meta"]["total"] == 2
    assert (await reader.get(MISSIONS, params=params)).json()["meta"]["total"] == 0
    params["cursor"] = first["meta"]["next_cursor"]
    assert (await reader.get(MISSIONS, params=params)).status_code == 422
    foreign = str(a.sites[0].scope.environment)
    assert (
        await reader.post("/identity/select", json={"environment": foreign})
    ).status_code == 403
    member = (await engineer.get("/identity/session")).json()["actor"]
    update = {"environment": foreign, "role": "reviewer", "active": True}
    assert (
        await owner.put("/identity/members/" + member, json=update)
    ).status_code == 200
    assert (await engineer.get(MISSIONS)).status_code == 401
    reviewer = await login("red", "developer")
    body = {
        "plan_version": 1,
        "plan_digest": res.json()["data"]["plan_digest"],
        "acceptance_reason": "inspect",
    }
    assert (
        await reviewer.post(
            MISSIONS + "/" + mid + "/plan/accept",
            json=body,
            headers={"Idempotency-Key": "self-review", "If-Match": '"1"'},
        )
    ).status_code == 403
    assert (
        await owner.put("/identity/members/" + member, json=dict(update, active=False))
    ).status_code == 200
    assert (await reviewer.get(MISSIONS + "/" + mid + "/export")).status_code == 401
    assert (await owner.get("/identity/audit")).status_code == 200
    assert member not in (await second.get("/identity/audit")).text
    assert await pool.fetchval("SELECT count(*) FROM nexus.sessions") == 0
    assert set(requests) == {"GET"}


@pytest.mark.asyncio
async def test_directory_and_worker(tenant_pair):
    pool, cfg, login, browser, _provider, requests, clients, *_ = tenant_pair
    r = cfg.realms[0]
    site = r.sites[0]
    service = await browser()
    service.headers.update(
        {"Authorization": "Bearer " + "red" * 16, "Idempotency-Key": "scim-create"}
    )
    assert (await service.get(MISSIONS)).status_code in (401, 403)
    user = {"externalId": "approver", "userName": "first"}
    path = "/scim/v2/Users"
    result = await service.post(path, json=user)
    assert result.status_code == 201, result.text
    uid = result.json()["id"]
    assert (await service.post(path, json=user)).json() == result.json()
    assert (await service.post(path, json=dict(user, active=False))).status_code == 409

    async def change(method, url, body):
        res = await service.request(
            method, url, json=body, headers={"Idempotency-Key": str(uuid4())}
        )
        assert res.status_code < 300, res.text
        return res.json()

    assert (await change("PUT", path + "/" + uid, dict(user, userName="second")))[
        "userName"
    ] == "second"
    group = await change(
        "POST",
        "/scim/v2/Groups",
        {"externalId": "ops", "displayName": "Review", "members": [{"value": uid}]},
    )
    owner = await login("red", "owner-red")
    res = await owner.put(
        "/identity/members/" + uid,
        json={
            "environment": str(site.scope.environment),
            "role": "reviewer",
            "active": True,
            "required_group": group["id"],
        },
    )
    assert res.status_code == 200, res.text
    reviewer = await login("red", "approver")
    await change(
        "PATCH",
        "/scim/v2/Groups/" + group["id"],
        {
            "Operations": [
                {"op": "remove", "path": "members", "value": [{"value": uid}]}
            ]
        },
    )
    assert (await reviewer.get(MISSIONS)).status_code == 401
    await login("red", "approver", expected=403)
    await change(
        "PATCH",
        "/scim/v2/Groups/" + group["id"],
        {"Operations": [{"op": "add", "path": "members", "value": [{"value": uid}]}]},
    )
    reviewer = await login("red", "approver")
    await invite(owner, "engineer", "engineer")
    engineer = await login("red", "engineer")
    created = (await create(engineer, site.scope)).json()["data"]
    mid = created["mission_id"]
    decision = await reviewer.post(
        MISSIONS + "/" + mid + "/plan/accept",
        json={
            "plan_version": 1,
            "plan_digest": created["plan_digest"],
            "acceptance_reason": "read only",
        },
        headers={"Idempotency-Key": "independent-review", "If-Match": '"1"'},
    )
    assert decision.status_code == 202, decision.text
    await change(
        "PATCH",
        path + "/" + uid,
        {"Operations": [{"op": "replace", "path": "active", "value": False}]},
    )
    assert (await reviewer.get(MISSIONS)).status_code == 401
    await login("red", "approver", expected=403)
    worker = Coordinator(
        pool,
        site.scope,
        site.worker_id,
        clients[site.engine_prefix],
        bound=site.binding_id,
        authority=Authority(r, site, lambda: True),
    )
    before = len(requests)
    assert await worker.run_once() is None
    assert len(requests) == before
    assert (await engineer.get(MISSIONS + "/" + mid)).json()["data"][
        "state"
    ] == "needs_review"
    assert uid in (await owner.get("/identity/audit")).text
    assert (
        await service.delete(
            "/scim/v2/Groups/" + group["id"],
            headers={"Idempotency-Key": "delete-group"},
        )
    ).status_code == 204


@pytest.mark.asyncio
async def test_admin_boundaries(tenant_pair):
    _, cfg, login, *_ = tenant_pair
    owner = await login("red", "owner-red")
    scope = cfg.realms[0].sites[0].scope
    for role in ("org_admin", "platform_admin", "agent_operator", "auditor"):
        await invite(owner, role, role)
        user = await login("red", role)
        assert (await create(user, scope)).status_code == 403
        assert (await user.get("/identity/team")).status_code == (
            200 if role == "org_admin" else 403
        )
        assert (await user.get("/identity/audit")).status_code == (
            200 if role in ("org_admin", "auditor") else 403
        )
        assert (
            await user.post(
                "/identity/resources", json={"kind": "workspace", "name": role}
            )
        ).status_code == (201 if role in ("org_admin", "platform_admin") else 403)
        assert (
            await user.post(
                "/identity/invitations",
                json={
                    "subject": "escalation",
                    "role": "reviewer",
                    "environment": str(scope.environment),
                },
            )
        ).status_code == 403
    state = (await owner.get("/identity/session")).json()
    assert (
        await owner.post(
            "/identity/select",
            json={"environment": state["environment"]},
            headers={"Origin": "https://other.invalid"},
        )
    ).status_code == 403
    assert (
        await owner.post("/identity/select", json={"environment": state["environment"]})
    ).status_code == 200
    assert (await owner.get(MISSIONS)).status_code == 403
    rotated = (await owner.get("/identity/session")).json()
    assert rotated["csrf"] != state["csrf"]
    assert (
        await owner.get(MISSIONS, headers={"X-Nexus-CSRF": rotated["csrf"]})
    ).status_code == 200


@pytest.mark.asyncio
async def test_governance_shadow(tenant_pair):
    _, cfg, login, _, _, requests, *_ = tenant_pair
    owner = await login("red", "owner-red")
    await invite(owner, "observer", "engineer")
    await invite(owner, "peer", "engineer")
    client = await login("red", "observer")
    peer = await login("red", "peer")
    foreign = await login("blue", "owner-blue")
    mid = (await create(client, cfg.realms[0].sites[0].scope)).json()["data"][
        "mission_id"
    ]
    before = (await client.get(MISSIONS + "/" + mid)).json()["data"]
    root = "/nexus/v1/"
    baseline_requests = list(requests)

    async def post(path, data, status=200, key=None, user=client):
        res = await user.post(
            root + path, json=data, headers={"Idempotency-Key": key or str(uuid4())}
        )
        assert res.status_code == status, res.text
        return res.json().get("data")

    definition = {
        "name": "Incident status",
        "version": "1.0.0",
        "capabilities": ["mission.read", "workflo.read"],
    }
    await post("policies", definition, 403, user=owner)
    await post("policies", dict(definition, capabilities=["customer.write"]), 422)
    await post("policies", dict(definition, mode="live"), 422)
    policy = await post("policies", definition)
    await post("policies", definition, 409)
    probe = "policies/" + policy["id"] + "/simulate"
    assert (await post(probe, {"capability": "external.infer"}))[
        "decision"
    ] == "shadow_boundary"
    reg = dict(definition, policy_id=policy["id"])
    await post("agents", dict(reg, capabilities=["handrail.preview.read"]), 403)
    agent = await post("agents", reg)
    run = {"agent_id": agent["id"], "mission_id": mid, "capability": "mission.read"}
    key = str(uuid4())
    assert (await post("agent-runs", run))["decision"] == "grant_required"
    await post("execution-grants", dict(run, capability="customer.write"), 403)
    await post("execution-grants", dict(run, mode="live"), 422)
    await post("execution-grants", run, 403, user=owner)
    await post("execution-grants", dict(run, mission_id=str(uuid4())), 404)
    issue_key = str(uuid4())
    grant = await post("execution-grants", run, key=issue_key)
    assert grant == await post("execution-grants", run, key=issue_key)
    await post(
        "execution-grants", dict(run, capability="workflo.read"), 409, key=issue_key
    )
    path = "execution-grants/" + grant["id"]
    assert (await foreign.get(root + path)).status_code == 404
    assert (await foreign.get(root + "execution-grants")).json()["data"] == []
    await post(path + "/revoke", {}, 403, user=peer)
    await post("agent-runs", dict(run, grant_id=grant["id"]), 403, user=peer)
    assert (
        await post(
            "agent-runs", dict(run, grant_id=grant["id"], capability="workflo.read")
        )
    )["decision"] == "binding_mismatch"
    assert (await post(path + "/revoke", {}))["state"] == "revoked"
    assert (await post("agent-runs", dict(run, grant_id=grant["id"])))[
        "decision"
    ] == "grant_revoked"
    grant = await post("execution-grants", run)
    request = dict(run, grant_id=grant["id"])
    observed = await post("agent-runs", request, key=key)
    assert observed["trace"][0]["value"] == "awaiting_plan"
    assert observed == await post("agent-runs", request, key=key)
    assert (await post("agent-runs", request))["decision"] == "grant_consumed"
    trace = root + "agent-runs/" + observed["id"] + "/trace"
    assert (await foreign.get(trace)).status_code == 404
    assert (await client.get(trace)).json()["data"]["grant"]["run_id"] == observed["id"]
    await post("execution-grants/" + grant["id"] + "/revoke", {}, 409)
    await post("agent-runs", dict(run, capability="customer.write"), 409, key)
    for cap, reason in [
        ("customer.write", "shadow_boundary"),
        ("external.infer", "shadow_boundary"),
        ("handrail.preview.read", "outside_policy"),
    ]:
        denied = await post("agent-runs", dict(run, capability=cap))
        assert denied["decision"] == reason and not denied["trace"]
    wf = dict(run, capability="workflo.read")
    permit = await post("execution-grants", wf)
    assert (await post("agent-runs", dict(wf, grant_id=permit["id"])))[
        "status"
    ] == "unavailable"
    for kind, item in [
        ("agents", agent),
        ("agent-runs", observed),
        ("policies", policy),
    ]:
        assert (await foreign.get(root + kind)).json()["data"] == []
        assert (await foreign.get(root + kind + "/" + item["id"])).status_code == 404
        assert (await client.get(root + kind + "/" + item["id"])).json()["data"][
            "history"
        ] == [item]
    path = "agents/" + agent["id"] + "/state"
    update = {"expected_revision": 1, "state": "suspended"}
    await post(path, update, 403, user=peer)
    pending = await post("execution-grants", run)
    await post(path, update)
    await post(path, dict(update, state="active"), 409)
    assert (await post("agent-runs", run))["decision"] == "suspended"
    await post(path, {"expected_revision": 2, "state": "active"})
    assert (await post("agent-runs", dict(run, grant_id=pending["id"])))[
        "decision"
    ] == "binding_mismatch"
    await post(path, {"expected_revision": 3, "state": "revoked"})
    await post(path, {"expected_revision": 4, "state": "active"}, 409)
    assert (await post("agent-runs", run))["decision"] == "revoked"
    assert (await client.get(MISSIONS + "/" + mid)).json()["data"] == before
    assert requests == baseline_requests


@pytest.mark.asyncio
async def test_governance_observation_sources(tenant_pair):
    pool, cfg, login, _, _, requests, clients, *_ = tenant_pair
    realm = cfg.realms[0]
    site = realm.sites[0]
    owner = await login("red", "owner-red")
    await invite(owner, "ops", "engineer")
    await invite(owner, "review", "reviewer")
    engineer = await login("red", "ops")
    reviewer = await login("red", "review")
    created = (await create(engineer, site.scope)).json()["data"]
    mid = created["mission_id"]
    accepted = await reviewer.post(
        MISSIONS + "/" + mid + "/plan/accept",
        json={
            "plan_version": 1,
            "plan_digest": created["plan_digest"],
            "acceptance_reason": "read only",
        },
        headers={"Idempotency-Key": "independent-review", "If-Match": '"1"'},
    )
    assert accepted.status_code == 202
    worker = Coordinator(
        pool,
        site.scope,
        site.worker_id,
        clients[site.engine_prefix],
        bound=site.binding_id,
        authority=Authority(realm, site, lambda: True),
    )
    await worker.run_once()
    result = (await engineer.get(MISSIONS + "/" + mid)).json()["data"]
    assert result["state"] == "observed"
    baseline = list(requests)

    async def save(kind, body):
        res = await engineer.post(
            "/nexus/v1/" + kind, json=body, headers={"Idempotency-Key": str(uuid4())}
        )
        assert res.status_code == 200, res.text
        return res.json()["data"]

    definition = {
        "name": "Read engine statuses",
        "version": "1.2.0",
        "capabilities": ["workflo.read", "handrail.preview.read"],
    }
    policy = await save("policies", definition)
    agent = await save("agents", {**definition, "policy_id": policy["id"]})
    for cap in definition["capabilities"]:
        query = {"agent_id": agent["id"], "mission_id": mid, "capability": cap}
        permit = await save("execution-grants", query)
        outcome = await save("agent-runs", {**query, "grant_id": permit["id"]})
        assert outcome["status"] == "observed"
        assert (
            outcome["trace"][0]["value"]
            == result["engines"][cap.split(".")[0]]["status"]
        )
        assert outcome["plan_digest"] == created["plan_digest"]
    assert requests == baseline


@pytest.mark.asyncio
async def test_grant_lifetime_and_drift(tenant_pair):
    import asyncio

    pool, cfg, login, _, _, requests, *_ = tenant_pair
    realm = cfg.realms[0]
    owner = await login("red", "owner-red")
    await invite(owner, "triage", "engineer")
    client = await login("red", "triage")
    scope = realm.sites[0].scope
    mid = (await create(client, scope)).json()["data"]["mission_id"]

    async def save(path, body):
        response = await client.post(
            "/nexus/v1/" + path,
            json=body,
            headers={"Idempotency-Key": str(uuid4()), "If-Match": '"1"'},
        )
        assert response.is_success, response.text
        return response.json()["data"]

    rule = {"name": "Review", "version": "1.0.0", "capabilities": ["mission.read"]}
    policy = await save("policies", rule)
    agent = await save("agents", {**rule, "policy_id": policy["id"]})
    query = {"agent_id": agent["id"], "mission_id": mid, "capability": "mission.read"}
    grant = await save("execution-grants", query)
    original = len(requests)

    async def consume(uid):
        return await save("agent-runs", {**query, "grant_id": str(uid)})

    results = await asyncio.gather(consume(grant["id"]), consume(grant["id"]))
    assert sorted(x["decision"] for x in results) == ["allowed", "grant_consumed"]
    assert len(requests) == original
    # Seed an already expired copy. No sleep or changes to production clock logic.
    expired = uuid4()
    async with scoped(pool, realm) as db:
        await db.execute(
            """INSERT INTO nexus.read_grants
            (tenant,binding,id,actor,request_key,fingerprint,body,issued_at)
            SELECT tenant,binding,$1,actor,$2,fingerprint,body,clock_timestamp()-interval '301 seconds'
            FROM nexus.read_grants WHERE id=$3""",
            expired,
            uuid4(),
            grant["id"],
        )
    assert (await consume(expired))["decision"] == "grant_expired"
    old = await save("execution-grants", query)
    await save("missions/" + mid + "/replan", {"reason": "Refresh scope"})
    stale = await consume(old["id"])
    assert stale["decision"] == "mission_changed" and stale["trace"] == []
    refreshed = await save("execution-grants", query)
    assert refreshed["plan_digest"] != old["plan_digest"]
    assert (await consume(refreshed["id"]))["status"] == "observed"


@pytest.mark.asyncio
async def test_assurance(tenant_pair):
    from cryptography.exceptions import InvalidSignature

    from nexus.assurance import verify

    _, cfg, login, _, _, requests, _, signer, *_ = tenant_pair
    site = cfg.realms[0].sites[0]
    owner = await login("red", "owner-red")
    await invite(owner, "read", "engineer")
    await invite(owner, "check", "reviewer")
    client = await login("red", "read")
    check = await login("red", "check")
    other = await login("blue", "owner-blue")
    mid = (await create(client, site.scope)).json()["data"]["mission_id"]
    base = "/nexus/v1/"
    baseline = list(requests)

    async def post(path, body, user=client, code=200):
        res = await user.post(
            base + path, json=body, headers={"Idempotency-Key": str(uuid4())}
        )
        assert res.status_code == code, res.text
        return res.json().get("data")

    definition = {"name": "Audit", "version": "1.0.0", "capabilities": ["mission.read"]}
    rule = await post("policies", definition)
    agent = await post("agents", {**definition, "policy_id": rule["id"]})
    query = {"agent_id": agent["id"], "mission_id": mid, "capability": "mission.read"}
    grant = await post("execution-grants", query)
    run = await post("agent-runs", {**query, "grant_id": grant["id"]})
    path = "evidence/" + run["id"]
    for route in ("evidence", "approval-inbox", "governance-audit"):
        assert (await other.get(base + route)).json()["data"] == []
    for suffix in ("", "/export"):
        assert (await other.get(base + path + suffix)).status_code == 404
    evidence = (await check.get(base + path)).json()["data"]
    assert evidence["can_review"] and evidence["finding"] == "linked"
    opinion = {"record_digest": evidence["record_digest"], "decision": "agree"}
    await post(path + "/review", opinion, client, 403)
    await post(
        path + "/review", {**opinion, "record_digest": "sha256:" + "0" * 64}, check, 409
    )
    await post(path + "/review", {**opinion, "decision": "apply"}, check, 422)
    saved = await post(path + "/review", opinion, check)
    assert saved == await post(path + "/review", opinion, check)
    await post(path + "/review", {**opinion, "decision": "disagree"}, check, 409)
    doc = (await client.get(base + path + "/export")).json()["data"]
    args = (signer.public_key(), site.scope.tenant, site.binding_id, run["id"])
    assert verify(doc, *args) == opinion["record_digest"]
    with pytest.raises(ValueError):
        verify(doc, signer.public_key(), uuid4(), site.binding_id, run["id"])
    doc["review"]["decision"] = "disagree"
    with pytest.raises(InvalidSignature):
        verify(doc, *args)
    events = (await client.get(base + "governance-audit")).json()["data"]
    assert sum(e["kind"] == "trace review" for e in events) == 1
    assert requests == baseline


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "profile,width", [("observe.v1", 64), ("shadow.v1", 64), ("shadow.v1", 40)]
)
async def test_delivery(tenant_pair, monkeypatch, profile, width):
    from integration.delivery_fixture import RUN, SHA
    from nexus.canonical import encode, sign

    _, cfg, login, _, _, requests, _, signer, _, fixture = tenant_pair
    site = cfg.realms[0].sites[0]
    owner = await login("red", "owner-red")
    await invite(owner, "release", "engineer")
    actor = await login("red", "release")
    other = await login("blue", "owner-blue")
    SHA = SHA[:width]
    monkeypatch.setattr("integration.delivery_fixture.SHA", SHA)
    mid = (await create(actor, site.scope, profile=profile)).json()["data"][
        "mission_id"
    ]
    root = MISSIONS + "/" + mid
    baseline = list(requests)
    query = {"source_sha": SHA, "run_id": RUN, "pull_number": 7, "mission_version": 1}

    async def save(body, key=None, user=actor, status=200):
        res = await user.post(
            root + "/delivery",
            json=body,
            headers={"Idempotency-Key": key or str(uuid4())},
        )
        assert res.status_code == status, res.text
        return res.json().get("data")

    await save(query, user=owner, status=403)
    await save({**query, "repository": "other/repo"}, status=422)
    await save({**query, "source_sha": "1" * 40}, status=502)
    await save({**query, "run_id": 42}, status=502)
    assert (await other.get(root + "/incident-graph")).status_code == 404
    key = str(uuid4())
    initial = await save(query, key)
    assert initial["finding"] == "build_missing"
    count = len(fixture.requests)
    assert await save(query, key) == initial and len(fixture.requests) == count
    await save({**query, "pull_number": 8}, key, status=409)

    def proof(role, d="a", age=0, health=True):
        runtime = role == "runtime"
        fields = {
            "subject": role,
            "digest": "sha256:" + d * 64,
            "timestamp": int(time.time()) - age,
            "deployment": "stage-42" if runtime else None,
            "healthy": health if runtime else None,
        }
        signed = sign(
            {**initial["context"], **fields},
            fixture.observer if runtime else fixture.builder,
        )
        return {**fields, "signature": signed["signature"]}

    build = proof("build", age=500)

    async def check(runtime, expected):
        assert (await save({**query, "build": build, "runtime": runtime}))[
            "finding"
        ] == expected

    await check(proof("runtime", "b"), "artifact_mismatch")
    await check(proof("runtime", age=310), "stale_observation")
    await check(proof("runtime", health=False), "health_unconfirmed")
    await save({**query, "build": {**build, "signature": "0" * 128}}, status=422)
    await check(proof("runtime"), "matched")
    graph = (await actor.get(root + "/incident-graph")).json()["data"]
    assert "intent" not in graph["record"]["mission"]
    signer.public_key().verify(
        bytes.fromhex(graph.pop("signature")), encode(graph).encode()
    )
    assert (
        graph["record"]["finding"] == "matched"
        and graph["record"]["authority"] == "shadow_only"
    )
    assert (await other.get("/nexus/v1/deployments")).json()["data"] == []
    if profile == "shadow.v1":
        detail = (await actor.get(root)).json()["data"]
        assert detail["plan"]["source_commit"] == "a" * 40 != SHA
        assert graph["record"]["delivery"]["source_sha"] == SHA
        assert graph["record"]["assessment"]["relationship"] == "unlinked"
        from cryptography.exceptions import InvalidSignature

        from nexus.audit import verify_assessment

        await invite(owner, "independent", "reviewer")
        reviewer = await login("red", "independent")
        path = root + "/assessment"
        assert (await other.get(path)).status_code == 404
        assert (await other.get(path + "/export")).status_code == 404

        async def read():
            return (await actor.get(path)).json()["data"]

        async def decide(user, action, a, status=200, token=None, **changes):
            body = {
                k: a["proposable_link"][k]
                for k in (
                    "delivery_id",
                    "affected_sha",
                    "candidate_sha",
                    "repository_id",
                    "attempt",
                )
            }
            body.update(action=action, facts_digest=a["facts_digest"], **changes)
            res = await user.post(
                path + "/candidate",
                json=body,
                headers={"Idempotency-Key": token or str(uuid4())},
            )
            assert res.status_code == status, res.text
            return res.json().get("data")

        a = await read()
        assert a["next_action"] == "propose_candidate"
        await decide(actor, "propose", a, 409, attempt=2)
        await decide(actor, "propose", a, 409, repository_id=1)
        await decide(actor, "propose", a, 409, candidate_sha="f" * 40)
        await decide(reviewer, "propose", a, 403)
        token = str(uuid4())
        proposal = await decide(actor, "propose", a, token=token)
        assert await decide(actor, "propose", a, token=token) == proposal
        await decide(reviewer, "review", a, 409)
        proposed = await read()
        await decide(actor, "review", proposed, 403)
        await decide(reviewer, "review", proposed)
        linked = await read()
        assert linked["relationship"] == "reviewed" and linked["qa"] == "unproven"
        assert linked["candidate"]["reviewer"] != linked["candidate"]["proposer"]
        assert (
            not linked["execution_allowed"]
            and linked["aggregate_verdict"] == "unverified"
        )
        packet = (await actor.get(path + "/export")).json()["data"]
        verified = verify_assessment(packet, signer.public_key(), linked["identity"])
        with pytest.raises(ValueError):
            verify_assessment(
                packet,
                signer.public_key(),
                dict(linked["identity"], tenant=str(uuid4())),
            )
        with pytest.raises(InvalidSignature):
            verify_assessment(
                dict(packet, complete=True), signer.public_key(), linked["identity"]
            )
        row = next(
            x
            for x in (await actor.get(MISSIONS)).json()["data"]
            if x["mission_id"] == mid
        )
        views = [
            verified,
            row["assessment"],
            (await actor.get(root)).json()["data"]["assessment"],
            (await actor.get(root + "/incident-graph")).json()["data"]["record"][
                "assessment"
            ],
        ]
        assert all(v["facts_digest"] == linked["facts_digest"] for v in views)
        await save({**query, "run_id": 42}, status=502)
        unknown = await read()
        assert unknown["comparison"] == "provider_unconfirmed"
        assert (
            unknown["delivery"]["finding"] == "matched"
            and unknown["relationship"] == "invalidated"
        )
        await check(proof("runtime"), "matched")
        assert (await read())["relationship"] == "invalidated"
    fixture.conclusion = "failure"
    assert (await save(query))["finding"] == "ci_failed"
    assert requests == baseline and set(fixture.requests) == {"GET"}
    assert (
        await actor.post(
            root + "/replan",
            json={"reason": "revise"},
            headers={"If-Match": '"1"', "Idempotency-Key": "p5-replan"},
        )
    ).is_success
    await save(query, status=409)
    if profile == "shadow.v1":
        assert (await read())["relationship"] == "invalidated"
        await decide(reviewer, "review", proposed, 409)
    assert (await actor.get(root + "/incident-graph")).json()["data"]["record"][
        "finding"
    ] == "mission_changed"


@pytest.mark.asyncio
async def test_integration_app(tenant_pair):
    from integration.delivery_fixture import RUN, SHA
    from nexus.integrations import observe, tick

    pool, cfg, login, browser, _, requests, _, _, _, fx = tenant_pair
    site = cfg.realms[0].sites[0]
    owner = await login("red", "owner-red")
    await invite(owner, "release", "engineer")
    engineer = await login("red", "release")
    blue = await login("blue", "owner-blue")
    health = "/nexus/v1/integration-health"
    refresh = "/nexus/v1/integration-refresh"
    assert (await blue.get(health)).json()["data"] == {"status": "not_configured"}
    assert (await owner.post(refresh, json={})).status_code == 403
    assert (await engineer.post(refresh, json={})).status_code == 202
    mid = (await create(engineer, site.scope)).json()["data"]["mission_id"]
    before = list(requests)
    root = MISSIONS + "/" + mid
    check = await engineer.post(
        root + "/delivery",
        json={"source_sha": SHA, "run_id": RUN, "mission_version": 1},
        headers={"Idempotency-Key": str(uuid4())},
    )
    assert check.status_code == 200, check.text
    anon = await browser()
    hook = "/hooks/github/" + str(site.binding_id)
    data, headers = fx.hook()
    assert (
        await anon.post(hook, content=data + b" ", headers=headers)
    ).status_code == 401
    assert (await anon.post(hook, content=data, headers=headers)).json() == {
        "status": "queued"
    }
    headers["X-GitHub-Delivery"] = str(uuid4())
    assert (await anon.post(hook, content=data, headers=headers)).json() == {
        "status": "duplicate"
    }
    assert (await anon.post(hook, content=b"x" * 65537)).status_code == 413
    fx.revision = "9" * 40
    result = await tick(pool, site)
    assert result["drift"] == ["revision_changed", "build_missing"]
    assert await tick(pool, site) is None
    state = (await engineer.get(health)).json()["data"]
    assert state["status"] == "verified" and len(state["history"]) == 1
    assert fx.secret not in str(state) and "fixture-token" not in str(state)
    graph = (await engineer.get(root + "/incident-graph")).json()["data"]["record"]
    assert graph["refresh"]["delivery"] == check.json()["data"]["id"]
    assert graph["authority"] == "shadow_only"
    fx.permission = "write"
    with pytest.raises(ValueError):
        await observe(site, None)
    fx.permission = "read"
    fx.suspended = "2026-12-30"
    with pytest.raises(ValueError):
        await observe(site, None)
    assert requests == before


@pytest.mark.asyncio
async def test_integration_app_worker(tenant_pair, monkeypatch, tmp_path):
    from nexus.delivery import source_pin
    from nexus.integrations import tick
    from nexus.runtime import run

    pool, cfg, login, browser, _, _, _, _, _, fx = tenant_pair
    site = cfg.realms[0].sites[0]
    modified = site.model_copy(
        update={
            "github_app": site.github_app.model_copy(update={"environment": "other"})
        }
    )
    assert source_pin(modified) != source_pin(site)
    owner = await login("red", "owner-red")
    path = tmp_path / "managed.json"
    path.write_text(cfg.model_dump_json())
    monkeypatch.setenv("NEXUS_MANAGED_CONFIG", str(path))
    monkeypatch.setenv("NEXUS_DSN", os.environ["NEXUS_TEST_DSN"])
    fx.suspended = "2026-12-30"
    await run("integrations-once", 8090)
    status = (await owner.get("/nexus/v1/integration-health")).json()["data"]
    assert status["status"] == "unconfirmed"
    assert status["history"][0]["drift"] == ["provider_unconfirmed"]
    assert await tick(pool, site, lambda: False) is None
    journal = (await owner.get("/nexus/v1/governance-audit")).json()["data"]
    assert [x["kind"] for x in journal[:2]] == ["incident", "integration"]
    client = await browser()
    raw, headers = fx.hook()
    import hmac

    raw = raw.replace(b"87541", b"87542")
    headers["X-Hub-Signature-256"] = (
        "sha256=" + hmac.digest(fx.secret.encode(), raw, "sha256").hex()
    )
    assert (
        await client.post(
            "/hooks/github/" + str(site.binding_id), content=raw, headers=headers
        )
    ).status_code == 400


@pytest.mark.asyncio
async def test_integration_app_response(tenant_pair):
    from datetime import UTC, datetime, timedelta
    from uuid import UUID

    from nexus.canonical import digest, encode
    from nexus.integrations import append, pins, tick
    from nexus.response import collect, escalate_due

    pool, cfg, login, _, _, requests, _, signer, _, fx = tenant_pair
    site = cfg.realms[0].sites[0]
    owner = await login("red", "owner-red")
    other = await login("blue", "owner-blue")
    await invite(owner, "oncall", "engineer")
    engineer = await login("red", "oncall")
    rules = "/nexus/v1/incident-rules"
    inbox = "/nexus/v1/incidents"
    settings = {
        "critical_minutes": 3,
        "warning_minutes": 12,
        "provider_critical": True,
        "version": 0,
    }
    assert (await engineer.post(rules, json=settings)).status_code == 403
    assert (
        await owner.post(rules, json={**settings, "warning_minutes": 1})
    ).status_code == 422
    assert (await owner.post(rules, json=settings)).status_code == 200
    assert (await owner.post(rules, json=settings)).status_code == 409
    baseline = list(requests)
    fx.suspended = "2026-12-30"
    signal = await tick(pool, site)

    async def queue():
        return (await engineer.get(inbox)).json()["data"]

    data = await queue()
    item = data["items"][0]
    assert item["severity"] == "critical" and item["rule"]["version"] == 1
    root = inbox + "/" + item["id"]
    assert (await other.get(root + "/evidence")).status_code == 404
    assert (await other.get(inbox)).json()["data"]["items"] == []
    async with scoped(pool, site.scope) as db:
        key = await append(db, site, "check", signal)
        await collect(db, site, key, signal, None)
        await collect(db, site, key, signal, None)
        for _ in range(2):
            await escalate_due(db, site, datetime.now(UTC) + timedelta(minutes=4))
    state = await queue()
    assert len(state["items"]) == 1
    updated = state["items"][0]
    assert updated["count"] == 2 and updated["escalated"] and updated["version"] == 3
    uid = next(iter(data["engineers"]))

    async def change(version, action, status=200, **kw):
        res = await engineer.post(
            root, json={"action": action, "version": version, **kw}
        )
        assert res.status_code == status, res.text

    await change(3, "assign", 422, assignee=str(uuid4()))
    await change(3, "acknowledge", 403)
    await change(3, "assign", assignee=uid)
    await change(3, "assign", 409, assignee=uid)
    await change(4, "acknowledge")
    await change(5, "resolve", 409)
    async with scoped(pool, site.scope) as db:
        clear = {"connection": "verified", "drift": [], "config": pins(site)}
        key = await append(db, site, "check", clear)
        await collect(db, site, key, clear, None)
    await change(6, "resolve")
    await change(7, "escalate", 409)
    doc = (await engineer.get(root + "/evidence")).json()["data"]
    signer.public_key().verify(
        bytes.fromhex(doc.pop("signature")), encode(doc).encode()
    )
    assert digest(doc["record"]) == doc["record_digest"]
    assert (
        doc["record"]["authority"] == "shadow_only"
        and len(doc["record"]["events"]) == 7
    )
    async with scoped(pool, site.scope) as db:
        await collect(db, site, UUID(item["check"]), signal, None)
        await collect(db, site, await append(db, site, "check", signal), signal, None)
    assert len((await queue())["items"]) == 2
    assert requests == baseline


@pytest.mark.asyncio
async def test_record_set(tenant_pair):
    from datetime import UTC, datetime, timedelta

    from pydantic import ValidationError

    from nexus.canonical import digest, encode

    _, cfg, login, _, _, requests, _, signer, _, fixture = tenant_pair
    site = cfg.realms[0].sites[0]
    for extra in (
        site.review_sources[:1] * 2,
        site.review_sources + [site.review_sources[0]],
    ):
        with pytest.raises(ValidationError):
            Site.model_validate({**site.model_dump(), "review_sources": extra})
    owner = await login("red", "owner-red")
    await invite(owner, "author", "engineer")
    await invite(owner, "peer", "reviewer")
    eng = await login("red", "author")
    peer = await login("red", "peer")
    other = await login("blue", "owner-blue")

    async def new():
        mid = (await create(eng, site.scope, profile="shadow.v1")).json()["data"][
            "mission_id"
        ]
        return MISSIONS + "/" + mid

    root = await new()

    async def facts():
        return (await eng.get(root + "/assessment")).json()["data"]

    async def post(actor, action, slot=None, status=200, version=None, key=None):
        a = version or await facts()
        res = await actor.post(
            root + "/records",
            json={"action": action, "slot": slot, "facts_digest": a["facts_digest"]},
            headers={"Idempotency-Key": key or str(uuid4())},
        )
        assert res.status_code == status, res.text
        return res.json().get("data")

    before = await facts()
    await post(peer, "attach", status=403)
    expiry = fixture.end
    fixture.end = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    await post(eng, "attach", status=409)
    assert (await facts())["record_set"] is None
    fixture.end = expiry
    await post(eng, "attach")
    inbox = "/nexus/v1/record-inbox"
    assert (await peer.get(inbox)).json()["data"][0]["counts"]["pending"] == 5
    assert (await other.get(inbox)).json()["data"] == []
    await post(eng, "agree", 1, 403)
    await post(peer, "agree", 6, 422)
    await post(peer, "agree", 1, 409, before)
    key = str(uuid4())
    initial = await facts()
    assert "cus_demo" not in encode(initial)
    assert await post(peer, "agree", 1, version=initial, key=key) == await post(
        peer, "agree", 1, version=initial, key=key
    )
    await post(peer, "disagree", 1, 409)
    await post(peer, "agree", 2)
    fixture.versions[3] += 1
    assert (await post(peer, "agree", 3))["status"] == "stale"
    a = await facts()
    assert a["next_action"] == "refresh_record"
    assert [x["status"] for x in a["record_set"]["items"]] == [
        "agree",
        "agree",
        "stale",
        "pending",
        "pending",
    ]
    await post(eng, "refresh", 3)
    await post(peer, "disagree", 3)
    await post(peer, "agree", 4)
    await post(peer, "agree", 5)
    assert (await other.get(root + "/records/export")).status_code == 404
    from nexus.audit import verify_records

    packet = (await peer.get(root + "/records/export")).json()["data"]
    verify_records(packet, signer.public_key(), initial["identity"])
    with pytest.raises(ValueError):
        verify_records(packet, signer.public_key(), {})

    signer.public_key().verify(
        bytes.fromhex(packet.pop("signature")), encode(packet).encode()
    )
    assert digest(packet["record"]) == packet[
        "record_digest"
    ] and "cus_demo" not in encode(packet)
    assert len(packet["record"]["history"]) == 12
    assert (await facts())["record_set"]["counts"] == {
        "agree": 4,
        "disagree": 1,
        "pending": 0,
        "stale": 0,
    }
    root = await new()
    await post(eng, "attach", status=409)
    assert (await facts())["record_set"] is None and set(requests) == {"GET"}
