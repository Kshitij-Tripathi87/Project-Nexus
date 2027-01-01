import asyncio
import os

from nexus.canonical import encode


async def qualify(client, ids, tickets, lab, token, url, auth, reader):
    path = "/nexus/v1/missions/" + ids["flask"]

    async def command(actor, action):
        return (
            await client.post(path + "/" + action, headers=auth(actor), json={})
        ).status_code

    assert await command(token, "historical-repair") == 200
    assert await command(reader, "cancel-investigation") == 403
    assert await command(token, "cancel-investigation") == 200
    assert (await client.get(path, headers=auth(token))).json()["data"]["repair_lab"][
        "state"
    ] == "cancelled"
    proc = await asyncio.create_subprocess_exec(
        "node",
        "integration/p27/journey.mjs",
        stdin=asyncio.subprocess.PIPE,
        env={
            k: os.environ[k] for k in ("HOME", "PATH", "CHROME_PATH", "NEXUS_P26_HOME")
        },
    )
    await proc.communicate(
        encode({"token": token, "url": url, "ticket": tickets["requests"]}).encode()
    )
    assert proc.returncode == 0
    path = "/nexus/v1/missions/" + ids["requests"]
    assert await command(token, "historical-repair") == 200
    proof = (await client.get(path, headers=auth(reader))).json()["data"]["repair_lab"]
    assert (
        proof["generation"] == 1
        and proof["state"] == "complete"
        and not proof["execution_allowed"]
    )
    assert proof["report"]["tokens"] > 0
    print(
        "Authenticated investigation, dependency navigation, cancellation, duplicate replay and real local model",
        proof["report"]["outcome"],
    )
