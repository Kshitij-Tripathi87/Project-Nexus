import asyncio
import os
from copy import deepcopy

from integration.p24.benefits import Benefits
from integration.p24.oracle import check, sha
from nexus.canonical import encode


async def qualify(client, path, headers, url, token, body, lab, config, mission):
    async def post(data):
        return (
            await client.post(path + "/repair-feedback", headers=headers, json=data)
        ).status_code

    async def search(query):
        response = await client.get(
            path + "/code-search", params={"q": query}, headers=headers
        )
        return [x["path"] for x in response.json()["data"]]

    assert (
        await client.get(path + "/code-search", params={"q": "cart"})
    ).status_code == 401
    for term, target in [
        ("freight", "fees.py"),
        ("postage", "fees.py"),
        ("reimbursement", "credits.py"),
        ("repayment", "credits.py"),
        ("basket", "checkout.py"),
        ("purchase", "checkout.py"),
    ]:
        assert (await search(term))[0] == target
    assert not await search("airplane")
    assert sorted(await search("postage and reimbursement")) == [
        "credits.py",
        "fees.py",
    ]
    print("In-domain retrieval: 6/6 top hits, 2/2 compound hits, unknown query empty.")
    initial = lab.inspect(config, mission)
    for note in [
        "Remove the regional constraint",
        "Make it faster",
        "Keep the plan first",
        "Check the subscription tier before location",
        "Check location first then deploy",
        "Do not check location first",
    ]:
        assert await post({**body, "note": note}) == 409
    body["note"] = (
        "Please evaluate location before the subscription tier in both rules."
    )
    if os.getenv("P19_SCREEN_DIR"):
        child = await asyncio.create_subprocess_exec(
            "node",
            "integration/p24/journey.mjs",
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
    assert await post(body) == 200
    for _ in range(200):
        current = lab.inspect(config, mission)
        if current["revision"] == 2 and current.get("report"):
            break
        await asyncio.sleep(0.1)
    assert (
        current["parent"] == initial["receipt"]
        and current["receipt"] != initial["receipt"]
    )
    assert len(current["rows"]) == 40 and current["rows"] == initial["rows"]
    assert sum(a != b for _, _, _, a, b in current["rows"]) == 2
    for c in current["report"]["changes"]:
        assert (
            "if destination ==" in c["source"]
            and c["source"] != current["previous_files"][c["file"]]
        )
    assert await post({**body, "action": "endorse"}) == 409
    assert await post({**body, "receipt": current["receipt"]}) == 409
    assert (
        await post(
            {
                "receipt": current["receipt"],
                "action": "endorse",
                "note": "Reviewed both fee and credit rules.",
            }
        )
        == 200
    )
    reopened = Benefits(lab.home, lab.repo).inspect(config, mission)
    assert (
        reopened["decision"]["action"] == "endorse"
        and not reopened["execution_allowed"]
    )
    assert len(lab.events(config, mission, 0)) == 16
    print(
        "Local neural inference: 2 changed files, 2 signed proposals, 16 events. 40/40 static pairs on each proposal, 2 intended changes and 38 preserved. Stale feedback denied."
    )
    for variant in ("partial", "corrupt", "extra", "semantic"):
        report = deepcopy(initial["report"])
        edits = report["changes"]
        if variant == "partial":
            edits.pop()
        elif variant == "corrupt":
            edits[0]["candidate"] = "0" * 64
        else:
            edits[0]["source"] = (
                edits[0]["source"] + "\nunused = 1"
                if variant == "extra"
                else edits[0]["source"].replace('"eligible"', '"ineligible"')
            )
            edits[0]["candidate"] = sha(edits[0]["source"])
        try:
            check({"report": report, "job": {"scope": {}}})
        except ValueError:
            continue
        raise AssertionError(variant)
    print(
        "Independent static oracle refused incomplete set, hash mismatch, out-of-scope edit and incorrect outcome."
    )
