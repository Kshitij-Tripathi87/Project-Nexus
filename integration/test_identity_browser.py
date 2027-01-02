"""Local HTTPS browser test with an isolated OIDC issuer double."""

import asyncio
import html
import socket
import subprocess
import sys
from datetime import UTC, datetime, timedelta

import pytest
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

from integration.test_identity import tenant_pair  # noqa: F401
from nexus.managed import managed_api

if sys.platform == "win32":
    # The proactor can lose the server detach notification on TLS reset.
    @pytest.fixture(scope="session")
    def event_loop_policy():
        return asyncio.WindowsSelectorEventLoopPolicy()


@pytest.mark.asyncio
async def test_managed_browser(tenant_pair, tmp_path):  # noqa: F811
    pool, cfg, _, _, provider, _, clients, signer, client, fixture = tenant_pair
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(minutes=15))
        .sign(key, hashes.SHA256())
    )
    private = tmp_path / "local.pem"
    public = tmp_path / "cert.pem"
    private.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    public.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        origin = "https://127.0.0.1:" + str(sock.getsockname()[1])
        realms = tuple(
            r.model_copy(
                update={"authorization_endpoint": origin + "/fixture/authorize"}
            )
            for r in cfg.realms
        )
        cfg = cfg.model_copy(update={"origin": origin, "realms": realms})
        app = FastAPI()
        import json
        import os
        import time

        from nexus.canonical import sign
        from nexus.identity import scoped

        live = os.getenv("NEXUS_TEST_PUBLIC_GITHUB") == "1"
        if not live:

            @app.post("/fixture/p9/change")
            async def change_record():
                fixture.versions[3] += 1
                return {"slot": 3}

            @app.post("/fixture/p6/{phase}")
            async def refresh_fixture(phase: str):
                import httpx

                from nexus.integrations import tick

                site = cfg.realms[0].sites[0]
                if phase == "recovery":
                    from integration.delivery_fixture import SHA

                    fixture.revision = SHA
                if phase == "drift":
                    fixture.revision = "7" * 40
                    raw, headers = fixture.hook()
                    async with httpx.AsyncClient(
                        transport=httpx.ASGITransport(app=app), base_url=origin
                    ) as sender:
                        res = await sender.post(
                            "/hooks/github/" + str(site.binding_id),
                            content=raw,
                            headers=headers,
                        )
                        assert res.json() == {"status": "queued"}
                async with asyncio.timeout(26):
                    while True:
                        outcome = await tick(pool, site)
                        if outcome:
                            return outcome
                        await asyncio.sleep(0.4)

            @app.get("/fixture/p5")
            async def fixture_proof():
                async with scoped(pool, cfg.realms[0]) as db:
                    evidence = json.loads(
                        await db.fetchval(
                            "SELECT body FROM nexus.delivery ORDER BY observed_at LIMIT 1"
                        )
                    )

                def make(role, letter):
                    runtime = role == "runtime"
                    fields = {
                        "subject": role,
                        "digest": "sha256:" + letter * 64,
                        "timestamp": int(time.time()),
                        "deployment": "github:42" if runtime else None,
                        "healthy": True if runtime else None,
                    }
                    signed = sign(
                        {**evidence["context"], **fields},
                        fixture.observer if runtime else fixture.builder,
                    )
                    return {**fields, "signature": signed["signature"]}

                return {
                    "build": make("build", "a"),
                    "runtime": make("runtime", "a"),
                    "wrong": make("runtime", "b"),
                }

        @app.get("/fixture/authorize")
        async def authorize(req: Request):
            links = []
            for sub in ("owner-red", "browser-engineer", "browser-reviewer"):
                link = provider.authorize(str(req.url), sub)
                links.append(f'<a href="{html.escape(link)}">{sub}</a>')
            return HTMLResponse(" ".join(links))

        app.mount("/", managed_api(pool, cfg, clients, signer, client))
        server = uvicorn.Server(
            uvicorn.Config(
                app,
                access_log=False,
                log_level="error",
                ssl_keyfile=str(private),
                ssl_certfile=str(public),
            )
        )
        run = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            async with asyncio.timeout(10):
                while not server.started:
                    await asyncio.sleep(0.05)
            # Windows selector loops do not support asyncio subprocess transports.
            child = await asyncio.to_thread(
                subprocess.Popen, ["node", "integration/identity.mjs", origin]
            )
            try:
                assert await asyncio.to_thread(child.wait, timeout=110) == 0
                from pathlib import Path

                from nexus.assurance import parse, verify

                doc = parse(Path(".engines/p4-record.json").read_text())
                site = cfg.realms[0].sites[0]
                from nexus.canonical import encode

                if not live:
                    from nexus.canonical import digest

                    incident = parse(Path(".engines/p7-response.json").read_text())
                    signer.public_key().verify(
                        bytes.fromhex(incident.pop("signature")),
                        encode(incident).encode(),
                    )
                    record = incident["record"]
                    assert incident["record_digest"] == digest(record)
                    assert record["authority"] == "shadow_only"
                    assert [e["kind"] for e in record["events"]] == [
                        "escalate",
                        "acknowledge",
                        "assign",
                        "opened",
                    ]
                    initial = record["events"][-1]["body"]
                    assert initial["rule"]["critical_minutes"] == 10
                    assert initial["evidence_digest"] == digest(initial["evidence"])
                    assert initial["evidence"]["observation"]["drift"] == [
                        "revision_changed"
                    ]
                    closed = parse(Path(".engines/p7-closed.json").read_text())
                    signer.public_key().verify(
                        bytes.fromhex(closed.pop("signature")), encode(closed).encode()
                    )
                    assert closed["record_digest"] == digest(closed["record"])
                    history = closed["record"]["events"]
                    assert [x["kind"] for x in history[:2]] == ["resolve", "recovered"]
                    assert (
                        history[0]["body"]["resolved"]
                        and history[2:] == record["events"]
                    )
                    Path(".engines/p7-response.pub").write_text(
                        signer.public_key().public_bytes_raw().hex()
                    )
                suffix = "live" if live else "fixture"
                graph = parse(Path(".engines/p5-" + suffix + ".json").read_text())
                signer.public_key().verify(
                    bytes.fromhex(graph.pop("signature")), encode(graph).encode()
                )
                assert graph["record"]["finding"] == (
                    "build_missing" if live else "matched"
                )
                assert graph["record"]["authority"] == "shadow_only"
                if not live:
                    from nexus.audit import verify_assessment, verify_records

                    for label, states in (
                        ("stale", ["agree", "agree", "stale", "pending", "pending"]),
                        ("complete", ["agree"] * 5),
                    ):
                        snapshot = parse(Path(f".engines/p9-{label}.json").read_text())
                        verify_records(
                            snapshot,
                            signer.public_key(),
                            graph["record"]["assessment"]["identity"],
                        )
                        signer.public_key().verify(
                            bytes.fromhex(snapshot.pop("signature")),
                            encode(snapshot).encode(),
                        )
                        record = snapshot["record"]
                        assert [
                            event["status"] for event in record["history"]
                            if event["slot"] == 1
                        ] == ["pending", "agree"]
                        assert digest(record) == snapshot[
                            "record_digest"
                        ] and "cus_demo" not in encode(record)
                        assessment = record["assessment"]
                        assert (
                            assessment["identity"]
                            == graph["record"]["assessment"]["identity"]
                        )
                        assert (
                            assessment["authority"] == "shadow_only"
                            and not assessment["execution_allowed"]
                        )
                        assert (
                            assessment["record_set"]["writes"] == 0
                            and assessment["state"] == "awaiting_plan"
                        )
                        assert [
                            x["status"] for x in assessment["record_set"]["items"]
                        ] == states
                        assert (
                            len(
                                {
                                    x["preview"]["id"]
                                    for x in assessment["record_set"]["items"]
                                }
                            )
                            == 5
                        )
                    assert assessment["next_action"] == "review_plan"
                    before = graph["record"]["assessment"]
                    packet = parse(Path(".engines/p8-assessment.json").read_text())
                    after = verify_assessment(
                        packet, signer.public_key(), before["identity"]
                    )
                    assert (
                        history[0]["body"]["subject"] == before["identity"]["mission"]
                    )
                    assert after["incident"]["resolved"] and not before["incident"]
                    assert (
                        before["relationship"] == "unlinked"
                        and after["relationship"] == "reviewed"
                    )
                    assert before["facts_digest"] != after["facts_digest"]
                    for a in (before, after):
                        assert (
                            a["state"] == "awaiting_plan"
                            and a["comparison"] == "matched"
                        )
                        assert not a["workflo_id"] and not a["handrail_id"]
                        assert not a["feedback"] and not a["execution_allowed"]
                    assert after["next_action"] == "review_plan"
                    print(
                        "P8 reviewed link, resolved drift, pending plan and absent previews verified"
                    )
                Path(".engines/p5-" + suffix + ".pub").write_text(
                    signer.public_key().public_bytes_raw().hex()
                )
                Path(".engines/p4-fixture.pub").write_text(
                    signer.public_key().public_bytes_raw().hex()
                )
                assert doc["review"]["decision"] == "agree"
                assert doc["record"]["grant"]["state"] == "consumed"
                print(
                    "Downloaded observation verified",
                    verify(
                        doc,
                        signer.public_key(),
                        site.scope.tenant,
                        site.binding_id,
                        doc["record"]["run"]["id"],
                    ),
                )
            finally:
                if child.poll() is None:
                    child.kill()
                    await asyncio.to_thread(child.wait, timeout=5)
        finally:
            server.should_exit = True
            await asyncio.wait_for(run, 10)
