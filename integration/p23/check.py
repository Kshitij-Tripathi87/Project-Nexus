import asyncio
import os

from integration.p23.workspace import Workspace
from nexus.canonical import encode


async def qualify(client, path, headers, url, token, body, lab, config, mission):
    route = path + "/repair-feedback"

    async def post(payload):
        return (await client.post(route, headers=headers, json=payload)).status_code

    assert (await client.get(path + "/agent-stream")).status_code == 401
    assert (
        await client.get(path + "/code-search", params={"q": "postage"})
    ).status_code == 401
    hits = (
        await client.get(
            path + "/code-search", headers=headers, params={"q": "postage cost"}
        )
    ).json()["data"]
    assert [i["path"] for i in hits] == ["fees.py", "checkout.py"], hits
    assert await post({**body, "note": "unrecognized instruction"}) == 409
    async with client.stream(
        "GET", path + "/agent-stream", headers=headers
    ) as response:
        response.raise_for_status()
        async for line in response.aiter_lines():
            if line.startswith("id:"):
                break
    if os.getenv("P19_SCREEN_DIR"):
        process = await asyncio.create_subprocess_exec(
            "node",
            "integration/p23/journey.mjs",
            stdin=asyncio.subprocess.PIPE,
            env={
                k: os.environ[k]
                for k in ("PATH", "HOME", "P19_SCREEN_DIR", "CHROME_PATH")
                if k in os.environ
            },
        )
        await process.communicate(
            encode({"url": url, "token": token, "note": body["note"]}).encode()
        )
        assert process.returncode == 0
    else:
        body = {**body, "note": "Check the destination before the plan."}
        last = lab.events(config, mission, 0)[-1]["id"]
        async with client.stream(
            "GET", path + "/agent-stream?after=" + str(last), headers=headers
        ) as live:
            live.raise_for_status()
            assert await post(body) == 200
            frames = []
            async for line in live.aiter_lines():
                if line.startswith("id: "):
                    frames.append(int(line[4:]))
                if len(frames) == 8:
                    break
            assert len(set(frames)) == 8 and min(frames) > last
            print("Observed all eight new worker events over an already-open stream.")
    assert await post(body) == 200
    for _ in range(150):
        current = lab.inspect(config, mission)
        if current["state"] in ("ready", "reviewed"):
            break
        await asyncio.sleep(0.1)
    assert (
        current["revision"] == 2
        and current["parent"] == body["receipt"]
        and current["receipt"] != body["receipt"]
    )
    assert current["previous"] != current["report"]["changes"][0]["source"]
    assert len(current["rows"]) == 12
    if os.getenv("P19_SCREEN_DIR"):
        assert current["decision"]["action"] == "endorse"
    else:
        assert (
            current["decision"] is None
            and "if destination ==" in current["report"]["changes"][0]["source"]
        )
    assert await post({**body, "action": "endorse"}) == 409
    assert await post({**body, "receipt": current["receipt"]}) == 409
    assert (
        await post(
            {
                "action": "endorse",
                "receipt": current["receipt"],
                "note": "Checked the revision.",
            }
        )
        == 200
    )
    restored = Workspace(lab.home, lab.repo).inspect(config, mission)
    assert (
        restored["decision"]["action"] == "endorse"
        and not restored["execution_allowed"]
    )
    events = lab.events(config, mission, 0)
    assert len(events) == 16 and len(lab.events(config, mission, events[7]["id"])) == 8
    assert lab.events(config, {**mission, "revoked": True}, 0) == []
    print(
        "Concept and caller search, SSE, 16 events, cursor resume, revocation, one automatic revision, stale review denial, separate static QA and endorsement recovery passed"
    )
