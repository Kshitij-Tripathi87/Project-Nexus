"""Serve the actual ASGI application and worker on a disposable loopback port."""

import asyncio
import json
import os
import socket
import sys
from pathlib import Path

import uvicorn

from nexus.runtime import mount_console

ROOT = Path(__file__).resolve().parents[1]


async def exercise_browser(app, worker, tokens, key, scope):
    mount_console(app)

    async def poll():
        while True:
            await worker.run_once()
            await asyncio.sleep(0.35)

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        config = uvicorn.Config(
            app, log_level="warning", access_log=False, proxy_headers=False
        )
        server = uvicorn.Server(config)
        service = asyncio.create_task(server.serve(sockets=[sock]))
        runner = asyncio.create_task(poll())
        try:
            async with asyncio.timeout(12):
                while not server.started:
                    if service.done():
                        await service
                        raise RuntimeError("Loopback server failed")
                    await asyncio.sleep(0.05)
            url = f"http://127.0.0.1:{port}/console/"
            if os.getenv("NEXUS_BROWSER") == "pilot":
                print("Disposable synthetic staging console", url, flush=True)
                print(
                    "Public verification key",
                    key.public_key().public_bytes_raw().hex(),
                    flush=True,
                )
                print("Tenant", scope.tenant, flush=True)
                await asyncio.to_thread(
                    input, "Press Enter to stop and discard this session."
                )
                return
            if os.getenv("NEXUS_ENGINE_DEMO"):
                from nexus.demo import verify

                folder = ROOT / ".engines" / "demo-evidence"
                folder.mkdir(exist_ok=True)
                (folder / "public.bin").write_bytes(key.public_key().public_bytes_raw())
                child = await asyncio.create_subprocess_exec(
                    "node",
                    "integration/demo.mjs",
                    cwd=ROOT,
                    stdin=asyncio.subprocess.PIPE,
                )
                try:
                    await asyncio.wait_for(
                        child.communicate(
                            json.dumps(
                                {
                                    "url": url,
                                    "token": tokens["reviewer"],
                                    "folder": str(folder),
                                    "linked": True,
                                }
                            ).encode()
                        ),
                        210,
                    )
                    assert child.returncode == 0
                finally:
                    if child.returncode is None:
                        child.kill()
                        await child.wait()
                inspections, previews = set(), set()
                for scenario in ("normal", "stale", "lost_ack"):
                    data = verify(
                        json.loads((folder / (scenario + ".json")).read_bytes()),
                        key.public_key(),
                    )
                    assert data["shadow"]["state"] == "observed"
                    assert data["shadow"]["result"]["verdict"] == "unverified"
                    inspections.add(data["shadow"]["result"]["workflo"]["id"])
                    previews.add(data["shadow"]["result"]["handrail"]["id"])
                    assert (
                        data["events"][2]["detail"]["shadow"]
                        == data["shadow"]["result"]
                    )
                assert len(inspections) == len(previews) == 3
                return
            child = await asyncio.create_subprocess_exec(
                "node",
                "integration/review.mjs"
                if os.getenv("NEXUS_BROWSER") == "review"
                else "integration/browser.mjs",
                cwd=ROOT,
                stdin=asyncio.subprocess.PIPE,
            )
            try:
                await asyncio.wait_for(
                    child.communicate(
                        json.dumps(
                            {
                                "url": url,
                                "reviewer": tokens["reviewer"],
                                "reader": tokens["reader"],
                                "engineer": tokens["engineer"],
                            }
                        ).encode()
                    ),
                    90,
                )
                assert child.returncode == 0
            finally:
                if child.returncode is None:
                    child.kill()
                    await child.wait()
            if os.getenv("NEXUS_BROWSER") == "review":
                return
            from nexus.audit import parse, verify

            doc = parse(
                (ROOT / ".engines/browser-export.json").read_text(encoding="utf8")
            )
            data = doc["manifest"]
            assert data["synthetic"] is True
            assert data["dispatch"]["reserved_calls"] == 4
            assert data["dispatch"]["grant_digest"].startswith("sha256:")
            assert "session" not in json.dumps(data)
            assert data["state"] == "observed" and data["profile"] == "shadow.v1"
            assert {r["engine"] for r in data["references"]} == {"workflo", "handrail"}
            assert "Browser mission" not in json.dumps(doc)
            check = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "nexus.audit",
                ".engines/browser-export.json",
                "--public-key",
                key.public_key().public_bytes_raw().hex(),
                "--tenant",
                str(scope.tenant),
                "--mission",
                data["mission_id"],
                "--version",
                str(data["version"]),
                cwd=ROOT,
            )
            assert await check.wait() == 0
            print(
                "Verified browser download",
                verify(
                    doc,
                    key.public_key(),
                    scope.tenant,
                    data["mission_id"],
                    data["version"],
                ),
            )
        finally:
            server.should_exit = True
            runner.cancel()
            await service
            try:
                await runner
            except asyncio.CancelledError:
                pass
